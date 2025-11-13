import uuid

from django.db import models
from django.utils import timezone


class Bus(models.Model):
    bus_no = models.CharField(max_length=32, unique=True)
    start_point = models.CharField(max_length=64)
    end_point = models.CharField(max_length=64)
    total_seats = models.PositiveIntegerField()
    reserved_ladies = models.PositiveIntegerField(default=0)
    reserved_govt = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["bus_no"]

    def __str__(self) -> str:
        return f"{self.bus_no} ({self.start_point} ⇆ {self.end_point})"

    @property
    def general_seats(self) -> int:
        return max(self.total_seats - self.reserved_ladies - self.reserved_govt, 0)

    def ladies_seat_range(self) -> range:
        return range(1, self.reserved_ladies + 1)

    def govt_seat_range(self) -> range:
        start = self.reserved_ladies + 1
        end = self.reserved_ladies + self.reserved_govt
        return range(start, end + 1)

    def general_seat_range(self) -> range:
        start = self.reserved_ladies + self.reserved_govt + 1
        return range(start, self.total_seats + 1)


class User(models.Model):
    name = models.CharField(max_length=128)
    email = models.EmailField(unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} <{self.email}>"


class BookingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Booking.Status.ACTIVE)


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"

    class Category(models.TextChoices):
        GENERAL = "general", "General"
        LADIES = "ladies", "Ladies"
        GOVT = "govt", "Government"

    booking_reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings")
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="bookings")
    travel_date = models.DateField()
    direction = models.CharField(max_length=16)
    category = models.CharField(max_length=16, choices=Category.choices)
    seat_count = models.PositiveSmallIntegerField()
    seat_numbers = models.JSONField(default=list)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    objects = BookingQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["travel_date", "direction"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def cancel(self):
        if self.status == self.Status.CANCELLED:
            return
        self.status = self.Status.CANCELLED
        self.cancelled_at = timezone.now()
