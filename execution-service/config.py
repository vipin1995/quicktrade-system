from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8004
    DATABASE_URL: str
    REDIS_URL: str
    RABBITMQ_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    MARKET_DATA_SERVICE_URL: str
    BROKER_API_URL: str
    GATEWAY_SECRET: str = "my-shared-secret-key"

    class Config:
        env_file = ".env"

settings = Settings()
