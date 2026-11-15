from django.contrib import admin

from .models import Ride


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = (
        "id", "source", "destination", "departure_datetime", "driver",
        "available_seats", "total_seats", "price_per_seat", "status",
    )
    list_filter = ("status", "departure_datetime")
    search_fields = ("source", "destination", "driver__email", "driver__full_name")
    date_hierarchy = "departure_datetime"
