import os
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables with safe defaults."""
    
    # CognoDB / Neo4j Bolt connection settings
    cognodb_uri: str = "bolt+s://db-1b881e0f.bravo.databases.cognodb.com"
    cognodb_username: str = "cognodb"
    cognodb_password: str = ""
    cognodb_database: str = "neo4j"
    
    # Driver connection pool and timeout settings
    db_max_connection_lifetime: int = 3600  # seconds
    db_max_connection_pool_size: int = 50
    db_connection_acquisition_timeout: float = 10.0  # seconds
    db_connection_timeout: float = 8.0  # seconds
    
    # Application configuration
    app_name: str = "TechGraph"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in ("production", "prod")

    @property
    def has_credentials(self) -> bool:
        return bool(self.cognodb_uri and self.cognodb_username and self.cognodb_password)


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton of application settings."""
    return Settings()
