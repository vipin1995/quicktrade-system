import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8002
    REDIS_URL: str = "redis://localhost:6379/0"
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/quicktrade"
    FETCH_INTERVAL_SECONDS: int = 10
    # List of symbols to watch
    WATCHLIST: list[str] = ["RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "SBIN", "BHARTIARTL", "LICI", "ITC", "HINDUNILVR"]
    GATEWAY_SECRET: str = "my-shared-secret-key"

    class Config:
        env_file = ".env"

settings = Settings()
