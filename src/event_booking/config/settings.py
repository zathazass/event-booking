"""Django settings.

Django is an adapter here: the domain (event.py, money.py, ...) never imports it.
Configuration comes from the environment (or the .env file in development).
"""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key")
DEBUG = os.environ.get("DJANGO_DEBUG", "false").lower() == "true"
ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "event_booking.adapters.orm",
]

# Fails loudly with KeyError if DATABASE_URL is missing: no silent fallback.
DATABASES = {"default": dj_database_url.parse(os.environ["DATABASE_URL"])}

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
