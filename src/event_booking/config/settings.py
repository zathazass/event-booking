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
    "rest_framework",
    "event_booking.adapters.orm",
]

ROOT_URLCONF = "event_booking.config.urls"

# No users until Day 17: turn off session/basic auth (they need django.contrib.auth)
# and the browsable HTML API (it needs templates). JSON in, JSON out.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "EXCEPTION_HANDLER": "event_booking.entrypoints.api.errors.exception_handler",
}

# Fails loudly with KeyError if DATABASE_URL is missing: no silent fallback.
DATABASES = {"default": dj_database_url.parse(os.environ["DATABASE_URL"])}

USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
