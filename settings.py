import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

LANGSMITH_TRACING_ENABLED = os.getenv(
    "LANGSMITH_TRACING", "false"
).strip().lower() in {"1", "true", "yes", "on"}
TRACING_VALUE = "true" if LANGSMITH_TRACING_ENABLED else "false"
os.environ["LANGSMITH_TRACING"] = TRACING_VALUE
os.environ["LANGCHAIN_TRACING_V2"] = TRACING_VALUE

DB_PATH = os.getenv("SHOPPING_DB_PATH") or str(PROJECT_DIR / "store.db")

GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "qwen/qwen3.8-27b")
GROQ_CHAT_TEMPERATURE = float(os.getenv("GROQ_CHAT_TEMPERATURE", "0"))
GROQ_CHAT_MAX_TOKENS = int(os.getenv("GROQ_CHAT_MAX_TOKENS", "800"))
GROQ_VISION_MODEL = os.getenv(
    "GROQ_VISION_MODEL", "qwen/qwen3.8-27b"
)
GROQ_VISION_TEMPERATURE = float(os.getenv("GROQ_VISION_TEMPERATURE", "0"))
GROQ_VISION_MAX_TOKENS = int(os.getenv("GROQ_VISION_MAX_TOKENS", "300"))
