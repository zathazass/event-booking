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
