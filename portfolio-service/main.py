from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from config import settings
from database import engine, Base
from redis_client import get_redis
from portfolio import router as portfolio_router
from logger_config import setup_logger

setup_logger("portfolio-service")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
    title="QuickTrade Portfolio Service",
    lifespan=lifespan,
    docs_url=None,  # Disable default docs
    redoc_url=None,  # Disable default redoc
    openapi_url="/portfolio/openapi.json"
)

# CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trace ID HTTP middleware for distributed tracing
import uuid
from fastapi import Request
from logger_config import trace_id_var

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

# Mount local static files for offline Swagger UI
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

app.include_router(portfolio_router)

@app.get("/health")
async def health_check(redis=Depends(get_redis)):
    return {"status": "healthy", "service": "portfolio-service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)
