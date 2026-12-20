check:
	pytest
	ruff check .
	ruff format --check .
	mypy

fix:
	ruff check --fix .
	ruff format .

no-real-time:
	@! grep -rn "sleep(\|datetime.now(" src tests | grep -v "src/event_booking/clock.py"

db-up:
	docker start event-booking-db

db-down:
	docker stop event-booking-db
