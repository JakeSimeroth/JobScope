"""Application configuration via Pydantic Settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """JobScope configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Anthropic
    anthropic_api_key: str = ""

    # Database
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/jobscope"
    redis_url: str = "redis://localhost:6379/0"

    # Notifications
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Overleaf
    overleaf_git_url: str = ""

    # LinkedIn (optional fallback)
    linkedin_email: str = ""
    linkedin_password: str = ""

    # API Keys
    greenhouse_api_key: str = ""
    newsapi_key: str = ""

    # LaTeX
    latex_compiler: str = "tectonic"

    # Scheduling
    scan_cron_morning: str = "0 8 * * *"
    scan_cron_evening: str = "0 18 * * *"
    timezone: str = "America/Los_Angeles"

    # Paths
    project_root: Path = Path(__file__).resolve().parent.parent
    templates_dir: Path = Path(__file__).resolve().parent.parent / "templates"
    output_dir: Path = Path(__file__).resolve().parent.parent / "output"
    data_dir: Path = Path(__file__).resolve().parent.parent / "data"

    # Matching thresholds
    threshold_apply_now: int = 75
    threshold_strong_match: int = 60
    threshold_worth_reviewing: int = 45


settings = Settings()
