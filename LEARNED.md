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

## Day 2 (05-12-2026)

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

## Day 3 (05-12-2026)

1. Define a `Protocol` (`Clock`) in `src/` for the shape you need; real and fake implementations both match it without inheritance.
2. Annotate `src/` parameters with the Protocol (`Clock`), and test fixtures with the concrete fake (`FakeClock`) so tests can use `advance` and `set`.
3. Only `SystemClock` may call `datetime.now(`; everything else asks the injected clock (T3.6).
4. Mypy catches signature drift between fake and real; contract tests catch behaviour drift.
5. A fixture belongs in a test's signature only if the test uses it directly.
6. Share one `FakeClock` between the `event` fixture and the test, so `clock.advance(...)` moves the time the event sees.
7. Don't free a seat with a timer; compute "is the hold active?" from `now < expires_at`.
8. Boundary: a hold is active while `now < expires_at`, so at exactly 10:10:00 the seat is free again.
9. Store `expires_at` directly instead of `held_at` plus a helper.
10. Pass a plain `now` into `Seat.hold`, not the whole clock; the seat only needs a moment.
11. Check before changing: raise before touching status, owner or expiry.
12. A test with no assert passes if nothing raises; assert owner and expiry too.
13. Keep a test's own expected constant (`EXPECTED_HOLD_DURATION`) separate from the production one, so a wrong value can't pass silently.
14. Order of checks matters: the specific error (`AlreadyHeldError`) before the general one (`SeatUnavailableError`).
15. Make state checks depend on time (`_is_hold_active(now)`), or an expired hold will still block its owner.
16. Use `grep` (and ruff `DTZ`) to enforce "no real time in code".

## Day 4 (6,7,8,11,12 -12-2026)

1. Build dependencies first: `Money`, then categories and prices, then discount codes. Start with the tests nothing else depends on.
2. Money is a frozen dataclass with `Decimal` only; floats, ints and bools are rejected with `TypeError`.
3. Always `Decimal("0.1")` from a string, never `Decimal(0.1)`.
4. Value objects (`Money`) get value equality; entities (`Seat`) keep identity.
5. Return `NotImplemented` from operators for unsupported types, so Python raises a clean `TypeError`; use `other: object` in the signature.
6. A negative test that passes before you write code is suspicious; check which line actually raised (a missing constructor argument raised a `TypeError` that matched by accident).
7. Money guards (`+`, `-`, `>`) raise `CurrencyMismatchError` for different currencies.
8. `Money * Money` is meaningless; multiply only by a plain `int`, and reject `bool` explicitly.
9. Round with `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`, once, at the end.
10. Pick a rounding test value that separates half-up from half-even (0.125 gives 0.13 vs 0.12).
11. Round a percent discount once on the total, not per ticket; pin it with a test (three tickets at 999 and 12.5% give 374.63).
12. A method name beats an operator when the meaning is ambiguous (`percentage()` instead of `/`).
13. Assert literal expected values from the PDF, never values computed by the code under test.
14. Keep an independent copy of constants in `data.py` for tests, so a wrong production value cannot pass silently.
15. Price belongs to the event's category, not to the seat or a global constant (Akila and Rahul charge differently).
16. Introduce a new constructor argument gradually: optional first, required last; commit after every green step.
17. Validate everything first, then mutate; a failed constructor must not leave seats half-assigned.
18. A `Hold` is a frozen record, so the price is locked by construction (T4.5); the seat's live price can still change.
19. In T4.5 also assert the live price moved, otherwise a `set_category_price` that does nothing would pass.
20. Compute anything that can raise (like `price`) before changing state.
21. Separate pricing from holding: `price_order` is a pure function returning a `PriceBreakdown`.
22. Order of calculation: tickets, minus discount (capped at the tickets total), plus fees; fees are never discounted (T4.7).
23. Use `Enum` for reasons (`RejectionReason`) and assert `exc_info.value.reason`, not message text.
24. Order of checks is a decision: not found, expired, already used, used up; write it in a comment and protect it with tests.
25. Expiry boundary matches holds: expired when `now >= expires_at`.
26. Keep a rule in one place: `DiscountCode.is_exhausted(used)` handles `None` or `0` meaning unlimited, and satisfies mypy narrowing.
27. Parametrize tests that share a behaviour (`pytest.param(..., id="float")`) so each failing case is reported separately.
28. Name tests `subject_situation_result`; use a T-id only when the test maps to a PDF row.
29. Mutation check: change one thing, predict which test fails, confirm, then `git restore`.
30. Don't over-build: no strategies (Day 5) and no multi-seat bookings (Day 6) yet.

