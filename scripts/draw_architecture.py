"""Generate docs/architecture.svg (onion / ports-and-adapters view of event-booking)."""

import sys
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1])
W, H = 1600, 1025

LAYER = {
    "outer": ("#F3F4F6", "#6B7280", "#374151"),
    "adapters": ("#E6EFFB", "#2F6DB5", "#1E4E8C"),
    "service": ("#E4F4EA", "#2E8B57", "#1F6B42"),
    "domain": ("#FFF4D9", "#C98A00", "#8A5D00"),
}

parts: list[str] = []


def add(s: str) -> None:
    parts.append(s)


def text(
    x,
    y,
    s,
    size=12,
    weight="normal",
    fill="#111827",
    anchor="start",
    family="DejaVu Sans, Arial, sans-serif",
    style="normal",
):
    add(
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}" font-family="{family}" '
        f'font-style="{style}">{escape(s)}</text>'
    )


MONO = "DejaVu Sans Mono, Consolas, monospace"


def ring(x1, y1, x2, y2, layer, label, sub, sub_x=None):
    fill, stroke, ink = LAYER[layer]
    add(
        f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="22" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
    )
    text(x1 + 18, y1 + 25, label, 14, "bold", ink)
    sx = sub_x if sub_x is not None else x1 + 18 + len(label) * 9.6 + 10
    text(sx, y1 + 25, sub, 12, "normal", ink, style="italic")


def box(x1, y1, x2, y2, layer, title, lines, dashed=False, star=False):
    _, stroke, ink = LAYER[layer]
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    width = 3 if star else 1.5
    add(
        f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" rx="9" '
        f'fill="#FFFFFF" stroke="{stroke}" stroke-width="{width}"{dash}/>'
    )
    text(x1 + 10, y1 + 20, title, 13, "bold", ink, family=MONO)
    for i, line in enumerate(lines):
        text(x1 + 10, y1 + 38 + i * 16, line, 11.5, "normal", "#1F2937")


def arrow(x1, y1, x2, y2, color, dashed=False, label=None, lx=0, ly=0):
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    marker = "dash" if dashed else "solid"
    add(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="2.2"{dash} marker-end="url(#{marker}-{color[1:]})"/>'
    )
    if label:
        add(
            f'<rect x="{lx - 3}" y="{ly - 12}" width="{len(label) * 6.6 + 6}" height="16" '
            f'rx="3" fill="#FFFFFF" opacity="0.92"/>'
        )
        text(lx, ly, label, 11, "bold", color, style="italic")


COLORS = ["#2F6DB5", "#2E8B57", "#6B7280", "#C98A00", "#B91C1C"]

add(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
)
add("<defs>")
for c in COLORS:
    for kind in ("solid", "dash"):
        add(
            f'<marker id="{kind}-{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
        )
