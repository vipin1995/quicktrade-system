from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from database import get_db
from models import User, RefreshToken
from schemas import UserCreate, UserResponse, Token, RefreshRequest, RegistrationResponse
from security import get_password_hash, verify_password, create_access_token, get_current_user, create_refresh_token
from config import settings
from redis_client import get_redis
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt, JWTError
from datetime import datetime, timezone, timedelta
import traceback

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=RegistrationResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(User).where(User.username == user_in.username))
        if result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
        
        new_user = User(
            username=user_in.username,
            password_hash=get_password_hash(user_in.password)
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        
        # Create Access Token
        access_token = create_access_token(data={"sub": new_user.username, "user_id": str(new_user.id)})
        
        # Create Refresh Token
        refresh_token_str = create_refresh_token()
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        db_refresh_token = RefreshToken(
            token=refresh_token_str,
            user_id=new_user.id,
            expires_at=expires_at
        )
        db.add(db_refresh_token)
        await db.commit()
        
        return {
            "id": new_user.id,
            "username": new_user.username,
            "balance": new_user.balance,
            "access_token": access_token, 
            "refresh_token": refresh_token_str,
            "token_type": "bearer"
        }
    except Exception as e:
        print("--- REGISTRATION ERROR ---")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == form_data.username))
    user = result.scalars().first()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create Access Token
    access_token = create_access_token(data={"sub": user.username, "user_id": str(user.id)})
    
    # Create Refresh Token
    refresh_token_str = create_refresh_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    
    db_refresh_token = RefreshToken(
        token=refresh_token_str,
        user_id=user.id,
        expires_at=expires_at
    )
    db.add(db_refresh_token)
    await db.commit()
    
    return {
        "access_token": access_token, 
        "refresh_token": refresh_token_str,
        "token_type": "bearer"
    }

@router.post("/refresh", response_model=Token)
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    # Find token in DB
    result = await db.execute(select(RefreshToken).where(RefreshToken.token == payload.refresh_token))
    db_token = result.scalars().first()
    
    if not db_token or db_token.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        if db_token:
            await db.delete(db_token)
            await db.commit()
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    
    # Get user
    result = await db.execute(select(User).where(User.id == db_token.user_id))
    user = result.scalars().first()
    
    # Create new access token
    access_token = create_access_token(data={"sub": user.username, "user_id": str(user.id)})
    
    # Optionally rotate refresh token
    new_refresh_token = create_refresh_token()
    db_token.token = new_refresh_token
    db_token.expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    await db.commit()
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }

from fastapi import Header

@router.post("/logout")
async def logout(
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
        
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials missing (X-User-Id)."
        )
        
    # Delete all Refresh Tokens for this user in DB
    await db.execute(delete(RefreshToken).where(RefreshToken.user_id == x_user_id))
    await db.commit()
    
    return {"message": "Successfully logged out from all sessions"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
