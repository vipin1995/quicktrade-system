from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8006
    DATABASE_URL: str
    REDIS_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    GATEWAY_SECRET: str = "my-shared-secret-key"

    class Config:
        env_file = ".env"

settings = Settings()
