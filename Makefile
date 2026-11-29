check:
	ruff check .
	ruff format --check .
	mypy

fix:
	ruff check --fix .
	ruff format .