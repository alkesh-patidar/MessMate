import os

class Settings:
    PROJECT_NAME: str = "MessMate"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "messmate_super_secret_key_change_me_in_production_1234567890")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 1 week
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./messmate.db")

settings = Settings()
