from __future__ import annotations

from urllib.parse import quote

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "payments-service"
    env: str = "local"
    debug: bool = False

    # auth
    api_key: str = "changeme"

    # server
    host: str = "0.0.0.0"  # noqa: S104
    port: int = 8000
    log_level: str = "INFO"

    # worker / processing
    payment_gateway_min_delay_seconds: float = 2.0
    payment_gateway_max_delay_seconds: float = 5.0
    webhook_timeout_seconds: float = 5.0
    outbox_max_retry_delay_seconds: float = 60.0

    # rabbit
    rabbit_prefetch_count: int = 10
    rabbit_retry_ttl_ms: int = 2000

    # graceful shutdown
    graceful_shutdown_timeout_seconds: float = 30.0

    # db
    db_user: str = "postgres"
    db_password: str = "postgres"  # noqa: S105
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "payments"

    @property
    def database_url(self) -> str:
        password = quote(self.db_password, safe="")
        return f"postgresql+asyncpg://{self.db_user}:{password}@{self.db_host}:{self.db_port}/{self.db_name}"

    # rabbit
    rabbit_user: str = "guest"
    rabbit_password: str = "guest"  # noqa: S105
    rabbit_host: str = "localhost"
    rabbit_port: int = 5672
    rabbit_vhost: str = "/"

    @property
    def rabbit_url(self) -> str:
        password = quote(self.rabbit_password, safe="")
        vhost = self.rabbit_vhost.lstrip("/")
        vhost_path = "" if vhost == "" else f"/{quote(vhost, safe='')}"
        return f"amqp://{self.rabbit_user}:{password}@{self.rabbit_host}:{self.rabbit_port}{vhost_path}"

app_settings = Settings()
