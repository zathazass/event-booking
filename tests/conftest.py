from typing import Any

import pytest

from tests.support.clock import FakeClock
from tests.support.data import (
    EVENT_NAME,
    EVENT_SALES_OPEN,
    EVENT_STARTS_AT,
    EVENT_VENUE,
    SEAT_LABELS,
)


@pytest.fixture
def event() -> dict[str, Any]:
    return {
        "name": EVENT_NAME,
        "venue": EVENT_VENUE,
        "starts_at": EVENT_STARTS_AT,
        "seats": SEAT_LABELS,
    }


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(EVENT_SALES_OPEN)
