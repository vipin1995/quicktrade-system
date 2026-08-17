from pydantic import BaseModel, ConfigDict
from uuid import UUID
from decimal import Decimal

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: UUID
    balance: Decimal

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

class RegistrationResponse(UserResponse, Token):
    pass

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenData(BaseModel):
    username: str | None = None
