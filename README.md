# Bus Booking API

RESTful bus ticket booking service built with Django and Django REST Framework. It enforces reserved seating, category-based seat allocation, per-user rate limits, and transactional consistency.

## Requirements

- Python 3.11 (recommended via Anaconda/Miniconda)
- SQLite (bundled with Python)

## Quick Start

```bash
# create and activate a conda environment
conda create -y -n bus_booking python=3.11
conda activate bus_booking

# install dependencies
pip install -r requirements.txt

# apply migrations and run the API locally
python manage.py migrate
python manage.py runserver
```

Visit `http://127.0.0.1:8000/api/book_ticket` for booking requests.

## API Overview

### POST `/api/book_ticket`

Request body:

```json
{
  "user_name": "Alice",
  "user_email": "alice@example.com",
  "bus_no": "BUS-001",
  "travel_date": "2025-01-01",
  "requested_start": "CityA",
  "requested_end": "CityB",
  "seat_count": 2,
  "category": "general"
}
```

Key rules:

- Maximum 5 seats per booking
- Seats allocated with priority: requested category → general pool → other reserved pool
- Bus direction alternates daily (start→end on odd days, end→start on even days)
- Rate limit: up to 3 active bookings per user per rolling hour

Response (HTTP 201):

```json
{
  "booking_id": "f09c41d8-9528-4ddb-a4e6-3f2f8a74f1c1",
  "bus_no": "BUS-001",
  "travel_date": "2025-01-01",
  "start_point": "CityA",
  "end_point": "CityB",
  "category": "general",
  "seat_count": 2,
  "seat_numbers": [7, 8],
  "status": "active"
}
```

### DELETE `/api/cancel_ticket/{booking_id}`

Cancels a booking and releases seats. Returns cancellation status and timestamp.

## Testing

```bash
pytest
```

Tests cover successful bookings, validation errors, seat exhaustion, and cancellation flows.

### Test Case Summary

- `test_successful_booking` – Books two seats on an available bus and expects HTTP 201 with assigned seat numbers.
- `test_booking_with_invalid_data_returns_400` – Submits malformed payload (blank name, invalid email, zero seats, unknown category) and expects HTTP 400 validation errors.
- `test_booking_exceeding_available_seats_fails` – Fully books a bus, then attempts an extra seat; expects HTTP 400 due to unavailable seats.
- `test_cancel_valid_booking_releases_seats` – Cancels an existing booking and expects HTTP 200 with booking status updated to `cancelled`.
- `test_cancel_invalid_booking_returns_404` – Attempts to cancel a non-existent booking ID and expects HTTP 404.

## Analytics SQL

`SQL_QUERIES.md`.
