"""Runtime configuration, sourced from environment variables (.env at repo root)."""
import os

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    """Lightweight settings object (avoids a hard dependency on pydantic-settings)."""

    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./saas.db")
        self.jwt_secret = os.getenv("APP_JWT_SECRET", "dev-insecure-secret-change-me")
        self.jwt_algorithm = "HS256"
        self.jwt_expire_days = int(os.getenv("APP_JWT_EXPIRE_DAYS", "30"))
        # Google OAuth Web client ID. When empty, only dev-login is available.
        self.google_client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
        # Dev-login lets you exercise the app without a Google project.
        self.dev_mode = _bool(os.getenv("AUTH_DEV_MODE"), True)
        # Trial granted to every new account.
        self.trial_days = int(os.getenv("APP_TRIAL_DAYS", "7"))
        self.trial_plan = os.getenv("APP_TRIAL_PLAN", "pro")


settings = Settings()
