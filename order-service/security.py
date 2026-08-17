from config import settings
from fastapi import Depends, HTTPException, status, Header
from database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import User

async def get_current_user(
    x_user_id: str = Header(None),
    x_gateway_secret: str = Header(None),
    db: AsyncSession = Depends(get_db)
):
    # Verify Gateway Secret
    if settings.GATEWAY_SECRET and x_gateway_secret != settings.GATEWAY_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Direct access to this service is forbidden. Please access via the API Gateway."
        )

    # Verify User ID exists
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials missing (X-User-Id)."
        )
        
    result = await db.execute(select(User).where(User.id == x_user_id))
    user = result.scalars().first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found."
        )
    return user


