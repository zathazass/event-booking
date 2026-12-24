from decimal import Decimal

import pytest

from event_booking.domain.errors import (
    DiscountRejectedError,
    RejectionReason,
)
from event_booking.domain.event import Event
from event_booking.domain.pricing import DiscountCode
from event_booking.domain.pricing_strategy import (
    PercentStrategy,
)
from tests.support.data import (
    ALICE,
    BOB,
)


def test_t4_9_redeem_unknown_code_is_rejected(event: Event) -> None:
    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("NOPE", ALICE)
    assert exc_info.value.reason == RejectionReason.NOT_FOUND


def test_t4_9_redeem_expired_code_is_rejected(event: Event) -> None:
    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("EXPIRED5", ALICE)
    assert exc_info.value.reason == RejectionReason.EXPIRED


def test_t4_9_redeem_already_used_code_is_rejected(event: Event) -> None:
    event.redeem_code("ONEUSE", ALICE)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("ONEUSE", ALICE)
    assert exc_info.value.reason == RejectionReason.ALREADY_USED


def test_t4_9_redeem_used_up_code_is_rejected(event: Event) -> None:
    event.redeem_code("ONEUSE", ALICE)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("ONEUSE", BOB)
    assert exc_info.value.reason == RejectionReason.USED_UP


def test_t4_10_code_once_per_customer(event: Event) -> None:
    event.redeem_code("SAVE10", ALICE)
    event.redeem_code("SAVE10", BOB)

    with pytest.raises(DiscountRejectedError) as exc_info:
        event.redeem_code("SAVE10", ALICE)
    assert exc_info.value.reason == RejectionReason.ALREADY_USED


def test_code_with_max_uses_zero_is_unlimited(event: Event) -> None:
    for customer in ["c1@example.com", "c2@example.com", "c3@example.com"]:
        assert event.redeem_code("SAVE10", customer).label == "SAVE10"


@pytest.mark.parametrize(
    ("max_uses", "used", "expected"),
    [
        (None, 100, False),
        (0, 100, False),
        (1, 0, False),
        (1, 1, True),
        (3, 2, False),
        (3, 3, True),
    ],
)
def test_code_is_exhausted_only_when_uses_reach_max(
    max_uses: int | None, used: int, expected: bool
) -> None:
    code = DiscountCode("X", PercentStrategy(Decimal("10")), max_uses=max_uses)

    assert code.is_exhausted(used) is expected
