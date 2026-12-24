from decimal import Decimal

import pytest

from event_booking.domain.category import Category
from event_booking.domain.errors import (
    CategoryNotFoundError,
    DuplicateCategoryError,
    DuplicateSeatCategoryError,
    SeatNotFoundError,
    UncategorisedSeatError,
)
from event_booking.domain.event import Event
from event_booking.domain.money import Money
from event_booking.domain.seat import Seat
from tests.support.data import (
    REGULAR_CATEGORY_NAME,
    VIP_CATEGORY_NAME,
)
from tests.support.types import EventFactory


def test_category_accepts_name_and_price() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))

    assert vip.name == VIP_CATEGORY_NAME
    assert vip.price == Money(Decimal("2000.00"), "INR")


def test_seat_accepts_category() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))
    vip_seat = Seat("A1", vip)

    assert vip_seat.category.name == VIP_CATEGORY_NAME  # type: ignore


def test_seat_price_returns_category_price() -> None:
    vip = Category(VIP_CATEGORY_NAME, Money(Decimal("2000.00"), "INR"))
    vip_seat = Seat("A1", vip)

    assert vip_seat.price == Money(Decimal("2000.00"), "INR")


def test_seat_without_category_has_no_price() -> None:
    with pytest.raises(ValueError, match="price is not available"):
        _ = Seat("A1").price


def test_get_price_of_unknown_category_raises(event: Event) -> None:
    with pytest.raises(CategoryNotFoundError, match="GOLD"):
        event.get_category_price("GOLD")


def test_set_price_of_unknown_category_raises_and_changes_nothing(
    event: Event,
) -> None:
    with pytest.raises(CategoryNotFoundError, match="GOLD"):
        event.set_category_price("GOLD", Money(Decimal("5000.00"), "INR"))

    assert event.get_category_price(VIP_CATEGORY_NAME) == Money(
        Decimal("2000.00"), "INR"
    )
    assert event.get_category_price(REGULAR_CATEGORY_NAME) == Money(
        Decimal("1000.00"), "INR"
    )


def test_duplicate_category_name_rejected(
    make_event: EventFactory, vip_category: Category
) -> None:
    categories = [vip_category, vip_category]

    with pytest.raises(DuplicateCategoryError, match=VIP_CATEGORY_NAME):
        _ = make_event(categories=categories)


def test_category_naming_unknown_seat_rejected(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [
        vip_category,
        regular_category,
        Category("Gold", Money(Decimal("1500.00"), "INR"), frozenset(["B1", "B2"])),
    ]
    with pytest.raises(SeatNotFoundError, match="unknown seat"):
        _ = make_event(categories=categories)


def test_seat_in_two_categories_rejected(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [
        vip_category,
        regular_category,
        Category("Gold", Money(Decimal("1500.00"), "INR"), frozenset(["A10"])),
    ]
    with pytest.raises(DuplicateSeatCategoryError, match="more than one"):
        _ = make_event(categories=categories)


def test_event_assigns_categories_to_seats(
    make_event: EventFactory, vip_category: Category, regular_category: Category
) -> None:
    categories = [vip_category, regular_category]

    event = make_event(categories=categories)

    seat_category = event.find_seat("A1").category
    assert seat_category is not None
    assert seat_category.name == VIP_CATEGORY_NAME


def test_seat_without_category_rejected(
    make_event: EventFactory, regular_category: Category
) -> None:
    categories = [regular_category]

    with pytest.raises(UncategorisedSeatError, match="without"):
        _ = make_event(categories=categories)


@pytest.mark.parametrize(
    ("label", "expected"), [("A1", Decimal("2000.00")), ("A3", Decimal("1000.00"))]
)
def test_t4_1_price_comes_from_category(
    event: Event, label: str, expected: Decimal
) -> None:
    assert event.price_for(label) == Money(expected, "INR")


def test_set_price_for_category_changes_its_price(event: Event) -> None:
    old_price = event.get_category_price(REGULAR_CATEGORY_NAME)
    event.set_category_price(REGULAR_CATEGORY_NAME, Money(Decimal("1200.00"), "INR"))

    assert old_price != event.get_category_price(REGULAR_CATEGORY_NAME)
