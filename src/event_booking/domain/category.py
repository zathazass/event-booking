from event_booking.domain.money import Money


class Category:
    def __init__(
        self, name: str, price: Money, seat_labels: frozenset[str] = frozenset()
    ) -> None:
        self.name = name
        self._price = price
        self.seat_labels = seat_labels

    @property
    def price(self) -> Money:
        return self._price

    def _change_price(self, price: Money) -> None:
        # Called only by Event.set_category_price
        self._price = price
