from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080  # 7 days

    default_llm_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""

    storage_backend: Literal["local", "s3"] = "local"
    storage_local_path: str = "/app/uploads"
    s3_endpoint_url: str = "http://minio:9000"
    s3_bucket_name: str = "chatintel"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"

    redis_url: str = "redis://redis:6379/0"
    allowed_origins: str = "http://localhost:5173,http://localhost:3000"

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]


settings = Settings()
