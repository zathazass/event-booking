from datetime import datetime, timedelta


class FakeClock:
    def _check_start_has_tzinfo(self, start: datetime) -> None:
        if start.tzinfo is None:
            raise ValueError("start must contain tzinfo")

    def __init__(self, start: datetime) -> None:
        self._check_start_has_tzinfo(start)
        self._now = start

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs: float) -> None:
        delta = timedelta(**kwargs)
        if delta < timedelta(0):
            raise ValueError("value must not be negative")
        self._now += delta

    def set(self, start: datetime) -> None:
        self._check_start_has_tzinfo(start)
        self._now = start
