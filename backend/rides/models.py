from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Ride(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rides_offered",
    )
    source = models.CharField(max_length=120)
    destination = models.CharField(max_length=120)
    departure_datetime = models.DateTimeField()
    total_seats = models.PositiveSmallIntegerField()      # vehicle capacity offered
    available_seats = models.PositiveSmallIntegerField()  # seats still free
    price_per_seat = models.DecimalField(max_digits=8, decimal_places=2)
    vehicle_details = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SCHEDULED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["departure_datetime"]
        indexes = [
            models.Index(fields=["source", "destination", "departure_datetime"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_seats__gte=1) & Q(total_seats__lte=8),
                name="ride_total_seats_between_1_and_8",
            ),
            models.CheckConstraint(
                condition=Q(available_seats__lte=F("total_seats")),
                name="ride_available_not_above_total",
            ),
            models.CheckConstraint(
                condition=Q(price_per_seat__gte=0),
                name="ride_price_not_negative",
            ),
        ]

    def __str__(self):
        return f"{self.source} → {self.destination} ({self.departure_datetime:%d %b %Y %H:%M})"
