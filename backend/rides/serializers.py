from django.db import transaction
from django.db.models import Avg, Count, Sum
from django.utils import timezone
from rest_framework import serializers

from bookings.models import Booking
from users.models import User

from .models import Ride


class DriverSummarySerializer(serializers.ModelSerializer):
    """What the public may see about a driver (no email, no phone)."""

    rating = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "full_name", "profile_image", "rating"]

    def get_rating(self, obj):
        stats = obj.reviews_received.aggregate(avg=Avg("rating"), count=Count("id"))
        average = round(stats["avg"], 1) if stats["avg"] is not None else None
        return {"average": average, "count": stats["count"]}


class RideSerializer(serializers.ModelSerializer):
    driver = DriverSummarySerializer(read_only=True)

    class Meta:
        model = Ride
        fields = [
            "id", "driver", "source", "destination", "departure_datetime",
            "total_seats", "available_seats", "price_per_seat",
            "vehicle_details", "description", "status", "created_at",
        ]
        # The server controls these, never the client.
        read_only_fields = ["id", "driver", "available_seats", "status", "created_at"]

    # ------------------------------------------------------- field validation
    def validate_source(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter a valid source city.")
        return value

    def validate_destination(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter a valid destination city.")
        return value

    def validate_departure_datetime(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Departure must be in the future.")
        return value

    def validate_total_seats(self, value):
        if not 1 <= value <= 8:
            raise serializers.ValidationError("Seats must be between 1 and 8.")
        return value

    def validate_price_per_seat(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price per seat must be greater than zero.")
        return value

    def validate_vehicle_details(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Enter the vehicle model and number.")
        return value

    # ------------------------------------------------------ object validation
    def validate(self, attrs):
        # Editing is allowed only while the ride is still upcoming.
        if self.instance is not None:
            ride = self.instance
            if ride.status != Ride.Status.SCHEDULED or ride.departure_datetime <= timezone.now():
                raise serializers.ValidationError("Only upcoming scheduled rides can be edited.")

        source = attrs.get("source", getattr(self.instance, "source", ""))
        destination = attrs.get("destination", getattr(self.instance, "destination", ""))
        if source.strip().lower() == destination.strip().lower():
            raise serializers.ValidationError(
                {"destination": "Source and destination must be different."}
            )
        return attrs

    # ------------------------------------------------------------ create/update
    def create(self, validated_data):
        validated_data["driver"] = self.context["request"].user
        validated_data["available_seats"] = validated_data["total_seats"]  # all seats free
        return super().create(validated_data)

    def update(self, instance, validated_data):
        with transaction.atomic():
            # Lock the row so a booking approval can't change seats mid-edit.
            ride = Ride.objects.select_for_update().get(pk=instance.pk)
            if "total_seats" in validated_data:
                confirmed = (
                    Booking.objects.filter(ride=ride, booking_status=Booking.Status.CONFIRMED)
                    .aggregate(total=Sum("seats_requested"))["total"]
                    or 0
                )
                new_total = validated_data["total_seats"]
                if new_total < confirmed:
                    raise serializers.ValidationError(
                        {"total_seats": f"{confirmed} seat(s) are already confirmed; total cannot be lower."}
                    )
                ride.available_seats = new_total - confirmed
            for field, value in validated_data.items():
                setattr(ride, field, value)
            ride.save()
        return ride
