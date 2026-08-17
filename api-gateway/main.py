import httpx
import logging
import uuid
import time
from datetime import datetime, timezone
from fastapi import FastAPI, Request, Response, HTTPException, status, Depends
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from jose import JWTError, jwt
from config import settings
from redis_client import get_redis
from logger_config import setup_logger, trace_id_var

setup_logger("api-gateway")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="QuickTrade API Gateway",
    docs_url=None,
    redoc_url=None
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Dummy Authorization Scheme for Swagger UI
from fastapi.security import HTTPBearer
security_scheme = HTTPBearer()

@app.get("/dummy-auth-for-docs", dependencies=[Depends(security_scheme)], include_in_schema=False)
async def dummy_auth():
    pass

# 2. Mount local static files for offline Swagger UI
app.mount("/static", StaticFiles(directory="static"), name="static")

# 3. Explicit /openapi.json route to prevent wildcard route interception
@app.get("/openapi.json", include_in_schema=False)
async def get_openapi_json():
    return get_openapi(
        title=app.title,
        version="1.0.0",
        routes=app.routes
    )

# 4. Aggregated Swagger UI docs routes (Isolated endpoints to prevent Swagger UI conflicts)
@app.get("/docs", include_in_schema=False)
async def docs_gateway():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="API Gateway - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )

@app.get("/docs/auth", include_in_schema=False)
async def docs_auth():
    return get_swagger_ui_html(
        openapi_url="/auth/openapi.json",
        title="Auth Service - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )

@app.get("/docs/market", include_in_schema=False)
async def docs_market():
    return get_swagger_ui_html(
        openapi_url="/market/openapi.json",
        title="Market Data Service - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )

@app.get("/docs/orders", include_in_schema=False)
async def docs_orders():
    return get_swagger_ui_html(
        openapi_url="/orders/openapi.json",
        title="Order Service - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )

@app.get("/docs/portfolio", include_in_schema=False)
async def docs_portfolio():
    return get_swagger_ui_html(
        openapi_url="/portfolio/openapi.json",
        title="Portfolio Service - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png"
    )


# 5. Gateway Health Check (explicitly declared before wildcard)
@app.get("/health")
async def health(redis=Depends(get_redis)):
    redis_alive = False
    try:
        await redis.ping()
        redis_alive = True
    except:
        pass
    return {"status": "healthy", "redis_connected": redis_alive, "service": "api-gateway"}

# 6. Distributed Tracing Correlation Middleware
@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    trace_id = request.headers.get("X-Correlation-ID")
    if not trace_id:
        trace_id = f"tr-{uuid.uuid4().hex[:8]}"
    
    token = trace_id_var.set(trace_id)
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = trace_id
        return response
    finally:
        trace_id_var.reset(token)

# 7. Redis-backed Sliding Window Rate Limiter
@app.middleware("http")
async def rate_limiter(request: Request, call_next):
    path = request.url.path
    if request.method == "OPTIONS" or path in ["/health", "/docs", "/openapi.json"] or path.startswith("/static"):
        return await call_next(request)

    client_ip = request.client.host
    redis = await get_redis()
    
    key = f"rate:{client_ip}:{int(time.time() // 60)}"
    try:
        requests_count = await redis.incr(key)
        if requests_count == 1:
            await redis.expire(key, 60)
            
        if requests_count > 300:  # Allow 300 requests per minute for live market dashboard
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return Response(
                content="Too Many Requests. Rate limit of 300 requests/min exceeded.",
                status_code=429,
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "*",
                    "Access-Control-Allow-Headers": "*",
                }
            )
    except Exception as e:
        logger.error(f"Redis rate limiter error: {e}")
        pass

    return await call_next(request)

# 8. Route Prefix Mapping Definitions
SERVICE_MAP = {
    "/auth": settings.AUTH_SERVICE_URL,
    "/market": settings.MARKET_DATA_SERVICE_URL,
    "/orders": settings.ORDER_SERVICE_URL,
    "/portfolio": settings.PORTFOLIO_SERVICE_URL,
}

def is_public_path(path: str, method: str) -> bool:
    if path in ["/auth/register", "/auth/login", "/auth/refresh"]:
        return True
    if path.startswith("/market/price/") or path.startswith("/market/stocks/") or path.startswith("/market/candles/"):
        return True
    if path.endswith("/openapi.json") or path.startswith("/docs") or path == "/health" or path.startswith("/static"):
        return True
    return False

# Downstream Request Proxy Client
client = httpx.AsyncClient()

# 9. Wildcard Gateway Router (placed at the bottom to prevent greedy capturing)
@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def route_gateway(request: Request, path: str):
    full_path = "/" + path
    
    # Identify target microservice
    target_service_url = None
    for prefix, url in SERVICE_MAP.items():
        if full_path.startswith(prefix):
            target_service_url = url
            break
            
    if not target_service_url:
        raise HTTPException(status_code=404, detail="Service endpoint not found.")

    # Validate Authentication if route is protected
    user_id = None
    username = None
    
    if not is_public_path(full_path, request.method):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication token missing or invalid.")
            
        token_str = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token_str, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            user_id = payload.get("user_id")
            username = payload.get("sub")
            jti = payload.get("jti")
            
            if not user_id or not username or not jti:
                raise HTTPException(status_code=401, detail="Could not validate credentials.")
                
            # Verify Token Blacklist in Redis
            redis = await get_redis()
            blacklisted = await redis.get(f"blacklist:{jti}")
            if blacklisted:
                raise HTTPException(status_code=401, detail="Token has been revoked.")
                
            # Intercept and Blacklist token at Gateway on logout
            if full_path == "/auth/logout":
                exp = payload.get("exp")
                if exp:
                    now = datetime.now(timezone.utc).timestamp()
                    ttl = int(exp - now)
                    if ttl > 0:
                        await redis.setex(f"blacklist:{jti}", ttl, "true")
                        logger.info(f"Blacklisted access token (jti: {jti}) on logout")
                
        except JWTError:
            raise HTTPException(status_code=401, detail="Could not validate credentials.")

    # Forward headers and payload downstream
    headers = dict(request.headers)
    
    if user_id:
        headers["X-User-Id"] = user_id
    if username:
        headers["X-User-Name"] = username
        
    headers["X-Gateway-Secret"] = settings.GATEWAY_SECRET
    headers["X-Correlation-ID"] = trace_id_var.get()
    
    headers.pop("host", None)
    headers.pop("content-length", None)

    target_url = f"{target_service_url}{full_path}"
    if request.url.query:
        target_url += f"?{request.url.query}"
        
    req_body = await request.body()
    
    try:
        response = await client.request(
            method=request.method,
            url=target_url,
            headers=headers,
            content=req_body,
            timeout=30.0
        )
        
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers)
        )
    except httpx.RequestError as e:
        logger.error(f"Gateway failed to contact target microservice {target_url}: {e}")
        raise HTTPException(status_code=503, detail="Target microservice unavailable.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)
