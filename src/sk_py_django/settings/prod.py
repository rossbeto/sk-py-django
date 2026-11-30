"""Settings for ``prod``."""

from sk_py_django.settings.deployed import *  # noqa: F403

SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
