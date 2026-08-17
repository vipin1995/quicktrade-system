from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8001
    DATABASE_URL: str
    REDIS_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    GATEWAY_SECRET: str = "my-shared-secret-key"

    class Config:
        env_file = ".env"

settings = Settings()
