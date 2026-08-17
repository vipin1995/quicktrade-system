from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import Order, Portfolio, User
from schemas import OrderCreate, OrderResponse, OrderRequest, OrderSide
from security import get_current_user
from rabbitmq_client import get_rabbitmq, RabbitMQManager
from config import settings
from uuid import UUID
import httpx
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])

async def get_current_price(symbol: str) -> float:
    url = f"{settings.MARKET_DATA_SERVICE_URL}/market/price/{symbol}"
    headers = {"X-Gateway-Secret": settings.GATEWAY_SECRET} if settings.GATEWAY_SECRET else {}
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, timeout=5.0)
            if response.status_code == 200:
                data = response.json()
                return float(data["price"])
            elif response.status_code == 404:
                raise HTTPException(
                    status_code=400,
                    detail=f"Symbol '{symbol}' is not valid or not watchlisted in Market Data Service."
                )
            else:
                raise HTTPException(
                    status_code=503,
                    detail="Market Data Service returned an error. Try again later."
                )
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to Market Data Service: {e}")
        raise HTTPException(
            status_code=503,
            detail="Market Data Service is currently unavailable. Connection failed."
        )

@router.post("", response_model=OrderResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_order(
    order_in: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    rabbitmq: RabbitMQManager = Depends(get_rabbitmq)
):
    symbol = order_in.symbol.upper().replace(' ', '_')
    side = order_in.side.value
    quantity = order_in.quantity

    # 1. Fetch current price to check balance / records
    price = await get_current_price(symbol)

    # 2. Perform validations based on BUY/SELL side
    if side == "BUY":
        estimated_cost = price * quantity
        if current_user.balance < estimated_cost:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient balance. Estimated cost: {estimated_cost:.2f}, available balance: {current_user.balance:.2f}"
            )
    elif side == "SELL":
        # Check holdings in portfolios table
        result = await db.execute(
            select(Portfolio).where(
                Portfolio.user_id == current_user.id,
                Portfolio.symbol == symbol
            )
        )
        portfolio_entry = result.scalars().first()
        if not portfolio_entry or portfolio_entry.quantity < quantity:
            held_qty = portfolio_entry.quantity if portfolio_entry else 0
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient holdings. You only hold {held_qty} shares of {symbol} (requested {quantity})."
            )

    # 3. Create Pending Order record in DB
    new_order = Order(
        user_id=current_user.id,
        symbol=symbol,
        side=side,
        quantity=quantity,
        price_at_order=price,
        status="PENDING"
    )
    db.add(new_order)
    await db.commit()
    await db.refresh(new_order)

    # 4. Publish to RabbitMQ
    from logger_config import trace_id_var
    payload = {
        "order_id": str(new_order.id),
        "user_id": str(new_order.user_id),
        "symbol": new_order.symbol,
        "side": new_order.side,
        "quantity": new_order.quantity,
        "price_at_order": float(new_order.price_at_order),
        "trace_id": trace_id_var.get()
    }
    
    try:
        await rabbitmq.publish_order(payload)
    except Exception as re:
        logger.error(f"Failed to publish order to RabbitMQ: {re}")
        # Mark order as failed in database if rabbitmq publish fails
        new_order.status = "FAILED"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Order saved but failed to queue for execution due to messaging service error."
        )

    return new_order

@router.post("/buy", response_model=OrderResponse, status_code=status.HTTP_202_ACCEPTED)
async def buy_order(
    order_in: OrderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    rabbitmq: RabbitMQManager = Depends(get_rabbitmq)
):
    create_payload = OrderCreate(
        symbol=order_in.symbol,
        side=OrderSide.BUY,
        quantity=order_in.quantity
    )
    return await create_order(create_payload, db, current_user, rabbitmq)

@router.post("/sell", response_model=OrderResponse, status_code=status.HTTP_202_ACCEPTED)
async def sell_order(
    order_in: OrderRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    rabbitmq: RabbitMQManager = Depends(get_rabbitmq)
):
    create_payload = OrderCreate(
        symbol=order_in.symbol,
        side=OrderSide.SELL,
        quantity=order_in.quantity
    )
    return await create_order(create_payload, db, current_user, rabbitmq)


@router.get("", response_model=list[OrderResponse])
async def list_orders(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = await db.execute(
        select(Order).where(Order.user_id == current_user.id).order_by(Order.created_at.desc())
    )
    return result.scalars().all()

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        order_uuid = UUID(order_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid order ID format")

    result = await db.execute(
        select(Order).where(Order.id == order_uuid, Order.user_id == current_user.id)
    )
    order = result.scalars().first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