## Day 5 (12,15 -12-2026)

1. Strategy pattern: each discount rule is its own small class with one method, `discount(ticket_prices, now) -> Money`.
2. `PricingStrategy` is a `Protocol`: strategies match it by shape, with no inheritance, just like `FakeClock` and `Clock`.
3. Every strategy takes the same arguments (`now` included), even ones that ignore them; the caller should never need to know which strategy it holds.
4. `DiscountCode` holds its strategy instead of `kind` + `value` + an `if` chain; the `if` chain had to change for every new rule.
5. Refactor in small green steps with the Day 4 suite as the guard (T5.6): the old tests prove the behaviour did not move.
6. Open/closed (T5.5): a new rule (`FirstFreeStrategy`) is added without editing `price_order`; check with `git diff --stat` that only new or test files changed.
7. Strategies are frozen dataclasses: small value objects, safe to share between codes.
8. `PercentStrategy` sums first, then rounds once; per-ticket rounding drifts (3 × ₹999 at 12.5% must give ₹374.63).
9. Early bird applies only while `now < cutoff`; exactly at the cutoff it gives zero (T5.4), the same boundary rule as holds and codes.
10. Time-based rules take `now` as a parameter, so tests pick the moment with the clock instead of waiting.
11. `PriceBreakdown.tickets` is the undiscounted sum; assert `discount == 200` and `tickets - discount == 800` (T5.3), not `tickets == 800`.
12. Test strategies directly as well as through `price_order`; a direct test points at the broken piece faster.
13. `price_order` still caps the discount at the tickets total, whatever the strategy returns; the cap lives in one place, not in every strategy.
14. Delete dead code after a refactor (`DiscountKind` was removed on Day 7).
15. Open design note: early bird is automatic by date, not a typed code; modelled as a `DiscountCode` for now, revisit when pricing is wired into holds (stack with a code, or larger wins?).

## Day 6 (15,19 -12-2026)

