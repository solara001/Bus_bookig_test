"""Integration-style API tests covering the main booking and cancellation flows."""

from datetime import date, timedelta
import uuid

import pytest
from rest_framework.test import APIClient

from reservations.models import Booking, Bus

pytestmark = pytest.mark.django_db


def create_bus(
    *,
    bus_no: str = "BUS-001",
    start_point: str = "CityA",
    end_point: str = "CityB",
    total_seats: int = 40,
    reserved_ladies: int = 4,
    reserved_govt: int = 2,
) -> Bus:
    return Bus.objects.create(
        bus_no=bus_no,
        start_point=start_point,
        end_point=end_point,
        total_seats=total_seats,
        reserved_ladies=reserved_ladies,
        reserved_govt=reserved_govt,
    )


def route_for_date(bus: Bus, travel_date: date) -> tuple[str, str]:
    if travel_date.toordinal() % 2 == 1:
        return bus.start_point, bus.end_point
    return bus.end_point, bus.start_point


def test_successful_booking():
    """Booking within limits returns HTTP 201 and assigns the requested number of seats."""
    bus = create_bus()
    client = APIClient()
    travel_date = date(2025, 1, 1)
    start_point, end_point = route_for_date(bus, travel_date)

    payload = {
        "user_name": "Alice",
        "user_email": "alice@example.com",
        "bus_no": bus.bus_no,
        "travel_date": travel_date,
        "requested_start": start_point,
        "requested_end": end_point,
        "seat_count": 2,
        "category": Booking.Category.GENERAL,
    }

    response = client.post("/api/book_ticket", data=payload, format="json")

    assert response.status_code == 201
    data = response.json()
    assert data["seat_count"] == 2
    assert len(data["seat_numbers"]) == 2
    assert Booking.objects.count() == 1


def test_booking_with_invalid_data_returns_400():
    """Malformed payload yields HTTP 400 with serializer validation errors."""
    bus = create_bus()
    client = APIClient()
    travel_date = date(2025, 1, 1)
    start_point, end_point = route_for_date(bus, travel_date)

    payload = {
        "user_name": "",
        "user_email": "invalid",
        "bus_no": bus.bus_no,
        "travel_date": travel_date,
        "requested_start": start_point,
        "requested_end": end_point,
        "seat_count": 0,
        "category": "unknown",
    }

    response = client.post("/api/book_ticket", data=payload, format="json")

    assert response.status_code == 400


def test_booking_exceeding_available_seats_fails():
    """When capacity is exhausted, the API rejects additional reservations."""
    bus = create_bus(total_seats=3, reserved_ladies=1, reserved_govt=1)
    client = APIClient()
    travel_date = date(2025, 1, 1)
    start_point, end_point = route_for_date(bus, travel_date)

    first_payload = {
        "user_name": "Bob",
        "user_email": "bob@example.com",
        "bus_no": bus.bus_no,
        "travel_date": travel_date,
        "requested_start": start_point,
        "requested_end": end_point,
        "seat_count": 3,
        "category": Booking.Category.GENERAL,
    }
    first_response = client.post("/api/book_ticket", data=first_payload, format="json")
    assert first_response.status_code == 201

    second_payload = {
        "user_name": "Carol",
        "user_email": "carol@example.com",
        "bus_no": bus.bus_no,
        "travel_date": travel_date,
        "requested_start": start_point,
        "requested_end": end_point,
        "seat_count": 1,
        "category": Booking.Category.GENERAL,
    }

    second_response = client.post("/api/book_ticket", data=second_payload, format="json")
    assert second_response.status_code == 400


def test_cancel_valid_booking_releases_seats():
    """Cancelling an existing booking responds 200 and marks it as cancelled."""
    bus = create_bus()
    client = APIClient()
    travel_date = date(2025, 1, 1)
    start_point, end_point = route_for_date(bus, travel_date)

    payload = {
        "user_name": "Dana",
        "user_email": "dana@example.com",
        "bus_no": bus.bus_no,
        "travel_date": travel_date,
        "requested_start": start_point,
        "requested_end": end_point,
        "seat_count": 1,
        "category": Booking.Category.GENERAL,
    }
    response = client.post("/api/book_ticket", data=payload, format="json")
    booking_id = response.json()["booking_id"]

    cancel_response = client.delete(f"/api/cancel_ticket/{booking_id}")
    assert cancel_response.status_code == 200
    assert Booking.objects.get().status == Booking.Status.CANCELLED


def test_cancel_invalid_booking_returns_404():
    """Attempting to cancel an unknown booking ID responds with HTTP 404."""
    client = APIClient()
    random_id = uuid.uuid4()
    response = client.delete(f"/api/cancel_ticket/{random_id}")
    assert response.status_code == 404

