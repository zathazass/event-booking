from typing import Any

import pytest

from tests.support.clock import FakeClock
from tests.support.data import (
    EVENT_NAME,
    EVENT_SALES_OPEN,
    EVENT_STARTS_AT,
    EVENT_VENUE,
)


@pytest.fixture
def event() -> dict[str, Any]:
    return {
        "name": EVENT_NAME,
        "place": EVENT_VENUE,
        "date": EVENT_STARTS_AT,
    }


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(EVENT_SALES_OPEN)
