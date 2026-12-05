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

## Day 2 (30-11-2026)

1. Write only the code the current test demands; an unused parameter like `now` is fine until a test needs it.
2. Check the whole state, not one field: a failed operation must leave no trace (T2.3).
3. Use a snapshot helper that returns plain data (`list` of tuples) so `==` works and pytest shows exactly what differed.
4. Don't compare by hash for tests; a hash hides what changed when the test fails.
5. Keep test helpers in `tests/support/` and read only public properties, never `_status`.
6. A mutation check changes one thing and must fail at the line you predicted; if setup fails first, the mutation was too broad.
7. Predict the failure before running a mutation, then `git restore` the file afterwards.
8. Derive boundary times from constants (`EVENT_SALES_OPEN - timedelta(seconds=1)`) instead of typing datetimes by hand.
9. Sales window is `open <= now < close`: the start is included and the end is excluded.
10. Test exact boundary instants, plus one second either side, to catch off-by-one bugs.
11. Reject a naive `now` with a clear `ValueError` before comparing, instead of letting a confusing `TypeError` happen.
12. Order of checks is a design decision: validate input, then sales window, then seat lookup.
13. Use `find_seat` instead of looping again, so an unknown label raises instead of silently doing nothing.
14. Check before changing: `Seat.book` must raise before it sets status or owner.
15. Give each error message a short, stable phrase and use it in `match=` (`"sales open"` vs `"sales closed"`) so tests can't pass via the wrong branch.
16. An f-string without placeholders is a lint error (`F541`); keep error messages consistent.
17. Use a plain string for the customer until a test forces a `Customer` class; don't build things early.
18. Assert the second half of a rule too (T2.2: Bob fails *and* A1 still belongs to Alice).
19. A read-only `@property` (`owner`) stops outside code from changing private state.
20. Annotate nullable attributes honestly (`str | None`) so mypy strict agrees with the code.