from functools import lru_cache
from pathlib import Path
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_file_encoding="utf-8-sig", extra="ignore")
    app_env: str = "dev"
    database_url: str = "postgresql://tomato:tomato_password@localhost:5432/tomato_live"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "local-development-only-change-this-secret"
    jwt_expire_minutes: int = Field(default=1440, ge=1, le=10080)
    webhook_secret: str = "whsec_aiopen_r2_test"
    webhook_max_age_seconds: int = Field(default=300, ge=1)
    enable_eval_hooks: bool = True
    allow_public_tracking: bool = False
    offer_ttl_seconds: int = Field(default=30, ge=5, le=300)
    rider_offline_seconds: int = Field(default=60, ge=5, le=3600)
    dispatch_radius_km: float = Field(default=10, gt=0, le=100)
    dispatch_poll_seconds: float = Field(default=2, ge=0.5, le=30)
    db_pool_max_size: int = Field(default=12,ge=2,le=32)
    enable_eval_ui_demos: bool = False
    dispatch_parallelism: int = Field(default=8,ge=1,le=10)
    dispatch_batch_size: int = Field(default=100,ge=2,le=500)
    dispatch_batching_enabled: bool = False
    dispatch_surge_enabled: bool = False
    batch_pickup_radius_km: float = Field(default=1.5,gt=0,le=5)
    batch_drop_radius_km: float = Field(default=2.0,gt=0,le=10)
    batch_max_extra_km: float = Field(default=1.5,gt=0,le=5)
    batch_min_saving_km: float = Field(default=0.1,ge=0,le=5)
    surge_zone_degrees: float = Field(default=0.02,ge=0.005,le=0.1)
    surge_weight_km: float = Field(default=0.35,ge=0,le=2)
    surge_max_penalty_km: float = Field(default=1.2,ge=0,le=5)
    support_ai_enabled: bool = False
    openai_api_key: str = ''
    openai_model: str = 'gpt-4o-mini'
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def local_environment(self) -> bool:
        return self.app_env.casefold() in {"dev", "test", "development", "local"}

    @property
    def evaluation_environment(self) -> bool:
        return self.app_env.casefold() == 'evaluation'

    @property
    def ui_demos_enabled(self) -> bool:
        return self.enable_eval_hooks and (self.local_environment or (self.evaluation_environment and self.enable_eval_ui_demos))

    @model_validator(mode="after")
    def validate_production(self):
        if not self.local_environment:
            if len(self.jwt_secret) < 32 or self.jwt_secret.startswith(("local-development", "change_me")):
                raise ValueError("Set a strong JWT_SECRET for non-development environments")
            if self.evaluation_environment:
                if self.webhook_secret!="whsec_aiopen_r2_test" or not self.enable_eval_hooks or self.allow_public_tracking:
                    raise ValueError("Evaluation requires the specified test webhook secret, eval hooks, and private tracking")
            else:
                if len(self.webhook_secret) < 32 or self.webhook_secret == "whsec_aiopen_r2_test":
                    raise ValueError("Set a strong WEBHOOK_SECRET for production")
                if self.enable_eval_hooks or self.allow_public_tracking:
                    raise ValueError("Disable ENABLE_EVAL_HOOKS and ALLOW_PUBLIC_TRACKING in production")
        return self

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
