import asyncio
import json
import uuid
import logging
import httpx
import aio_pika
from decimal import Decimal
from sqlalchemy import select
from database import SessionLocal
from models import User, Order, Portfolio
from config import settings
from broker_client import mock_broker_client
from logger_config import trace_id_var

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def get_current_price(symbol: str) -> float:
    """Fetch the latest price of the symbol from the Market Data Service."""
    url = f"{settings.MARKET_DATA_SERVICE_URL}/market/price/{symbol}"
    headers = {"X-Gateway-Secret": settings.GATEWAY_SECRET} if settings.GATEWAY_SECRET else {}
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers, timeout=5.0)
        if response.status_code == 200:
            data = response.json()
            return float(data["price"])
        else:
            raise RuntimeError(f"Market Data Service returned status {response.status_code}: {response.text}")

async def process_order(payload: dict) -> bool:
    """
    Process order execution atomically.
    Returns True if successfully processed (whether COMPLETED or FAILED due to business rules).
    Returns False if system error occurred (requires requeuing).
    """
    order_id = payload.get("order_id")
    user_id = payload.get("user_id")
    symbol = payload.get("symbol")
    side = payload.get("side")
    quantity = payload.get("quantity")

    logger.info(f"Processing {side} order {order_id} for user {user_id} - Qty: {quantity} {symbol}")

    async with SessionLocal() as session:
        async with session.begin():
            try:
                # 1. Fetch user record with ROW LOCK (SELECT FOR UPDATE)
                user_uuid = uuid.UUID(user_id)
                user_result = await session.execute(
                    select(User).where(User.id == user_uuid).with_for_update()
                )
                user = user_result.scalars().first()
                if not user:
                    logger.error(f"User {user_id} not found.")
                    return True # Cannot process if user doesn't exist; discard message

                # 2. Fetch order record with ROW LOCK
                order_uuid = uuid.UUID(order_id)
                order_result = await session.execute(
                    select(Order).where(Order.id == order_uuid).with_for_update()
                )
                order = order_result.scalars().first()
                if not order:
                    logger.error(f"Order {order_id} not found.")
                    return True # Cannot process if order doesn't exist; discard message

                # If order is already processed, skip
                if order.status != "PENDING":
                    logger.info(f"Order {order_id} already has status '{order.status}'. Skipping.")
                    return True

                # 3. Fetch latest market price
                try:
                    price = await get_current_price(symbol)
                except Exception as pe:
                    logger.error(f"Failed to fetch market price for {symbol}: {pe}")
                    return False # Retriable error; keep message in queue

                decimal_price = Decimal(str(price))

                # 4. Place simulated trade via Mock Broker client
                try:
                    broker_res = await mock_broker_client.place_order(
                        user_id=user_id,
                        symbol=symbol,
                        side=side,
                        quantity=quantity,
                        price=price
                    )
                except Exception as be:
                    logger.error(f"Broker connection failure: {be}")
                    return False # Retriable error; requeue message
                
                net_amount = Decimal(str(broker_res["net_amount"]))

                # 5. Execute local ledger updates based on BUY/SELL
                if side == "BUY":
                    if user.balance < net_amount:
                        logger.warning(f"Order {order_id} failed: Insufficient cash balance (Net required: {net_amount:.2f}).")
                        order.status = "FAILED"
                        order.price_at_order = decimal_price
                    else:
                        # Deduct net balance (value + charges)
                        user.balance -= net_amount
                        
                        # Add/update portfolio holdings
                        ptf_result = await session.execute(
                            select(Portfolio).where(
                                Portfolio.user_id == user.id,
                                Portfolio.symbol == symbol
                            ).with_for_update()
                        )
                        portfolio = ptf_result.scalars().first()
                        if portfolio:
                            portfolio.quantity += quantity
                        else:
                            new_portfolio = Portfolio(
                                user_id=user.id,
                                symbol=symbol,
                                quantity=quantity
                            )
                            session.add(new_portfolio)
                        
                        order.status = "COMPLETED"
                        order.price_at_order = decimal_price
                        logger.info(f"Order {order_id} executed via Mock Broker. Cash remaining: {user.balance:.2f} (Broker ID: {broker_res['broker_order_id']})")

                elif side == "SELL":
                    # Check portfolio holding
                    ptf_result = await session.execute(
                        select(Portfolio).where(
                            Portfolio.user_id == user.id,
                            Portfolio.symbol == symbol
                        ).with_for_update()
                    )
                    portfolio = ptf_result.scalars().first()
                    
                    if not portfolio or portfolio.quantity < quantity:
                        logger.warning(f"Order {order_id} failed: Insufficient portfolio shares.")
                        order.status = "FAILED"
                        order.price_at_order = decimal_price
                    else:
                        # Deduct shares from portfolio
                        portfolio.quantity -= quantity
                        if portfolio.quantity == 0:
                            await session.delete(portfolio)
                        
                        # Add net balance (value - charges)
                        user.balance += net_amount
                        
                        order.status = "COMPLETED"
                        order.price_at_order = decimal_price
                        logger.info(f"Order {order_id} executed via Mock Broker. Cash balance: {user.balance:.2f} (Broker ID: {broker_res['broker_order_id']})")

                # Commit changes automatically on exit of transaction context manager
                return True

            except Exception as e:
                logger.error(f"Error executing transaction for order {order_id}: {e}")
                # Rollback happens automatically on exception
                return False

async def start_consumer():
    """Start the RabbitMQ consumer daemon."""
    while True:
        try:
            logger.info("Connecting to RabbitMQ...")
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            channel = await connection.channel()
            
            # Prefetch count ensures worker grabs only 1 order at a time to distribute load
            await channel.set_qos(prefetch_count=1)
            
            exchange = await channel.declare_exchange(
                "order_exchange",
                aio_pika.ExchangeType.DIRECT,
                durable=True
            )
            
            queue = await channel.declare_queue(
                "order_queue",
                durable=True
            )
            await queue.bind(exchange, routing_key="order")
            
            logger.info("Consumer connected. Waiting for order messages...")
            
            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process(requeue=True):
                        try:
                            payload = json.loads(message.body.decode())
                            trace_id = payload.get("trace_id", "-")
                            token = trace_id_var.set(trace_id)
                            try:
                                success = await process_order(payload)
                                if not success:
                                    # Trigger exception to force requeuing
                                    raise RuntimeError("Database transaction or network pricing failed.")
                            finally:
                                trace_id_var.reset(token)
                        except Exception as process_e:
                            logger.error(f"Error handling message: {process_e}")
                            raise process_e # Triggers message.process to requeue
                            
        except (aio_pika.exceptions.AMQPConnectionError, ConnectionRefusedError) as re:
            logger.warning(f"RabbitMQ connection lost. Retrying in 5 seconds... Detail: {re}")
            await asyncio.sleep(5)
        except Exception as global_e:
            logger.error(f"Critical error in consumer loop: {global_e}")
            await asyncio.sleep(5)
