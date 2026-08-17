import aio_pika
import json
from config import settings
import logging

logger = logging.getLogger(__name__)

class RabbitMQManager:
    def __init__(self):
        self.connection = None
        self.channel = None
        self.exchange = None

    async def connect(self):
        try:
            self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            self.channel = await self.connection.channel()
            # Declare exchange
            self.exchange = await self.channel.declare_exchange(
                "order_exchange",
                aio_pika.ExchangeType.DIRECT,
                durable=True
            )
            # Declare queue and bind it so messages are captured before consumer runs
            self.queue = await self.channel.declare_queue(
                "order_queue",
                durable=True
            )
            await self.queue.bind(self.exchange, routing_key="order")
            logger.info("Successfully connected to RabbitMQ, declared exchange 'order_exchange', and bound 'order_queue'")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise e

    async def close(self):
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
            logger.info("Closed RabbitMQ connection")

    async def publish_order(self, order_data: dict):
        if not self.exchange:
            raise RuntimeError("RabbitMQ client is not connected")
        
        message_body = json.dumps(order_data).encode()
        message = aio_pika.Message(
            body=message_body,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )
        
        # Route using "order" routing key
        await self.exchange.publish(
            message,
            routing_key="order"
        )
        logger.info(f"Published order {order_data.get('order_id')} to RabbitMQ")

rabbitmq_manager = RabbitMQManager()

async def get_rabbitmq():
    return rabbitmq_manager
