"""Migrations: complete and reversible (Day 10)."""

import pytest
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.recorder import MigrationRecorder

APP = "orm"


@pytest.mark.django_db
def test_t10_2_no_missing_migrations() -> None:
    # Exits with SystemExit(1) if any model change has no migration.
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)


def _applied(app: str) -> set[str]:
    return {
        name
        for app_label, name in MigrationRecorder(connection).applied_migrations()
        if app_label == app
    }


@pytest.mark.django_db(transaction=True)  # migrate runs DDL and must really commit
def test_t10_1_migrations_up_down_up() -> None:
    graph = MigrationLoader(connection).graph
    (latest,) = graph.leaf_nodes(APP)
    (previous,) = graph.node_map[latest].parents
    try:
        call_command("migrate", APP, "zero", verbosity=0)  # empty database
        assert _applied(APP) == set()

        call_command("migrate", APP, verbosity=0)  # 1. up to the latest
        assert latest[1] in _applied(APP)

        call_command("migrate", APP, previous.key[1], verbosity=0)  # 2. down one step
        assert latest[1] not in _applied(APP)
        assert previous.key[1] in _applied(APP)

        call_command("migrate", APP, verbosity=0)  # 3. up again
        assert latest[1] in _applied(APP)
    finally:
        call_command("migrate", APP, verbosity=0)  # leave the schema for other tests
