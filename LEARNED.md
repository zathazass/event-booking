# Learning Log

## Day 1 (29-11-2026)

1. Keep all tool config (pytest, ruff, mypy) in one `pyproject.toml`.
2. Run the same check command locally, in pre-commit, and in CI.
3. Write the test first and watch it fail; a test that passes first time is suspicious.
4. Read the failure message to confirm it fails for the right reason.
5. Break the code on purpose (mutation check) to prove a test can catch bugs.
6. Use `match=` in `pytest.raises` so the test checks the right error (ruff `PT011`).
7. Put shared fixtures in `conftest.py`, and keep them function-scoped for fresh objects.
8. Keep test constants in `support/data.py`, and never let `src/` import from `tests/`.
9. Use `Decimal` for money and timezone-aware datetimes, never floats or naive datetimes.
10. Inject the clock (`FakeClock`) instead of calling `datetime.now()` in code.
11. Model with objects that have behaviour (`Seat`), not anonymous dicts.
12. Replace magic strings with an `Enum` (`SeatStatus`).
13. Use `@property` for `is_free`; a method without `()` is always truthy, a silent bug.
14. Reject bad input with a clear error instead of silently cleaning it up.
15. Validate everything before storing, so a failed call leaves nothing half-built.
16. Use a `set` when you only ask "seen before?", and a `dict` when you need lookup by key.
17. Don't compare by `hash`, and `__eq__` must take `other: object`.
18. Tell, don't ask: the seat answers `is_free` itself, with no wrapper on `Event`.
19. Remove repeated test setup with an `event` fixture and a `make_event` factory.
20. Split tests by behaviour so each failure points to one cause.
21. Put errors in one `errors.py`, and annotate every function for mypy strict.
22. Finish each day with `pytest && ruff check . && ruff format --check . && mypy`, then commit.