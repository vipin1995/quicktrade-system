import asyncio
import time
import json
import random
from nsepython import nse_get_index_quote
from redis_client import redis_client
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# L1 Cache: In-memory fallback
# Format: {"SYMBOL": {"price": float, "timestamp": float}}
L1_CACHE = {}

# Default base prices for simulation fallback
DEFAULT_PRICES = {
    "NIFTY_50": 25682.40,
    "NIFTY_BANK": 52345.10,
    "NIFTY_NEXT_50": 72450.80,
    "NIFTY_MIDCAP_50": 13410.25,
    "RELIANCE": 2450.30,
    "TCS": 3890.60,
    "INFY": 1540.20
}

async def fetch_market_data():
    """
    Background task to fetch Index & Stock prices.
    Attempts live NSE queries, and automatically falls back to a simulated random walk
    if offline, rate-limited, or when the market is closed.
    """
    watchlist = list(DEFAULT_PRICES.keys())
    
    while True:
        try:
            for symbol in watchlist:
                price = None
                
                # 1. Try to fetch from real NSE website if it's an Index and we have internet
                if symbol.startswith("NIFTY"):
                    index_name = symbol.replace('_', ' ')
                    try:
                        # nsepython call
                        data = nse_get_index_quote(index_name)
                        if data and 'last' in data:
                            price = float(data['last'].replace(',', ''))
                    except Exception as e:
                        # Log warning and fall back to simulation
                        pass
                
                # 2. Simulated Random Walk Fallback (Offline / Closed Market / Stocks)
                if price is None:
                    # Get last price from L1 Cache or initialize with default
                    last_record = L1_CACHE.get(symbol)
                    last_price = last_record["price"] if last_record else DEFAULT_PRICES[symbol]
                    
                    # Apply a small random walk fluctuation (-0.08% to +0.08%)
                    change_percent = random.uniform(-0.0008, 0.0008)
                    price = parseFloat(last_price * (1 + change_percent))
                
                # Normalize decimals
                price = parseFloat(round(price, 2))
                
                payload = {
                    "price": price,
                    "timestamp": time.time()
                }
                
                # 3. Update L1 Cache
                L1_CACHE[symbol] = payload
                
                # 4. Update Redis (L2 Cache)
                try:
                    await redis_client.setex(
                        f"price:{symbol}", 
                        settings.FETCH_INTERVAL_SECONDS + 60, # TTL
                        json.dumps(payload)
                    )
                except Exception as re:
                    logger.error(f"Redis Update Failed for {symbol}: {re}")
                
                # Small delay between symbol updates to prevent thread blocking
                await asyncio.sleep(0.2)
            
            # Wait for next fetch interval
            await asyncio.sleep(settings.FETCH_INTERVAL_SECONDS)
            
        except Exception as global_e:
            logger.error(f"Critical error in fetch loop: {global_e}")
            await asyncio.sleep(5)

# Helper to normalize float types safely
def parseFloat(val):
    try:
        return float(val)
    except:
        return 0.0
