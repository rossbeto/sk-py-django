"""The Celery application (job_executor=celery): ``celery -A sk_py_django worker``."""

from celery import Celery

from sk_py_django.config.django import use_environment_settings

use_environment_settings()
app = Celery("sk_py_django")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks(["sk_py_django.jobs"])
