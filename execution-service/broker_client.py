import httpx
from config import settings
import logging

logger = logging.getLogger(__name__)

class MockBrokerClient:
    async def place_order(self, user_id: str, symbol: str, side: str, quantity: int, price: float) -> dict:
        """Send order request to the external Mock Broker HTTP Service."""
        payload = {
            "user_id": str(user_id),
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price
        }
        
        from logger_config import trace_id_var
        headers = {"X-Correlation-ID": trace_id_var.get()}
        
        async with httpx.AsyncClient() as client:
            logger.info(f"Sending order to Mock Broker API at: {settings.BROKER_API_URL}")
            response = await client.post(
                settings.BROKER_API_URL,
                json=payload,
                headers=headers,
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Successfully executed trade on Mock Broker. Broker Order ID: {data.get('broker_order_id')}")
                return data
            else:
                logger.error(f"Mock Broker API returned status {response.status_code}: {response.text}")
                raise RuntimeError(f"Broker returned error: {response.text}")

mock_broker_client = MockBrokerClient()