1. "All or nothing" is a claim about state, not about the exception: after a refused call, assert the seats are unchanged (`snapshot_event` before and after).
2. Put the failing item last in a test (`["A6", "A4"]`), so the code has a chance to do damage first; with the bad seat first, a broken loop still passes.
3. Split "can I?" from "do it": `Seat.ensure_holdable` raises but never mutates; `Seat.hold` calls it first.
4. A multi-object change runs in three phases: resolve (find every seat), validate (check every seat), apply (mutate every seat). Only the last phase changes anything.
5. Resolving first also protects against unknown labels in the middle of a request.
6. Read the clock once per operation (`now = self._clock.now()`) and pass it down, so every seat sees the same moment.
7. The ticket limit is per customer across active holds, not per request: `active + requested > 6`.
8. Expired holds stop counting automatically because counting reuses `_is_hold_active(now)`; one rule, one place.
9. Test the limit at the boundary: at 9:59 the hold still counts, at exactly 10:00 it doesn't (`now < expires_at`).
10. A test with no assert, or one that passes before the feature exists (old T6.4), proves nothing; make it able to fail.
11. Add a guard test for the opposite mistake (Bob is not blocked by Alice's holds) so a fix can't over-correct.
12. Mutation checks: `<` to `<=` kills the exact-expiry tests; dropping `active +` kills T6.3 and the 9:59 test.
13. `make check` must run pytest; prove it by breaking a test and watching it go red.
14. ~~Open design debt~~ Resolved on Day 7: `hold_seat(label) -> Hold` for one seat, `hold_seats(labels) -> Booking` for many; `Booking.price` comes from `price_order` and is locked at hold time (₹3,150 for A3 to A5).
15. A rule must hold on every path: the 6-ticket limit (BR-4) first applied only to `hold_seats`; a single `hold_seat` let a 7th seat through until a test proved it.

## Day 7 (19-12-2026) — Review day

1. A review day builds no features: it measures what exists against coverage, complexity, glossary and readability (T7.1 to T7.4).
2. Coverage (T7.1) was 99%, but the missing lines mattered: `CategoryNotFoundError` had never been raised by any test.
3. A test written after the code passes first time; prove it with a mutation (return the first category instead of raising) before trusting it.
4. A "changes nothing" assert guards a different bug from the `raises`: code that mutates first and validates after.
5. McCabe complexity counts the paths through a function (+1 per `if`, `for`, `while`, `except`); roughly the minimum number of tests to cover it.
6. Turn the rule on before refactoring (ruff `C90`, `max-complexity = 8`) so the check goes red first and stays enforced.
7. Repeated `if` pairs are a helper waiting to be written: `_require_aware(field, value)` took `_validate` from 9 to 3.
8. A helper that returns its narrowed value (`datetime`, not `datetime | None`) lets mypy trust the result.
9. A guard turns a confusing crash into a clear error: without the `tzinfo` check, Python raised `TypeError` when comparing naive and aware datetimes.
10. Use the glossary's words in code (T7.3): `sales_start`/`sales_end`, not `sales_open`/`sales_close`; rename identifiers, keep plain-English messages.
11. mypy strict makes a rename safe: any missed reference fails as an unknown attribute or keyword.
12. A boundary needs its own test: "end before start" can't tell `>` from `>=`; only `start == end` can (zero-length window now rejected).
13. A multi-seat hold is a `Booking` (glossary: "Booking in state HELD"); one `Hold` per seat inside it, price from `price_order`, locked at hold time (BR-5).
14. A `str | list[str]` parameter usually hides two methods; splitting into `hold_seat` and `hold_seats` made each simpler to read and test.
15. Follow the PDF's scenario exactly: T6.2 with Bob on A4 and Alice asking A3, A4, A5 is stronger than my version, because A3 comes before the bad seat.
16. Every path must enforce a rule: once split, `hold_seat` needed `_check_ticket_limit(customer, 1, now)` too.
17. Check order is a decision even inside one method: the limit now fires before `AlreadyHeldError` for a customer at 6.
18. Test names should read as business rules (T7.4): subject, situation, outcome; T-ids only for real PDF rows; no typos.
19. Split tests by topic (event, holds, money, pricing, discounts, category) so `pytest --collect-only` reads like chapters.
20. Delete tests that add nothing: one with no assert, two exact duplicates.
21. When moving many tests, compare the collected test list before and after (119 → 116, 0 missing, 0 unexpected).
22. Shared test types live in `tests/support/types.py`, not `conftest.py`; tests should not import from conftest.
23. When a mutation tool fails to restore (`[` in a sed pattern), check that no mutant lines are left before trusting the next result.

### how to classify any new class

1. Two with the same data: are they the same thing? Yes → **value object** (frozen). No → **entity**.
2. Does it change over time and need tracking? Yes → **entity**.
3. Do rules need several objects at once? → put them in an **aggregate**, and let only the root change them.
4. Is it what you save and load? → that's your **aggregate** root, and it gets a repository.

## Day 8 (20-12-2026) — Repository (in-memory)

1. Carried over from review: holds ignored the sales window; BR-6 says "held **or** bought", so `_check_sales_open(now)` now guards `book_seat`, `hold_seat` and `hold_seats`.
2. One rule in one helper pays off: a single `>=` → `>` mutant broke a Day 2 booking test and the new hold tests together.
3. Mutation scripts should restore with `try/finally`, so a failed run can never leave a mutant behind.
4. Repository pattern: storage that looks like an in-memory collection of aggregates, with only `add`, `get`, `list`.
5. It is the same shape as `Clock`: a Protocol (port) plus implementations (adapters): in-memory today, Postgres on Day 9.
6. One repository per aggregate: `EventRepository` returns an `Event` with all its seats; never a `SeatRepository`, or the aggregate's rules can be skipped.
7. A repository stores and finds; it does not decide. No business rules, no commits (unit of work, Day 11), no `update()`.
8. The in-memory repository lives in `src/`, unlike `FakeClock`: it is a full adapter that must pass the same contract test as Postgres.
9. The test fixture is typed with the Protocol (`repo: EventRepository`), so tests only know the interface and Day 9 can swap the adapter.
10. Identity comes from the application, not the database: `Event(id: UUID, ...)` is required, never `None`, and the same in every adapter.
11. `uuid4` is a function, `UUID` is the type; mypy catches the difference.
12. Test ids are fixed literals (`UUID("84d0…")`), never `uuid4()` in test data, or failures can't be reproduced.
13. `EventNotFoundError` lives in `errors.py`: it is a business fact both adapters raise, and the API (Day 13) maps it to 404 without importing storage.
14. Error messages follow one style (`"event {id} not found"`, like `"seat {label} not found"`), and tests `match=` the id, not a general word.
15. `Event` has no `__eq__`, so `==` means "same object"; compare values (`id`, `name`, `snapshot_event`) so the test still holds when Postgres returns a new object.
16. A fixture function's parameters are other fixtures: adding `starts_at` to `make_event` broke 71 tests with `fixture 'starts_at' not found`. Options belong on the inner factory.
17. Iterating a dict gives its keys: `sorted(self._events, ...)` sorted UUIDs; use `.values()`.
18. Pick test data that can tell right from wrong: one event can't prove "find by id" (needs two); an empty repo can't prove "unknown id" (needs one stored); two events can't prove sorting (reversed passes), three in an awkward order can.
19. Assert whole lists against literals (`["Blues Night", "Rock Night", "Jazz Night"]`), not item by item, and never against `sorted(...)` computed in the test.
20. A dict stores references: in memory `get()` returns the same object, so T8.4 can't fail; it is a Postgres test written early, and its comment says so.
21. `snapshot_event` doesn't include `expires_at`; T8.4 asserts held, owner and expiry separately so Day 9 failures name the lost field.
22. Not every test gets a mutation check today: no realistic dict bug can lose a hold; T8.4's mutation check happens on Day 9.
23. Dependency direction (T8.5): `repository → event → money → errors`; nothing in the domain imports storage, database or web code.
24. A manual scan protects only today; an import test or `import-linter` would make T8.5 a rule CI enforces.
25. Value object vs entity vs aggregate, applied: `Money`, `Hold`, strategies are values; `Seat`, `Event` are entities; `Event` is the aggregate root because cross-seat rules (BR-3, BR-4) need all seats at once.
26. `Category` is a mutable dataclass with value equality, which is neither; as a price tier that changes over time it should be an entity changed only through `Event` (decision pending).
27. Writing answers precisely enough to test from: "date exceeded" or "some conditions" hide cases; the precise `SalesClosedError` answer revealed the BR-6 bug.

## Day 9 (20,24 -12-2026) — Postgres repository (Django)

1. Ports and adapters in practice: one `EventRepository` Protocol, two adapters (in-memory, Django/Postgres); the domain did not change to gain a database.
2. Pick the persistence stack before Day 9: Django ORM + migrations + DRF is one stack; mixing SQLAlchemy/Alembic with DRF would mean two ORMs and two migration systems.
3. Postgres runs in Docker with a named volume (data survives restarts), bound to `127.0.0.1`, `--restart unless-stopped`; `make db-up` / `make db-down`.
4. The official image trusts connections from inside the container; the real password check is a connection from the host (scram-sha-256), so test auth from outside.
5. Secrets live in `.env` (git-ignored) with a committed `.env.example`; settings read `DATABASE_URL` and fail loudly if it is missing.
6. Layers in folders: `domain/` (pure Python), `adapters/` (repository, Django app `orm`), `config/` (settings); T8.5 becomes "nothing in `domain/` imports `adapters/`".
7. Never name a project package `django`; the app is `adapters/orm` to avoid shadowing the real Django.
8. Django models are not domain objects: name them `EventModel`, `SeatModel`, `CategoryModel` so mapping code always shows which side it holds.
9. Django connects lazily from `DATABASES`; tests must request access (`request.getfixturevalue("db")`), and pytest-django uses a separate test database with per-test rollback.
10. Contract test (T9.1): one fixture parametrised over `[memory, postgres]` runs every Day 8 test on both adapters; test ids show `[memory]`/`[postgres]`.
11. Integration tests (T9.2, T9.3) only make sense against the real database: they live in `tests/integration/` with a `postgres_repo` fixture.
12. The nearest `conftest.py` wins: a same-named fixture in a subfolder overrides the parent one; `pytest --fixtures-per-test` shows which file each fixture came from. Prefer distinct names.
13. Foreign keys inside an aggregate: `CASCADE` and not null (seats and categories live and die with the event); seat → category `PROTECT`; the database should enforce the domain's rules too.
14. `update_or_create`: keyword lookups find the row, `defaults` are set on create and update, `create_defaults` only on create; wrong lookups make every category match one row.
15. Pass the model, not the domain object, to ORM lookups: `event=event` (domain) crashed with "is not a valid UUID"; `event=event_model` is right.
16. Read a traceback bottom-up and look for your own files; the `value = <Event object>` line was the clue.
17. `related_name="categories"` replaces Django's default `categorymodel_set`.
18. A reloaded aggregate must pass the same rules as a new one: missing `seat_labels` gave `UncategorisedSeatError`, which was the domain protecting itself.
19. Duck typing can hide bugs: passing `SeatModel` rows as seats "worked" because both have `.label`; build real domain `Seat`s.
20. Creating vs reconstituting: `hold()` is a business action (new expiry, rules); `Seat.restore(label, status, owner, expires_at)` rebuilds saved state and refuses impossible combinations.
21. T8.4 finally did its job on Postgres: it failed until the hold state was restored, then passed.
22. mypy `X | None`: first check whether the annotation lies (`.objects.get()` never returns `None`), then restructure so `None` can't appear, and only then narrow with `if ... is None: raise`; never `assert` or `type: ignore`.
23. Raising inside `except`: write `from err` (keep the cause) or `from None` (hide an internal detail); ruff B904.
24. `transaction.atomic()` around `add`: saving an aggregate is all-or-nothing at the database level too.
25. Same class, two names: importing via `src.event_booking...` loaded `Money` twice, so `isinstance` failed ("Money must be a Money"); ruff `TID` now bans `src` imports.
26. Decimal round trip (T9.2): `DecimalField(12, 2)` is Postgres `numeric`, so ₹1,234.56 comes back exactly as `Decimal("1234.56")`.
27. Datetime round trip (T9.3): `timestamptz` stores the instant in UTC; 10:00 IST comes back as 04:30 UTC, equal as an instant. Assert equality, awareness and `utcoffset() == timedelta(0)`, not the IST label.
28. Showing local time (`astimezone(IST)`) is the API's or UI's job, never the repository's.
29. pytest-randomly (T9.4) shuffles test order every run and prints the seed; rerun a failure with `--randomly-seed=<seed>`. Two runs, 136 passed both times.
30. `Category` became an entity (Version B): read-only `price`, changed only through `Event.set_category_price`; resolves the Day 8 pending decision.
31. Gaps carried forward: discount codes are not persisted yet (`discount_codes=[]`), no unique constraints until T10.3, three migrations for one evolving model.

## Day 10 (24-12-2026) — Migrations, constraints and indexes

1. Carried over: `Seat.restore` let a FREE seat with only an owner or only an expiry through (`and` instead of `or`); `restore` had no direct tests. Ten parametrised cases now cover every valid and impossible state.
2. The database is the last line of defence: the domain only protects writes that go through it; scripts, parallel requests (Day 14) and other services do not.
3. Prove a database rule with raw SQL: it bypasses the domain and the ORM, so only a constraint can stop the row (T10.3, T10.4).
4. `match=` on the constraint name (`unique_seat_label_per_event`) proves which rule fired, not just that something failed.
5. `UniqueConstraint(fields=["event", "label"])` enforces BR-1 per event; the same for category names.
6. `CheckConstraint(condition=Q(price_amount__gte=0))` enforces BR-13; a zero-price test guards against an over-strict `> 0`.
7. Django constraints in `Meta` as a tuple: immutable, so ruff RUF012 needs no `noqa`.
8. T10.2 `makemigrations --check --dry-run` exits with `SystemExit(1)` when a model change has no migration; proved by adding a field without one.
9. T10.1 up/down/up: read "latest" and "one step back" from `MigrationLoader(...).graph`, so the test survives new migrations.
10. Migration tests need `django_db(transaction=True)`: DDL must really commit; a `finally` migrates back to the latest so random test order still finds the tables.
11. Mutation for migrations: a `RunPython` with no reverse function raised `IrreversibleError`, so T10.1 really checks reversibility.
12. Postgres aborts the whole transaction after an error: keep the failing statement last, or wrap it in its own `transaction.atomic()` savepoint.
13. SQL has no row order without `ORDER BY`: the new unique index made Postgres return seats as A1, A10, A2…; fixed with `Prefetch("seats", queryset=SeatModel.objects.order_by("id"))`.
14. An index can change a query plan, and the plan decides row order unless you ask for one.
15. The test database is separate: the dev database only gets new constraints after `python manage.py migrate`; `showmigrations` and `sqlmigrate` show what will run.
16. Load performance data with SQL `generate_series` (100k rows in about a second), never with `repo.add()` per event.
17. `docker exec -i` for piping a file into a container; `-it` only when a person types (a TTY can't read from a file).
18. `ANALYZE` refreshes planner statistics and prints nothing; the answer comes from `EXPLAIN (ANALYZE, BUFFERS)` (options separated by commas).
19. psql `\gset` stores a query result in a variable (`:'eid'`), so no UUID copy-paste.
20. Read a plan bottom-up: Bitmap Index Scan on the `event_id` foreign key index (1,000 rows, 2 pages) → Bitmap Heap Scan + filter (800 rows, 200 removed).
21. Django indexes every `ForeignKey` automatically; the planner preferred that smaller index over the new `(event_id, label)` unique index.
22. Estimated vs actual rows (713 vs 800) shows how good the statistics are; good estimates make good plans.
23. Run `EXPLAIN ANALYZE` more than once: first run cold (4.3 ms), then warm (~2.3 ms); `shared hit` means pages came from memory.
24. Physical row order matters: the generated data scattered each event's seats, so 1,000 rows touched 968 heap pages; real `add()` keeps an event's seats together.
25. T10.5 result: index used, ~2.3 ms against a 5 ms target, so no extra index for now: every index slows every write, and Day 14 is write-heavy.
26. Computing hold expiry on read (Day 3 design) means "free" can't be a partial index: index predicates must be immutable and `now()` is not. A trade-off worth knowing.
27. Django's `on_delete=CASCADE` runs in Python; the real foreign key has no `ON DELETE CASCADE`, so raw SQL deletes must remove seats and categories first.
28. Possible experiments for later: `CLUSTER` on the `event_id` index (fewer heap pages) and a covering index with `INCLUDE` (Index Only Scan).

### Day 10 commands

**Start and check the database**

```bash
source .venv/bin/activate
make db-up                                          # docker start event-booking-db
```

**Migrations**

```bash
python manage.py makemigrations orm --name add_constraints   # create 0004 from the model changes
python manage.py makemigrations --check --dry-run            # T10.2 by hand: "No changes detected"
python manage.py showmigrations orm                          # [X] applied, [ ] not applied
python manage.py sqlmigrate orm 0004                         # the SQL a migration will run
python manage.py migrate                                     # apply to the dev database
python manage.py migrate orm 0003                            # down one step (what T10.1 automates)
python manage.py migrate orm                                 # up again
python manage.py check                                       # Django system check
```

**Inspect tables and constraints in Postgres**

```bash
docker exec -it event-booking-db psql -U postgres -d event_booking -c '\d orm_seatmodel'
docker exec -it event-booking-db psql -U postgres -d event_booking -c '\d orm_categorymodel'
```

**Run the Day 10 tests**

```bash
pytest tests/integration/test_migrations.py tests/integration/test_constraints.py -v
pytest                                              # whole suite, random order (seed printed)
pytest -p randomly --randomly-seed=<seed>           # repeat a failing order
make check                                          # pytest + ruff + format + mypy
```

**T10.5: load 100 events x 1,000 seats** (`-i`, not `-it`, when piping a file)

```bash
docker exec -i event-booking-db psql -U postgres -d event_booking < scripts/load_perf_data.sql

docker exec -it event-booking-db psql -U postgres -d event_booking -c \
  "SELECT count(*) FROM orm_eventmodel WHERE name LIKE 'Perf event %';"     # 100
docker exec -it event-booking-db psql -U postgres -d event_booking -c \
  "SELECT status, count(*) FROM orm_seatmodel GROUP BY status;"             # 70k free, 20k held, 10k booked
```

**T10.5: explain the "free seats for an event" query** (interactive psql)

```bash
docker exec -it event-booking-db psql -U postgres -d event_booking
```

```sql
SELECT id AS eid FROM orm_eventmodel WHERE name = 'Perf event 50' \gset

EXPLAIN (ANALYZE, BUFFERS)
SELECT label
FROM orm_seatmodel
WHERE event_id = :'eid'
  AND (status = 'free'
       OR (status = 'held' AND expires_at <= now()));
-- run it 2-3 times: first cold, then warm (~2.3 ms)
\q
```

**T10.5: clean up the performance data** (children first: CASCADE is Django-side only)

```sql
DELETE FROM orm_seatmodel     WHERE event_id IN (SELECT id FROM orm_eventmodel WHERE name LIKE 'Perf event %');
DELETE FROM orm_categorymodel WHERE event_id IN (SELECT id FROM orm_eventmodel WHERE name LIKE 'Perf event %');
DELETE FROM orm_eventmodel    WHERE name LIKE 'Perf event %';
```

**Optional experiments (dev database only)**

```sql
-- A. store each event's seats together, then re-explain (expect ~10 heap blocks)
CLUSTER orm_seatmodel USING orm_seatmodel_event_id_da0125b8;
ANALYZE orm_seatmodel;

-- B. covering index, then re-explain (expect Index Only Scan, Heap Fetches: 0)
CREATE INDEX seat_free_lookup ON orm_seatmodel (event_id) INCLUDE (label, status, expires_at);
VACUUM ANALYZE orm_seatmodel;
DROP INDEX seat_free_lookup;
```

## Day 11 (24-12-2026) — Service layer and unit of work

1. Three layers, three questions: the domain (`Event`, `Seat`, `Booking`) decides what is allowed; the service (`BookingService`) carries out one use case; the result (`HoldResult`) is what the outside world gets back.
2. A service is a coordinator with no rules: load → ask the domain → save → commit. An `if seat.status == ...` in the service means a rule has leaked out of the domain.
3. Without a service, every entry point (DRF view, CLI, job) repeats load/save/transaction and one of them forgets a step; the Day 13 view becomes about 5 lines.
4. `HoldResult` is a frozen dataclass of plain values (`tuple[str, ...]`, `Decimal`, `str`, `datetime`): callers can't change the aggregate, DRF can serialise it directly, and domain renames don't break the API.
5. The repository keeps the database out of the domain; `HoldResult` keeps the domain out of the callers. Same idea, opposite direction.
6. A frozen dataclass holding a `list` can still be changed from outside; use a `tuple`. A list never equals a tuple, so `== ("A3", "A4", "A5")` caught it.
7. Build the result after the `with` block: it should only exist once commit succeeded; on failure the caller gets an exception.
8. Unit of work = one transaction around one use case: everything is saved together or nothing is (BR-3).
9. Two `unit_of_work.py` files on purpose: the port (`UnitOfWork` Protocol) lives in `service_layer/` because the service needs it; the adapter (`DjangoUnitOfWork`) lives in `adapters/` because it imports Django. The service never imports Django.
10. Three implementations of one port: `UnitOfWork` → `DjangoUnitOfWork` (real) and `FakeUnitOfWork` (tests), matching `EventRepository` → `DjangoEventRepository` and `InMemoryEventRepository`.
11. Protocol attributes are writable, so mypy requires the exact type (invariant): `events: EventRepository` rejected the fake's `InMemoryEventRepository`. A read-only `@property` is covariant and accepts subtypes.
12. Type `__enter__` as `-> Self`: `with FakeUnitOfWork() as uow` then gives the fake's own type, not the Protocol.
13. One mypy failure can show up as several conflicts: the `__enter__` conflict disappeared once `events` matched.
14. Fake rules: `__enter__` must not commit (only the service may), `__exit__` rolls back only if not committed, and a rollback must not erase that a commit happened. `committed` and `rolled_back` are public so tests can read them.
15. Django's `atomic` block does the real commit or rollback when it closes. Inside it, `transaction.commit()` and `transaction.rollback()` are forbidden; use `transaction.set_rollback(True)` to choose rollback.
16. `DjangoUnitOfWork` keeps the `Atomic` object: enter it in `__enter__`, return `self` (not the atomic), and pass `exc_type, exc, tb` on in `__exit__` so an exception rolls back by itself.
17. `commit()` in the Django adapter only sets a flag; the data is written when the atomic block closes.
18. Three ways to end without saving: an exception (atomic rolls back by itself), leaving without `commit()` (our `set_rollback`, T11.3), and a failure halfway through saving (atomic undoes the earlier rows, T11.2).
19. Mutation proof: deleting `set_rollback(True)` broke only T11.3; with an exception, atomic already rolls back. That's why T11.3 is its own test.
20. T11.1 reads with a new unit of work and checks the reloaded event, never the local `event` object, which was never held.
21. T11.2 fakes a database failure with `monkeypatch`: wrap `SeatModel.objects.update_or_create`, pass A3 and A4 to the real method, raise on A5. Seed before patching; `monkeypatch.undo()` before reading back.
22. Under pytest-django's `db` fixture, our `atomic` is a savepoint inside the test transaction; the tests prove the savepoint is undone, not that a real `COMMIT` reached disk (that needs `django_db(transaction=True)`).
23. A test with no assert always passes: the first T11.4 only looked up a seat and threw it away.
24. T11.4 failure path: set up BOB's hold directly in the fake's repository, not through the service, or `committed` is already `True` for the wrong reason.
25. Mutation results: deleting `commit()` failed only the T11.4 happy path (T11.5 still passed, it checks shape only); committing before `hold_seats` failed only the T11.4 failure path.
26. A test written after the code may pass at once; then the mutation check is the proof it can fail.
27. Ports belong with the code that needs them: the `EventRepository` Protocol lived in `adapters/repository.py` next to Django, so importing `BookingService` without Django settings crashed (`ImproperlyConfigured`). Moved to `domain/repository.py`; the service layer now loads with no Django at all.
28. `domain/event.py` (426 lines, 9 things) split by responsibility: `category.py`, `seat.py` (`Seat`, `SeatStatus`, `Hold`, `HOLD_DURATION`), `pricing.py` (`DiscountCode`, `PriceBreakdown`, `price_order`, `BOOKING_FEE`), `booking.py`, and `event.py` (`Event`, `MAX_TICKET_LIMIT`, 233 lines). Imports point one way: category → seat → booking → event, so no cycles.
29. A pure move refactor is safe when the tests stay green with no test changed except imports: 158 passed before and after, plus `makemigrations --check` showed no model drift.

