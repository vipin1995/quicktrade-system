from pydantic import BaseModel, Field, conint
from uuid import UUID
from decimal import Decimal
from datetime import datetime
from enum import Enum
from typing import Optional

class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderCreate(BaseModel):
    symbol: str = Field(..., example="NIFTY_50")
    side: OrderSide
    quantity: int = Field(..., gt=0, example=5)

class OrderRequest(BaseModel):
    symbol: str = Field(..., example="NIFTY_50")
    quantity: int = Field(..., gt=0, example=5)


class OrderResponse(BaseModel):
    id: UUID
    user_id: UUID
    symbol: str
    side: str
    quantity: int
    price_at_order: Optional[Decimal]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: UUID
    username: str
    balance: Decimal

    class Config:
        from_attributes = True
