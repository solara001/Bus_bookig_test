from rest_framework import serializers

from .models import Booking


class BookingRequestSerializer(serializers.Serializer):
    user_name = serializers.CharField(max_length=128)
    user_email = serializers.EmailField()
    bus_no = serializers.CharField(max_length=32)
    travel_date = serializers.DateField()
    requested_start = serializers.CharField(max_length=64)
    requested_end = serializers.CharField(max_length=64)
    seat_count = serializers.IntegerField(min_value=1, max_value=5)
    category = serializers.ChoiceField(choices=Booking.Category.choices)


class BookingResponseSerializer(serializers.Serializer):
    booking_id = serializers.UUIDField()
    bus_no = serializers.CharField()
    travel_date = serializers.DateField()
    start_point = serializers.CharField()
    end_point = serializers.CharField()
    category = serializers.CharField()
    seat_count = serializers.IntegerField()
    seat_numbers = serializers.ListField(child=serializers.IntegerField())
    status = serializers.CharField()


class CancellationResponseSerializer(serializers.Serializer):
    booking_id = serializers.UUIDField()
    status = serializers.CharField()
    cancelled_at = serializers.DateTimeField()

