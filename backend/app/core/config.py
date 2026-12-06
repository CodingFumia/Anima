import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class Settings:
    LLM_BASE_URL = os.getenv(
        "LLM_BASE_URL",
        "http://127.0.0.1:8080/v1"
    ).rstrip("/")

    LLM_MODEL = os.getenv("LLM_MODEL", "qwen3-8b")
    LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
    LLM_CONTEXT_WINDOW = int(os.getenv("LLM_CONTEXT_WINDOW", "4096"))
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))

    APP_ENV = os.getenv("APP_ENV", "development")

    DATA_DIR = Path(
        os.getenv("DATA_DIR", str(BASE_DIR / "data"))
    ).expanduser()

    if not DATA_DIR.is_absolute():
        DATA_DIR = BASE_DIR / DATA_DIR

    DATABASE_PATH = DATA_DIR / "anima.db"


settings = Settings()
