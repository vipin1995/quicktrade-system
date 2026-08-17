import asyncio
import random
import time
import logging
from decimal import Decimal
from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from config import settings
from logger_config import setup_logger, trace_id_var

setup_logger("mock-broker-service")

logger = logging.getLogger(__name__)

app = FastAPI(
    title="QuickTrade Mock Broker Service",
    docs_url=None,  # Disable default docs
    redoc_url=None  # Disable default redoc
)

# CORS middleware for cross-origin frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    trace_id = request.headers.get("X-Correlation-ID", "-")
    token = trace_id_var.set(trace_id)
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = trace_id
        return response
    finally:
        trace_id_var.reset(token)

# Mount local static files for offline Swagger UI
app.mount("/static", StaticFiles(directory="static"), name="static")

class OrderRequest(BaseModel):
    user_id: str
    symbol: str
    side: str  # "BUY" or "SELL"
    quantity: int
    price: float

class MockBroker:
    def __init__(self):
        # Transaction rates (Indian Stock Market standards)
        self.brokerage_rate = Decimal("0.0003") # 0.03%
        self.max_brokerage = Decimal("20.00") # Max 20 INR
        self.stt_rate = Decimal("0.001") # 0.1%
        self.exchange_charge_rate = Decimal("0.0000345") # 0.00345%
        self.gst_rate = Decimal("0.18") # 18% GST on brokerage + exchange fees
        self.sebi_rate = Decimal("0.000001") # 0.0001% SEBI fee
        self.stamp_duty_buy_rate = Decimal("0.00015") # 0.015% on buy
        self.stamp_duty_sell_rate = Decimal("0.00000") # 0% on sell

    def calculate_charges(self, side: str, quantity: int, price: float) -> dict:
        val = Decimal(str(price)) * quantity
        
        # 1. Brokerage
        brokerage = val * self.brokerage_rate
        if brokerage > self.max_brokerage:
            brokerage = self.max_brokerage
        
        # 2. STT (Securities Transaction Tax)
        stt = val * self.stt_rate
        
        # 3. Exchange transaction charge
        exchange_charges = val * self.exchange_charge_rate
        
        # 4. GST (18% on Brokerage + Exchange charges)
        gst = (brokerage + exchange_charges) * self.gst_rate
        
        # 5. SEBI turnover fee
        sebi_fees = val * self.sebi_rate
        
        # 6. Stamp duty (only on BUY side)
        stamp_duty = val * (self.stamp_duty_buy_rate if side == "BUY" else self.stamp_duty_sell_rate)
        
        total_charges = brokerage + stt + exchange_charges + gst + sebi_fees + stamp_duty
        
        return {
            "transaction_value": float(val),
            "brokerage": float(brokerage),
            "stt": float(stt),
            "exchange_charges": float(exchange_charges),
            "gst": float(gst),
            "sebi_fees": float(sebi_fees),
            "stamp_duty": float(stamp_duty),
            "total_charges": float(total_charges)
        }

mock_broker = MockBroker()

@app.post("/orders")
@app.post("/")
async def place_order(req: OrderRequest):
    # Validate request inputs
    if req.side not in ["BUY", "SELL"]:
        raise HTTPException(status_code=400, detail="Invalid order side. Must be 'BUY' or 'SELL'.")
    if req.quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be greater than zero.")
    if req.price <= 0:
        raise HTTPException(status_code=400, detail="Price must be greater than zero.")

    # 1. Simulate external network latency (200ms - 500ms)
    latency = random.uniform(0.2, 0.5)
    await asyncio.sleep(latency)

    # 2. Generate unique exchange confirmation order ID
    exchange_order_id = f"EXG-{int(time.time())}{random.randint(100, 999)}"

    # 3. Calculate charges
    charges = mock_broker.calculate_charges(req.side, req.quantity, req.price)
    total_val = charges["transaction_value"]
    total_charges = charges["total_charges"]

    # Net movement is: Value + charges for BUY, and Value - charges for SELL
    net_movement = total_val + total_charges if req.side == "BUY" else total_val - total_charges

    logger.info(f"Placed {req.side} trade {exchange_order_id} on Exchange for User {req.user_id}. "
                f"Net movement: {net_movement:.2f} (latency: {int(latency*1000)}ms)")

    return {
        "success": True,
        "broker_order_id": exchange_order_id,
        "charges": charges,
        "net_amount": float(net_movement),
        "latency_ms": int(latency * 1000)
    }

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

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "mock-broker-service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.PORT, reload=True)
