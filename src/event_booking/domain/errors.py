from enum import Enum


class DuplicateSeatError(Exception):
    pass


class SeatNotFoundError(Exception):
    pass


class SeatUnavailableError(Exception):
    pass


class SalesClosedError(Exception):
    pass


class AlreadyHeldError(SeatUnavailableError):
    pass


class CurrencyMismatchError(Exception):
    pass


class DuplicateCategoryError(Exception):
    pass


class CategoryNotFoundError(Exception):
    pass


class UncategorisedSeatError(Exception):
    pass


class DuplicateSeatCategoryError(Exception):
    pass


class RejectionReason(Enum):
    EXPIRED = "expired"
    USED_UP = "used_up"
    NOT_FOUND = "not_found"
    ALREADY_USED = "already_used"


class DiscountRejectedError(Exception):
    def __init__(self, reason: RejectionReason) -> None:
        super().__init__(f"discount code rejected: {reason.value}")
        self.reason = reason


class TicketLimitExceededError(Exception):
    pass


class EventNotFoundError(Exception):
    pass
