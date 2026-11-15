from django.conf import settings
from django.db import models
from django.db.models import Q


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    ride = models.ForeignKey(
        "rides.Ride",
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    seats_requested = models.PositiveSmallIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    booking_status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["ride", "booking_status"]),
            models.Index(fields=["passenger", "booking_status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(seats_requested__gte=1),
                name="booking_seats_at_least_one",
            ),
            # A passenger may hold only ONE active (pending/confirmed) booking per ride.
            # Rejected or cancelled bookings don't count, so they can try again.
            models.UniqueConstraint(
                fields=["passenger", "ride"],
                condition=Q(booking_status__in=["pending", "confirmed"]),
                name="unique_active_booking_per_passenger_ride",
            ),
        ]

    def __str__(self):
        return f"Booking #{self.pk}: {self.passenger} → ride {self.ride_id} ({self.booking_status})"
