from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, Sequence

from django.db import transaction
from django.utils import timezone

from .exceptions import (
    BookingError,
    BookingNotFoundError,
    BusNotFoundError,
    RateLimitExceededError,
    SeatUnavailableError,
    ValidationError,
)
from .models import Booking, Bus, User
from .repositories import BookingRepository


@dataclass(frozen=True)
class BookingResult:
    booking: Booking
    start_point: str
    end_point: str


class SeatAllocator:
    def __init__(self, bus: Bus, occupied_seats: Iterable[int]):
        self.bus = bus
        self.occupied = set(occupied_seats)

    def allocate(self, category: str, seat_count: int) -> list[int]:
        if seat_count < 1:
            raise ValidationError("Seat count must be at least 1.")
        priorities = self._priority_order(category)
        allocated: list[int] = []
        for seat_range in priorities:
            for seat in seat_range:
                if seat in self.occupied:
                    continue
                allocated.append(seat)
                self.occupied.add(seat)
                if len(allocated) == seat_count:
                    return sorted(allocated)
        raise SeatUnavailableError("Insufficient seats available for the requested category.")

    def _priority_order(self, category: str) -> Sequence[range]:
        ladies = self.bus.ladies_seat_range()
        govt = self.bus.govt_seat_range()
        general = self.bus.general_seat_range()
        match category:
            case Booking.Category.LADIES:
                return (ladies, general, govt)
            case Booking.Category.GOVT:
                return (govt, general, ladies)
            case Booking.Category.GENERAL:
                return (general, ladies, govt)
            case _:
                raise ValidationError("Invalid booking category.")


class BookingService:
    def __init__(self, repository: BookingRepository | None = None):
        self.repository = repository or BookingRepository()

    def book_ticket(
        self,
        *,
        bus_no: str,
        travel_date: date,
        requested_start: str,
        requested_end: str,
        seat_count: int,
        category: str,
        user_name: str,
        user_email: str,
    ) -> BookingResult:
        if seat_count > 5:
            raise ValidationError("Cannot book more than 5 seats in a single booking.")

        category_value = self._normalize_category(category)

        bus = self.repository.get_bus_by_number(bus_no)
        if not bus:
            raise BusNotFoundError(f"Bus with number {bus_no} was not found.")

        direction, start_point, end_point = self._determine_direction(bus, travel_date)
        if requested_start != start_point or requested_end != end_point:
            raise ValidationError(
                f"Bus {bus.bus_no} travels from {start_point} to {end_point} on {travel_date}. "
                "Please update the requested route."
            )

        with transaction.atomic():
            locked_bus = self.repository.lock_bus(bus)
            # Ensure reserved seats do not exceed total seats
            if locked_bus.reserved_ladies + locked_bus.reserved_govt > locked_bus.total_seats:
                raise ValidationError("Reserved seats exceed total seat capacity.")

            user = self.repository.get_or_create_user(user_name, user_email)

            self._enforce_rate_limit(user)

            active_bookings = self.repository.get_active_bookings(
                bus=locked_bus, travel_date=travel_date, direction=direction
            )
            occupied = self._collect_occupied_seats(active_bookings)
            allocator = SeatAllocator(locked_bus, occupied)
            seat_numbers = allocator.allocate(category_value, seat_count)

            booking = self.repository.create_booking(
                user=user,
                bus=locked_bus,
                travel_date=travel_date,
                direction=direction,
                category=category_value,
                seat_numbers=seat_numbers,
            )

        return BookingResult(booking=booking, start_point=start_point, end_point=end_point)

    def cancel_booking(self, booking_reference: str) -> Booking:
        with transaction.atomic():
            booking = self.repository.get_booking_by_reference(
                booking_reference, for_update=True
            )
            if not booking:
                raise BookingNotFoundError("Booking not found.")
            if booking.status == Booking.Status.CANCELLED:
                return booking
            booking.cancel()
            booking.save(update_fields=["status", "cancelled_at", "updated_at"])
        return booking

    def _normalize_category(self, category: str) -> str:
        try:
            return Booking.Category(category).value
        except ValueError as exc:
            raise ValidationError("Invalid booking category.") from exc

    def _collect_occupied_seats(self, bookings: Iterable[Booking]) -> set[int]:
        occupied: set[int] = set()
        for booking in bookings:
            occupied.update(booking.seat_numbers or [])
        return occupied

    def _determine_direction(self, bus: Bus, travel_date: date) -> tuple[str, str, str]:
        # Odd days: start -> end, Even days: end -> start
        if travel_date.toordinal() % 2 == 1:
            return ("forward", bus.start_point, bus.end_point)
        return ("reverse", bus.end_point, bus.start_point)

    def _enforce_rate_limit(self, user: User):
        window_start = timezone.now() - timedelta(hours=1)
        recent_count = self.repository.count_recent_active_bookings(user, window_start)
        if recent_count >= 3:
            raise RateLimitExceededError("Rate limit exceeded: max 3 bookings per hour per user.")

