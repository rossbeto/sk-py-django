"""This service's typed settings: the shared AppSettings plus HTTP, database, broker and job values.

Django's settings modules (``sk_py_django.settings.*``) read from here, so every environment file is
validated by one typed model, exactly as in the FastAPI template.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import ClassVar, Literal, Self

from pydantic import Field, SecretStr, model_validator

from sk_py_django.config.base import AppSettings, env_file

DEV_SECRET_KEY = "django-insecure-local-development-only"  # noqa: S105 - refused outside local (below)


class Settings(AppSettings):
    public_base_url: str = ""
    allowed_hosts: str = Field(
        default="", description="Comma-separated host names; never * when deployed"
    )
    csrf_trusted_origins: str = ""
    docs_enabled: bool = False
    secret_key: SecretStr | None = None
    db_host: str = "127.0.0.1"
    db_port: int = 14232
    db_name: str = "sk_py_django"
    db_user: str = "sk_py_django"
    db_password: SecretStr | None = None
    db_conn_max_age: int = Field(default=60, ge=0)
    job_executor: Literal["celery", "db", "inline"] = "celery"
    job_lease_seconds: int = Field(default=300, ge=10)
    redis_host: str = "127.0.0.1"
    redis_port: int = 14279
    redis_password: SecretStr | None = None

    SECRET_FIELDS: ClassVar[tuple[str, ...]] = ("secret_key", "db_password", "redis_password")

    @model_validator(mode="after")
    def _http_invariants(self) -> Self:
        if self.is_deployed:
            if "*" in self.hosts:
                raise ValueError(f"ALLOWED_HOSTS must not be * in {self.app_env}")
            if not self.public_base_url.startswith("https://"):
                raise ValueError(f"PUBLIC_BASE_URL must be https in {self.app_env}")
        return self

    @property
    def hosts(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]

    @property
    def trusted_origins(self) -> list[str]:
        return [o.strip() for o in self.csrf_trusted_origins.split(",") if o.strip()]

    @property
    def django_secret_key(self) -> str:
        """The injected key; only ``local`` may fall back to the development key."""
        key = self.secret("secret_key")
        if key:
            return key
        if self.is_deployed:
            raise RuntimeError(f"{self.app_env}: SECRET_KEY is not injected")
        return DEV_SECRET_KEY

    @property
    def broker_url(self) -> str:
        password = self.secret("redis_password")
        auth = f":{password}@" if password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/0"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Settings for ``APP_ENV`` (default ``local``), read from ``config/<APP_ENV>.env``."""
    app_env = os.environ.get("APP_ENV", "local")
    return Settings(_env_file=env_file(app_env))  # type: ignore[call-arg]
