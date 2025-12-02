from __future__ import absolute_import, unicode_literals
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pickuni_backend.settings")

app = Celery("pickuni_backend")

app.config_from_object("django.conf:settings", namespace="CELERY")

app.autodiscover_tasks()
