from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PORT: int = 8005

    class Config:
        env_file = ".env"

settings = Settings()
