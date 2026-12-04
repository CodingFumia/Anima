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
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "1024"))
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))


settings = Settings()