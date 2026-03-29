from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    gemini_api_key: str = ""
    database_url: str = "sqlite:///./data/companylens.db"
    sec_edgar_user_agent: str = "CompanyLens hackathon@example.com"
    log_level: str = "INFO"
    environment: str = "development"

    data_dir: Path = Path("data")
    raw_dir: Path = Path("data/raw")
    processed_dir: Path = Path("data/processed")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

settings.raw_dir.mkdir(parents=True, exist_ok=True)
settings.processed_dir.mkdir(parents=True, exist_ok=True)
