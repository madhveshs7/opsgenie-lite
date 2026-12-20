import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    APP_ENV: str = "development"
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    RUN_INVESTIGATIONS_INLINE: bool = False
    
    # Database
    MONGODB_URI: Optional[str] = None
    MONGODB_DATABASE: str = "opsgenie_lite"
    
    # LLM Settings
    LLM_PROVIDER: str = "rules"  # 'rules', 'openai', 'gemini', 'anthropic'
    LLM_API_KEY: Optional[str] = None
    LLM_MODEL: Optional[str] = "gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: int = 30
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    
    # Notifications (SMTP)
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM: Optional[str] = None
    NOTIFICATION_EMAIL: Optional[str] = None
    
    # Triage & Correlation Config
    CORRELATION_WINDOW_MINUTES: int = 60
    HISTORICAL_SIMILARITY_THRESHOLD: float = 0.40
    
    # Risk Assessment Weights (Must sum to 1.0)
    WEIGHT_SEVERITY: float = 0.25
    WEIGHT_CORRELATED_ALERTS: float = 0.20
    WEIGHT_HOST_SERVICE_BLAST: float = 0.20
    WEIGHT_TELEMETRY_VIOLATION: float = 0.15
    WEIGHT_DURATION_ESCALATION: float = 0.10
    WEIGHT_DEPENDENCY_FAILURE: float = 0.10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_smtp_configured(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_FROM and self.NOTIFICATION_EMAIL)

    @property
    def is_serverless_inline(self) -> bool:
        return bool(self.RUN_INVESTIGATIONS_INLINE or os.getenv("VERCEL"))


settings = Settings()
