from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .exceptions import (
    BookingError,
    BookingNotFoundError,
    BusNotFoundError,
    RateLimitExceededError,
    SeatUnavailableError,
    ValidationError,
)
from .serializers import (
    BookingRequestSerializer,
    BookingResponseSerializer,
    CancellationResponseSerializer,
)
from .services import BookingService


class BookingView(APIView):
    service_class = BookingService

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = self.service_class()

    def post(self, request, *args, **kwargs):
        serializer = BookingRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = self.service.book_ticket(**serializer.validated_data)
        except BookingError as exc:
            return self._handle_error(exc)

        response_payload = BookingResponseSerializer(
            instance={
                "booking_id": result.booking.booking_reference,
                "bus_no": result.booking.bus.bus_no,
                "travel_date": result.booking.travel_date,
                "start_point": result.start_point,
                "end_point": result.end_point,
                "category": result.booking.category,
                "seat_count": result.booking.seat_count,
                "seat_numbers": result.booking.seat_numbers,
                "status": result.booking.status,
            }
        )
        return Response(response_payload.data, status=status.HTTP_201_CREATED)

    def _handle_error(self, exc: BookingError):
        if isinstance(exc, BusNotFoundError):
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        if isinstance(exc, (SeatUnavailableError, ValidationError)):
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(exc, RateLimitExceededError):
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        return Response({"detail": "Unexpected error."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CancelBookingView(APIView):
    service_class = BookingService

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = self.service_class()

    def delete(self, request, booking_id, *args, **kwargs):
        try:
            booking = self.service.cancel_booking(str(booking_id))
        except BookingNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except BookingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        payload = CancellationResponseSerializer(
            instance={
                "booking_id": booking.booking_reference,
                "status": booking.status,
                "cancelled_at": booking.cancelled_at,
            }
        )
        return Response(payload.data, status=status.HTTP_200_OK)
