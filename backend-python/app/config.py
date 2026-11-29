"""
Application configuration loaded from environment variables and .env file.
"""

from pydantic_settings import BaseSettings
from typing import List
from pathlib import Path
import os
from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_FILE)

class Settings(BaseSettings):
    # Server
    server_port: int = 8081

    # MongoDB
    mongodb_uri: str = os.getenv("MONGODB_URI")
    mongodb_database: str = "leafai_hub"

    # JWT
    jwt_secret: str = "leafai-hub-secret-key-change-in-production-min-256-bits"
    jwt_expiration: int = 86400000  # milliseconds (24 hours)

    # File Upload
    upload_dir: str = "/tmp/uploads" if os.getenv("VERCEL") else "uploads"
    max_file_size: int = 10485760  # 10MB

    # ML Service (overridden at runtime by Vercel service binding ML_SERVICE_URL)
    ml_service_url: str = "http://localhost:5000"
    ml_service_timeout: int = 30000  # milliseconds

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        for env_key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            host = os.getenv(env_key)
            if host:
                origin = host if host.startswith(("http://", "https://")) else f"https://{host}"
                if origin not in origins:
                    origins.append(origin)
        return origins

    @property
    def jwt_expiration_seconds(self) -> int:
        return self.jwt_expiration // 1000

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"


settings = Settings()
