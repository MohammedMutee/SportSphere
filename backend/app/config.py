"""App settings. Everything comes from environment variables (.env locally, dashboard on Render)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _db_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///sportsphere.db")
    # Supabase / Heroku style URLs start with postgres:// but SQLAlchemy wants postgresql://
    # and we pin the psycopg2 driver explicitly (SQLAlchemy 2.1 otherwise expects psycopg 3).
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg2://" + url[len(prefix):]
    return url


class Config:
    SQLALCHEMY_DATABASE_URI = _db_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "72"))

    # Comma separated list, e.g. "http://localhost:5173,https://sportsphere.vercel.app"
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

    # AI providers, tried in order: comma list of gemini | nvidia | anthropic, or "none" (rules only).
    # Empty = auto: every provider whose key is set.
    AI_PROVIDER = os.getenv("AI_PROVIDER", "").lower() or ",".join(
        name for name, key in (("gemini", "GEMINI_API_KEY"), ("nvidia", "NVIDIA_API_KEY"), ("anthropic", "ANTHROPIC_API_KEY"))
        if os.getenv(key)
    ) or "none"
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
    NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b")
    AI_MODERATION = os.getenv("AI_MODERATION", "on").lower() != "off"  # LLM check on each chat message
    AI_TIMEOUT_SECONDS = float(os.getenv("AI_TIMEOUT_SECONDS", "30"))


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    AI_PROVIDER = "none"
