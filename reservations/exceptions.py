class BookingError(Exception):
    """Base exception for booking operations."""


class BusNotFoundError(BookingError):
    pass


class SeatUnavailableError(BookingError):
    pass


class RateLimitExceededError(BookingError):
    pass


class BookingNotFoundError(BookingError):
    pass


class ValidationError(BookingError):
    pass

