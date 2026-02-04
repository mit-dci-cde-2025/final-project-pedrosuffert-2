import os

from pydantic import BaseSettings


class Settings(BaseSettings):
    DEBUG_MODE: bool = True
    GROQ_API_KEY: str
    CASHU_MNEMONIC: str = ""
    MINT_URL: str
    DB_PATH: str = os.path.join(os.getcwd(), "data", "wallet")
    MODEL_NAME: str = "llama-3.3-70b-versatile"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
