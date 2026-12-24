from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from event_booking.domain.pricing import DiscountCode
from event_booking.domain.pricing_strategy import (
    EarlyBirdStrategy,
    FirstFreeStrategy,
    FlatStrategy,
    PercentStrategy,
)

IST = ZoneInfo("Asia/Kolkata")

EVENT_ID = UUID("84d07f59-543e-46a6-98ec-ac68a69cb7d2")
EVENT_NAME = "Jazz Night"
EVENT_VENUE = "Riverside Hall, Chennai"
EVENT_STARTS_AT = datetime(2026, 12, 31, 20, 0, tzinfo=IST)
EVENT_SALES_START = datetime(2026, 12, 1, 10, 0, tzinfo=IST)
EVENT_SALES_END = datetime(2026, 12, 31, 20, 0, tzinfo=IST)
EARLY_BIRD_CUTOFF = datetime(2026, 12, 10, 0, 0, tzinfo=IST)

SEAT_LABELS: list[str] = [f"A{n}" for n in range(1, 11)]
VIP_SEAT_LABELS = SEAT_LABELS[:2]
REGULAR_SEAT_LABELS = SEAT_LABELS[2:]

VIP_CATEGORY_NAME = "VIP"
REGULAR_CATEGORY_NAME = "REGULAR"
VIP_PRICE = Decimal("2000.00")
REGULAR_PRICE = Decimal("1000.00")
BOOKING_FEE = Decimal("50.00")

ALICE = "alice@example.com"
BOB = "bob@example.com"

BOOKING_TIME = EVENT_SALES_START + timedelta(hours=2)
HOLD_DURATION = timedelta(minutes=10)

# Discount Codes
SAVE10 = DiscountCode("SAVE10", PercentStrategy(Decimal("10.00")), max_uses=0)
FREE = DiscountCode("FREE", PercentStrategy(Decimal("100.00")), max_uses=0)
BIG5000 = DiscountCode("BIG5000", FlatStrategy(Decimal("5000.00")))
EXPIRED5 = DiscountCode(
    "EXPIRED5",
    PercentStrategy(Decimal("5")),
    datetime(2026, 11, 30, 23, 59, tzinfo=IST),
)
ONEUSE = DiscountCode("ONEUSE", PercentStrategy(Decimal("25")), max_uses=1)
EARLY_BIRD = DiscountCode(
    "EARLY_BIRD", EarlyBirdStrategy(Decimal("20"), EARLY_BIRD_CUTOFF), max_uses=0
)
FIRST_FREE = DiscountCode("FIRST_FREE", FirstFreeStrategy(), max_uses=1)
