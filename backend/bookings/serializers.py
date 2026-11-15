from rest_framework import serializers

from rides.models import Ride
from users.models import User

from .models import Booking


class PersonSerializer(serializers.ModelSerializer):
    """Name and photo only. Phone numbers are added separately, under rules."""

    class Meta:
        model = User
        fields = ["id", "full_name", "profile_image"]


class BookingRideSerializer(serializers.ModelSerializer):
    driver = PersonSerializer(read_only=True)

    class Meta:
        model = Ride
        fields = [
            "id", "source", "destination", "departure_datetime",
            "price_per_seat", "vehicle_details", "status", "driver",
        ]


class BookingCreateSerializer(serializers.Serializer):
    """Validates the INPUT of a booking request (shape only; rules live in services.py)."""

    ride = serializers.PrimaryKeyRelatedField(queryset=Ride.objects.all())
    seats_requested = serializers.IntegerField(min_value=1, max_value=8)


class BookingSerializer(serializers.ModelSerializer):
    """The OUTPUT of a booking."""

    ride = BookingRideSerializer(read_only=True)
    passenger = PersonSerializer(read_only=True)
    driver_phone = serializers.SerializerMethodField()
    passenger_phone = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id", "ride", "passenger", "seats_requested", "total_price",
            "booking_status", "driver_phone", "passenger_phone",
            "created_at", "updated_at",
        ]
        read_only_fields = fields

    def get_driver_phone(self, obj):
        """Passenger sees the driver's phone only once the booking is confirmed."""
        user = self.context["request"].user
        if obj.booking_status == Booking.Status.CONFIRMED and obj.passenger_id == user.id:
            return obj.ride.driver.phone_number
        return None

    def get_passenger_phone(self, obj):
        """Driver sees the passenger's phone only once the booking is confirmed."""
        user = self.context["request"].user
        if obj.booking_status == Booking.Status.CONFIRMED and obj.ride.driver_id == user.id:
            return obj.passenger.phone_number
        return None