add("</defs>")
add(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')

# Header
text(30, 45, "event-booking — architecture after Day 11", 26, "bold")
text(
    30,
    72,
    "Onion / ports & adapters: every import points inward. "
    "The domain knows nothing about Django, Postgres or HTTP.",
    14,
    fill="#4B5563",
)

# ---------------- Left: the onion as nested rings ----------------
ring(
    30, 92, 930, 965, "outer", "FRAMEWORKS, DRIVERS & ENTRY POINTS", "the outside world"
)
box(
    50, 128, 235, 192, "outer", "Django 6.1", ["ORM · migrations", "config/settings.py"]
)
box(
    250,
    128,
    460,
    192,
    "outer",
    "DRF API",
    ["views · serializers · urls", "Day 12: not built yet"],
    dashed=True,
)
box(
    475,
    128,
    690,
    192,
    "outer",
    "PostgreSQL 17",
    ["Docker: event-booking-db", "constraints · indexes"],
)
box(
    705,
    128,
    910,
    192,
    "outer",
    "pytest",
    ["FakeUnitOfWork · FakeClock", "tests/support/"],
)

ring(
    70,
    222,
    890,
    930,
    "adapters",
    "ADAPTERS",
    "src/event_booking/adapters/  ·  imports Django",
    sub_x=372,
)
box(
    95,
    258,
    345,
    330,
    "adapters",
    "orm/models.py",
    ["EventModel · CategoryModel", "SeatModel · migrations 0001–0004"],
)
box(
    365,
    258,
    615,
    330,
    "adapters",
    "repository.py",
    ["DjangoEventRepository", "InMemoryEventRepository"],
)
box(
    635,
    258,
    865,
    330,
    "adapters",
    "unit_of_work.py",
    ["DjangoUnitOfWork", "atomic() + set_rollback"],
)

ring(
    110,
    362,
    850,
    895,
    "service",
    "SERVICE LAYER",
    "service_layer/  ·  no Django",
    sub_x=508,
)
box(
    130,
    398,
    470,
    462,
    "service",
    "services.py",
    [
        "BookingService.hold(event_id, labels, customer)",
        "→ HoldResult (frozen, plain data out)",
    ],
)
box(
    520,
    398,
    830,
    462,
    "service",
    "unit_of_work.py",
    ["UnitOfWork «port» (Protocol)", "events · commit() · rollback()"],
)

ring(150, 492, 810, 860, "domain", "DOMAIN", "domain/  ·  rules, no I/O", sub_x=508)
cols = [(170, 365), (383, 578), (595, 790)]
rows = [(530, 595), (610, 675), (690, 755), (770, 835)]
domain_boxes = [
    ("event.py", ["Event ★ aggregate root", "MAX_TICKET_LIMIT (BR-4)"], True),
    ("repository.py", ["EventRepository «port»", "add · get · list"], False),
    ("seat.py", ["Seat · SeatStatus · Hold", "HOLD_DURATION (BR-2)"], False),
    ("booking.py", ["Booking", "all-or-nothing (BR-3, BR-5)"], False),
    ("category.py", ["Category", "price per seat group"], False),
    ("pricing.py", ["DiscountCode · price_order", "PriceBreakdown · fee"], False),
    (
        "pricing_strategy.py",
        ["PricingStrategy «port»", "Percent · Flat · EarlyBird …"],
        False,
    ),
    ("money.py", ["Money (Decimal + currency)", "value object"], False),
    ("clock.py", ["Clock «port»", "SystemClock"], False),
    ("errors.py", ["domain exceptions", "RejectionReason"], False),
]
for i, (title, lines, star) in enumerate(domain_boxes):
    (x1, x2), (y1, y2) = cols[i % 3], rows[i // 3]
    box(x1, y1, x2, y2, "domain", title, lines, star=star)
text(395, 795, "Rules live here: BR-1 … BR-7", 12.5, "bold", LAYER["domain"][2])
text(
    395,
    815,
    "0 Django imports · unit-tested in milliseconds",
    12,
    fill=LAYER["domain"][2],
    style="italic",
)

# Arrows (drawn last so they sit on top)
BLUE, GREEN, GRAY = "#2F6DB5", "#2E8B57", "#6B7280"
arrow(355, 192, 355, 396, GRAY, dashed=True, label="calls (Day 12)", lx=362, ly=215)
arrow(490, 330, 490, 528, BLUE, dashed=True, label="implements", lx=497, ly=352)
arrow(750, 330, 750, 396, BLUE, dashed=True, label="implements", lx=757, ly=352)
arrow(270, 462, 270, 528, GREEN, label="calls", lx=277, ly=484)
arrow(345, 294, 363, 294, BLUE)

# ---------------- Right: one request end to end ----------------
X = 965
text(X, 112, "Holding seats: one request, end to end", 17, "bold")
steps = [
    ("outer", "HTTP POST /events/{id}/holds", "DRF view parses JSON (Day 12)"),
    (
        "service",
        "BookingService.hold(event_id, labels, customer)",
        "the use case: no rules, only steps",
    ),
    ("adapters", "with uow:  (DjangoUnitOfWork)", "opens transaction.atomic()"),
    (
        "adapters",
        "uow.events.get(event_id)",
        "DjangoEventRepository: rows → Seat.restore → Event",
    ),
    (
        "domain",
        "event.hold_seats(labels, customer)",
        "sales window · limit · availability → Booking",
    ),
    (
        "adapters",
        "uow.events.add(event)",
        "update_or_create for event, categories, seats",
    ),
    ("service", "uow.commit()", "atomic block closes → COMMIT (else set_rollback)"),
    ("service", "return HoldResult", "seat_labels · total · currency · expires_at"),
]
y = 140
for n, (layer, head, sub) in enumerate(steps, 1):
    fill, stroke, ink = LAYER[layer]
    add(
        f'<rect x="{X}" y="{y}" width="605" height="54" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
    )
    add(f'<circle cx="{X + 24}" cy="{y + 27}" r="14" fill="{stroke}"/>')
    text(X + 24, y + 32, str(n), 13, "bold", "#FFFFFF", anchor="middle")
    text(X + 48, y + 22, head, 13, "bold", ink, family=MONO)
    text(X + 48, y + 41, sub, 12, fill="#374151")
    if n < len(steps):
        add(
            f'<line x1="{X + 24}" y1="{y + 41}" x2="{X + 24}" y2="{y + 64}" stroke="#9CA3AF" stroke-width="2"/>'
        )
    y += 62

# Dependency rule
y += 12
add(
    f'<rect x="{X}" y="{y}" width="605" height="150" rx="10" fill="#FEF2F2" stroke="#B91C1C" stroke-width="1.5"/>'
)
text(X + 16, y + 26, "The dependency rule", 15, "bold", "#991B1B")
rule_lines = [
    "domain/          imports only domain/ (and the standard library)",
    "service_layer/   imports domain/ only",
    "adapters/        imports domain/ + Django",
    "entrypoints/     imports service_layer/ (Day 12)",
]
for i, line in enumerate(rule_lines):
    text(X + 16, y + 52 + i * 19, line, 12, family=MONO, fill="#1F2937")
text(
    X + 16,
    y + 137,
    "Checked: domain and service_layer import with no Django settings.",
    12,
    "bold",
    "#166534",
    style="italic",
)

# Legend
y += 168
text(X, y + 4, "Legend", 15, "bold")
items = [
    ("outer", "frameworks / entry points"),
    ("adapters", "adapters"),
    ("service", "service layer"),
    ("domain", "domain"),
]
for i, (layer, label) in enumerate(items):
    fill, stroke, _ = LAYER[layer]
    lx = X + (i % 2) * 300
    ly = y + 20 + (i // 2) * 26
    add(
        f'<rect x="{lx}" y="{ly}" width="22" height="16" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    )
    text(lx + 32, ly + 13, label, 12.5)
ly = y + 86
add(
    f'<line x1="{X}" y1="{ly}" x2="{X + 40}" y2="{ly}" stroke="{GREEN}" stroke-width="2.2" marker-end="url(#solid-{GREEN[1:]})"/>'
)
text(X + 50, ly + 4, "calls / imports", 12.5)
add(
    f'<line x1="{X + 300}" y1="{ly}" x2="{X + 340}" y2="{ly}" stroke="{BLUE}" stroke-width="2.2" stroke-dasharray="7 5" marker-end="url(#dash-{BLUE[1:]})"/>'
)
text(X + 350, ly + 4, "implements a port (Protocol)", 12.5)
text(
    X,
    ly + 30,
    "«port» = a Protocol the inner layer owns; outer layers plug into it.",
    12,
    fill="#4B5563",
    style="italic",
)
text(
    X,
    ly + 48,
    "★ = aggregate root: all changes to seats go through Event.",
    12,
    fill="#4B5563",
    style="italic",
)

text(
    30,
    H - 25,
    "Arrows into a ring always point inward: nothing in an inner ring "
    "imports anything from an outer ring.",
    12.5,
    fill="#4B5563",
    style="italic",
)

add("</svg>")
OUT.write_text("\n".join(parts), encoding="utf-8")
print("wrote", OUT)
