"""Which Django settings module runs: ``sk_py_django.settings.<APP_ENV>`` (default local)."""

from __future__ import annotations

import os

ENVIRONMENTS = ("local", "ci", "stg", "prod")


def settings_module() -> str:
    app_env = os.environ.get("APP_ENV", "local")
    if app_env not in ENVIRONMENTS:
        raise RuntimeError(f"APP_ENV must be one of {', '.join(ENVIRONMENTS)}, not {app_env!r}")
    return f"sk_py_django.settings.{app_env}"


def use_environment_settings() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module())
