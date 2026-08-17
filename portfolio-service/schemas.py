from pydantic import BaseModel
from decimal import Decimal
from uuid import UUID
from datetime import datetime
from typing import Optional, List

class BalanceResponse(BaseModel):
    balance: Decimal

    class Config:
        from_attributes = True

class HoldingResponse(BaseModel):
    symbol: str
    quantity: int

    class Config:
        from_attributes = True

class OrderHistoryResponse(BaseModel):
    id: UUID
    symbol: str
    side: str
    quantity: int
    price_at_order: Optional[Decimal] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
