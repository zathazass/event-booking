from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from event_booking.event import DiscountCode, DiscountKind

IST = ZoneInfo("Asia/Kolkata")

EVENT_NAME = "Jazz Night"
EVENT_VENUE = "Riverside Hall, Chennai"
EVENT_STARTS_AT = datetime(2026, 12, 31, 20, 0, tzinfo=IST)
EVENT_SALES_OPEN = datetime(2026, 12, 1, 10, 0, tzinfo=IST)
EVENT_SALES_CLOSE = datetime(2026, 12, 31, 20, 0, tzinfo=IST)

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

BOOKING_TIME = EVENT_SALES_OPEN + timedelta(hours=2)
HOLD_DURATION = timedelta(minutes=10)

# Discount Codes
SAVE10 = DiscountCode("SAVE10", Decimal("10.00"), DiscountKind.PERCENT)
FREE = DiscountCode("SAVE10", Decimal("100.00"), DiscountKind.PERCENT)
BIG5000 = DiscountCode("BIG5000", Decimal("5000.00"), DiscountKind.FLAT)
EXPIRED5 = DiscountCode(
    "EXPIRED5",
    Decimal("5"),
    DiscountKind.PERCENT,
    datetime(2026, 12, 1, 10, 0, tzinfo=IST),
)
ONEUSE = DiscountCode("ONEUSE", Decimal("25"), DiscountKind.PERCENT, max_uses=1)
