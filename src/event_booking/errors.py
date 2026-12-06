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


class UncategorisedSeatError(Exception):
    pass


class DuplicateSeatCategoryError(Exception):
    pass
