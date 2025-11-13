from django.urls import path

from .views import BookingView, CancelBookingView

urlpatterns = [
    path("book_ticket", BookingView.as_view(), name="book-ticket"),
    path("cancel_ticket/<uuid:booking_id>", CancelBookingView.as_view(), name="cancel-ticket"),
]

