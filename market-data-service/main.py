import json
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from config import settings
from redis_client import redis_client, get_redis
from fetcher import fetch_market_data, L1_CACHE
import asyncio
from logger_config import setup_logger

setup_logger("market-data-service")

from catalog import catalog_manager
from candles import generate_historical_candles, candle_aggregator, get_base_price
from fastapi import WebSocket, WebSocketDisconnect, Query

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load catalog of all NSE stocks
    catalog_manager.load_catalog()
    # Start the background market data fetcher
    task = asyncio.create_task(fetch_market_data())
    yield
    # Cleanup
    task.cancel()

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="QuickTrade Market Data Service",
    lifespan=lifespan,
    docs_url=None,  # Disable default docs
    redoc_url=None,  # Disable default redoc
    openapi_url="/market/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount local static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )

from fastapi import Header

async def verify_gateway_secret(x_gateway_secret: str = Header(None)):
    if settings.GATEWAY_SECRET and x_gateway_secret != settings.GATEWAY_SECRET:
        raise HTTPException(
            status_code=403,
            detail="Direct access to this service is forbidden. Please access via the API Gateway."
        )

# Stock Catalog Search Endpoint (All NSE/BSE Equities)
@app.get("/market/stocks/search", dependencies=[Depends(verify_gateway_secret)])
async def search_stocks(q: str = Query("", description="Query symbol or company name"), limit: int = 20):
    return catalog_manager.search(q, limit)

# Stock Info Endpoint
@app.get("/market/stocks/info/{symbol}", dependencies=[Depends(verify_gateway_secret)])
async def get_stock_info(symbol: str):
    return catalog_manager.get_stock(symbol)

# Historical OHLC Candlestick Endpoint for TradingView Charts
@app.get("/market/candles/{symbol}", dependencies=[Depends(verify_gateway_secret)])
async def get_candles(
    symbol: str, 
    timeframe: str = Query("1m", description="Candle timeframe: 1m, 5m, 15m, 1h, 1d"), 
    limit: int = Query(150, ge=10, le=1000)
):
    candles = generate_historical_candles(symbol, timeframe, limit)
    return {
        "symbol": symbol.upper(),
        "timeframe": timeframe,
        "candles": candles
    }

# Real-Time WebSocket Streaming for Candlestick Ticks
@app.websocket("/market/ws/candles/{symbol}")
async def websocket_candles(websocket: WebSocket, symbol: str, timeframe: str = "1m"):
    await websocket.accept()
    symbol = symbol.upper()
    try:
        while True:
            # Get latest L1 or calculated price
            current_record = L1_CACHE.get(symbol)
            if current_record:
                price = current_record["price"]
            else:
                base = get_base_price(symbol)
                # Random walk tick variation
                change = random.uniform(-0.001, 0.001)
                price = round(base * (1.0 + change), 2)
            
            # Aggregate price into live candle bar
            live_candle = candle_aggregator.process_tick(symbol, price, timeframe)
            
            await websocket.send_json({
                "type": "candle_tick",
                "symbol": symbol,
                "price": price,
                "candle": live_candle
            })
            
            await asyncio.sleep(1.0) # Tick stream every 1 sec
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"WebSocket Error for {symbol}: {e}")

@app.get("/market/price/{symbol}", dependencies=[Depends(verify_gateway_secret)])
async def get_price(symbol: str, redis=Depends(get_redis)):
    symbol = symbol.upper().replace(' ', '_')
    data = None
    source = "redis"

    # 1. Try Redis (L2 Cache)
    try:
        raw_data = await redis.get(f"price:{symbol}")
        if raw_data:
            data = json.loads(raw_data)
    except Exception as e:
        # Redis is down - log and fallback to L1
        print(f"Redis Connection Error: {e}")
        source = "l1_cache"

    # 2. Fallback to L1 Cache (In-Memory)
    if not data:
        data = L1_CACHE.get(symbol)
        source = "l1_cache"

    if not data:
        # Dynamically populate L1_CACHE for searched stocks
        base_p = get_base_price(symbol)
        data = {"price": base_p, "timestamp": time.time()}
        L1_CACHE[symbol] = data
        source = "generated"

    # 3. Staleness Logic
    now = time.time()
    age = now - data['timestamp']
    is_stale = age > 30  # Mark as stale if older than 30s
    
    return {
        "symbol": symbol, 
        "price": data['price'],
        "stale": is_stale,
        "age_seconds": int(age),
        "source": source
    }

@app.get("/health")
async def health(redis=Depends(get_redis)):
    redis_alive = False
    try:
        await redis.ping()
        redis_alive = True
    except:
        pass
        
    return {
        "status": "healthy" if redis_alive else "degraded",
        "redis_connected": redis_alive,
        "l1_cache_size": len(L1_CACHE),
        "catalog_size": len(catalog_manager.get_all_symbols())
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)

