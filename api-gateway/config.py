from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8000
    REDIS_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    GATEWAY_SECRET: str = "my-shared-secret-key"
    
    AUTH_SERVICE_URL: str
    MARKET_DATA_SERVICE_URL: str
    ORDER_SERVICE_URL: str
    PORTFOLIO_SERVICE_URL: str

    class Config:
        env_file = ".env"

settings = Settings()
