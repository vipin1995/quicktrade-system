from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import Order, Portfolio, User
from schemas import BalanceResponse, HoldingResponse, OrderHistoryResponse
from security import get_current_user
from typing import List

router = APIRouter(prefix="/portfolio", tags=["Portfolio"])

@router.get("/balance", response_model=BalanceResponse)
async def get_balance(current_user: User = Depends(get_current_user)):
    """Retrieve the authenticated user's current cash balance."""
    return {"balance": current_user.balance}

@router.get("/holdings", response_model=List[HoldingResponse])
async def get_holdings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve the authenticated user's current stock holdings."""
    result = await db.execute(
        select(Portfolio).where(Portfolio.user_id == current_user.id)
    )
    holdings = result.scalars().all()
    return holdings

@router.get("/history", response_model=List[OrderHistoryResponse])
async def get_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve the authenticated user's order execution logs chronologically."""
    result = await db.execute(
        select(Order).where(Order.user_id == current_user.id).order_by(Order.created_at.desc())
    )
    history = result.scalars().all()
    return history
