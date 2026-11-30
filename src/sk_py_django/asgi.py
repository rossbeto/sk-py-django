"""ASGI entry point: ``uvicorn sk_py_django.asgi:application``."""

from django.core.asgi import get_asgi_application

from sk_py_django.config.django import use_environment_settings

use_environment_settings()
application = get_asgi_application()
