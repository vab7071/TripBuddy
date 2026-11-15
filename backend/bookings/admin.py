from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "passenger", "ride", "seats_requested", "total_price", "booking_status", "created_at")
    list_filter = ("booking_status", "created_at")
    search_fields = ("passenger__email", "passenger__full_name", "ride__source", "ride__destination")
