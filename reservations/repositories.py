from datetime import datetime, date
from typing import Iterable, Sequence

from django.db import DatabaseError, transaction

from .models import Booking, Bus, User


class BookingRepository:
    def get_bus_by_number(self, bus_no: str) -> Bus | None:
        return Bus.objects.filter(bus_no=bus_no).first()

    def lock_bus(self, bus: Bus) -> Bus:
        try:
            return Bus.objects.select_for_update(nowait=False).get(pk=bus.pk)
        except DatabaseError:
            return Bus.objects.get(pk=bus.pk)

    def get_or_create_user(self, name: str, email: str) -> User:
        user, _ = User.objects.get_or_create(email=email, defaults={"name": name})
        if user.name != name:
            user.name = name
            user.save(update_fields=["name"])
        return user

    def get_active_bookings(
        self,
        *,
        bus: Bus,
        travel_date: date,
        direction: str,
    ) -> Sequence[Booking]:
        return list(
            Booking.objects.active()
            .filter(bus=bus, travel_date=travel_date, direction=direction)
            .only("seat_numbers", "category", "seat_count")
        )

    def count_recent_active_bookings(self, user: User, since: datetime) -> int:
        return (
            Booking.objects.active()
            .filter(user=user, created_at__gte=since)
            .count()
        )

    def create_booking(
        self,
        *,
        user: User,
        bus: Bus,
        travel_date: date,
        direction: str,
        category: str,
        seat_numbers: Iterable[int],
    ) -> Booking:
        seat_numbers = sorted(seat_numbers)
        with transaction.atomic():
            booking = Booking.objects.create(
                user=user,
                bus=bus,
                travel_date=travel_date,
                direction=direction,
                category=category,
                seat_count=len(seat_numbers),
                seat_numbers=seat_numbers,
            )
        return booking

    def get_booking_by_reference(
        self, booking_reference: str, for_update: bool = False
    ) -> Booking | None:
        queryset = Booking.objects.filter(booking_reference=booking_reference)
        if for_update:
            try:
                queryset = queryset.select_for_update(nowait=False)
            except DatabaseError:
                queryset = Booking.objects.filter(booking_reference=booking_reference)
        return queryset.first()

