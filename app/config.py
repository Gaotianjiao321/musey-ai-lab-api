"""
Application configuration management using Pydantic Settings.
All configuration values can be overridden via environment variables.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Literal, Any
from pydantic import field_validator, ValidationInfo


# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application configuration"""

    # Application settings
    APP_NAME: str = "MuseSelect API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"

    # Server settings
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 5001

    # Database settings
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "museselect"

    @property
    def DATABASE_URL(self) -> str:
        """Generate async database URL"""
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Generate sync database URL (for Alembic)"""
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )

    # Redis settings
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    @property
    def REDIS_URL(self) -> str:
        """Generate Redis URL"""
        if self.REDIS_PASSWORD:
            return (
                f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}"
                f":{self.REDIS_PORT}/{self.REDIS_DB}"
            )
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # JWT settings
    JWT_SECRET_KEY: str = "PJcQwASE03CEiZ2wzho15iPJUBinihLi"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Security settings
    PASSWORD_BCRYPT_ROUNDS: int = 12
    OSS_ENDPOINT: str = "https://oss-us-east-1.aliyuncs.com"
    OSS_REGION: str = "us-east-1"
    OSS_BUCKET: str = "musetopia-us"
    OSS_ACCESS_KEY: str = ""
    OSS_SECRET_KEY: str = ""
    OSS_DOMAIN: str = ""  # Custom domain for accessing files

    # File upload settings
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: list[str] = ["jpg", "jpeg", "png", "gif", "webp", "mp4", "mov", "webm", "pdf", "doc", "docx"]

    # AI Service settings
    AI_SERVER_URL: str = "https://test-aip.tiangong.tech/aigc-scheduler-server"
    AI_APP_KEY: str = ""
    AI_APP_SECRET: str = ""

    # 302 Provider settings
    PROVIDER_302_BASE_URL: str = "https://api.302.ai"
    PROVIDER_302_API_KEY: str = ""

    # Email settings
    MAIL_HOST: str = "smtp.qiye.aliyun.com"
    MAIL_PORT: int = 465
    MAIL_USERNAME: str = "team@musetech.group"
    MAIL_PASSWORD: str = "GxBhHcRlGuvfNebl"
    MAIL_FROM: str = "team@musetech.group"
    MAIL_FROM_NAME: str = "MuseSelect"
    MAIL_SSL: bool = True
    MAIL_STARTTLS: bool = False
    MAIL_TIMEOUT: int = 5000  # milliseconds

    # Security settings
    PASSWORD_BCRYPT_ROUNDS: int = 12

    # CORS settings
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    @field_validator("CORS_ORIGINS", "CORS_ALLOW_METHODS", "CORS_ALLOW_HEADERS", mode="before")
    @classmethod
    def parse_cors_list(cls, v: Any, info: ValidationInfo) -> list[str]:
        """Parse CORS settings from string or list"""
        if isinstance(v, str):
            # Handle JSON-like string from environment variable
            import json
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                # If not JSON, split by comma
                return [item.strip() for item in v.split(",")]
        return v

    # Logging settings
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: Literal["json", "text"] = "json"

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    """
    Get application settings (cached).
    Uses lru_cache to ensure settings are only loaded once.
    """
    # Ensure .env file exists
    if not ENV_FILE.exists():
        import warnings
        warnings.warn(f".env file not found at {ENV_FILE}")

    return Settings()
