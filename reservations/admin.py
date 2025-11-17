from django.contrib import admin
from reservations.models import Bus, User, Booking


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ["bus_no", "start_point", "end_point", "total_seats", "reserved_ladies", "reserved_govt"]
    list_filter = ["start_point", "end_point"]
    search_fields = ["bus_no", "start_point", "end_point"]


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["name", "email"]
    search_fields = ["name", "email"]


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["booking_reference", "user", "bus", "travel_date", "status", "seat_count", "category"]
    list_filter = ["status", "category", "travel_date"]
    search_fields = ["booking_reference", "user__name", "user__email", "bus__bus_no"]
    readonly_fields = ["booking_reference", "created_at", "updated_at", "cancelled_at"]
    date_hierarchy = "travel_date"
