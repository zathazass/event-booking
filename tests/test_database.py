"""Smoke tests: Django is configured and reaches Postgres (Day 9 setup)."""

import pytest
from django.db import connection

pytestmark = pytest.mark.django_db


def test_database_is_postgres() -> None:
    assert connection.vendor == "postgresql"


def test_database_answers_a_query() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)
