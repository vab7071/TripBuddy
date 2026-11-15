"""
Booking business rules.

Every function here runs inside transaction.atomic() and locks rows with
select_for_update() so that concurrent requests cannot overbook a ride.
LOCK ORDER IS ALWAYS: ride row first, then booking row (prevents deadlocks).
"""
from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException

from rides.models import Ride

from .models import Booking

# Confirmed bookings may be cancelled only if departure is at least this far away.
CANCELLATION_CUTOFF = timedelta(hours=2)

ACTIVE_STATES = [Booking.Status.PENDING, Booking.Status.CONFIRMED]


class BookingError(APIException):
    """The request breaks a business rule (HTTP 400)."""

    status_code = 400
    default_detail = "Invalid booking operation."
    default_code = "booking_error"


class BookingConflict(APIException):
    """The request conflicts with current state, e.g. seats taken (HTTP 409)."""

    status_code = 409
    default_detail = "Conflict with the current state of the ride."
    default_code = "booking_conflict"


# ----------------------------------------------------------------- helpers
def _ensure_ride_open(ride):
    if ride.status != Ride.Status.SCHEDULED:
        raise BookingError("This ride is not open for booking.")
    if ride.departure_datetime <= timezone.now():
        raise BookingError("This ride has already departed.")


def _lock_ride_and_booking(booking_id):
    """Lock the ride row, then the booking row (always in this order)."""
    ride_id = (
        Booking.objects.filter(pk=booking_id).values_list("ride_id", flat=True).first()
    )
    if ride_id is None:
        raise BookingError("Booking not found.")
    ride = Ride.objects.select_for_update().get(pk=ride_id)
    booking = Booking.objects.select_for_update().get(pk=booking_id)
    return ride, booking


# ------------------------------------------------------------------ create
def create_booking(passenger, ride_id, seats):
    """Passenger requests seats. Nothing is deducted until the driver approves."""
    with transaction.atomic():
        # Locking the ride also serialises duplicate requests from the same user.
        ride = get_object_or_404(Ride.objects.select_for_update(), pk=ride_id)

        if ride.driver_id == passenger.id:
            raise BookingError("You cannot book your own ride.")
        _ensure_ride_open(ride)

        already = Booking.objects.filter(
            passenger=passenger, ride=ride, booking_status__in=ACTIVE_STATES
        ).exists()
        if already:
            raise BookingConflict("You already have an active booking for this ride.")

        if seats > ride.available_seats:
            if ride.available_seats == 0:
                raise BookingConflict("No seats are available on this ride.")
            raise BookingConflict(f"Only {ride.available_seats} seat(s) available.")

        return Booking.objects.create(
            passenger=passenger,
            ride=ride,
            seats_requested=seats,
            total_price=ride.price_per_seat * seats,
        )


# ----------------------------------------------------------------- approve
def approve_booking(booking_id):
    """Driver confirms a request. Seats are re-checked under lock, then deducted."""
    with transaction.atomic():
        ride, booking = _lock_ride_and_booking(booking_id)

        if booking.booking_status != Booking.Status.PENDING:
            raise BookingError(
                f"Only pending requests can be approved (this one is {booking.booking_status})."
            )
        _ensure_ride_open(ride)

        if booking.seats_requested > ride.available_seats:
            raise BookingConflict(
                f"Cannot approve: only {ride.available_seats} seat(s) left, "
                f"{booking.seats_requested} requested."
            )

        ride.available_seats -= booking.seats_requested
        ride.save(update_fields=["available_seats"])

        booking.booking_status = Booking.Status.CONFIRMED
        booking.save(update_fields=["booking_status", "updated_at"])
        return booking


# ------------------------------------------------------------------ reject
def reject_booking(booking_id):
    with transaction.atomic():
        _ride, booking = _lock_ride_and_booking(booking_id)

        if booking.booking_status != Booking.Status.PENDING:
            raise BookingError(
                f"Only pending requests can be rejected (this one is {booking.booking_status})."
            )
        booking.booking_status = Booking.Status.REJECTED
        booking.save(update_fields=["booking_status", "updated_at"])
        return booking


# ------------------------------------------------------------------ cancel
def cancel_booking(booking_id):
    """Passenger cancels. Confirmed bookings release their seats (subject to the cutoff)."""
    with transaction.atomic():
        ride, booking = _lock_ride_and_booking(booking_id)

        if booking.booking_status not in ACTIVE_STATES:
            raise BookingError(f"A {booking.booking_status} booking cannot be cancelled.")

        now = timezone.now()
        if ride.departure_datetime <= now:
            raise BookingError("This ride has already departed.")

        if booking.booking_status == Booking.Status.CONFIRMED:
            if ride.departure_datetime - now < CANCELLATION_CUTOFF:
                raise BookingError(
                    "Confirmed bookings cannot be cancelled within 2 hours of departure."
                )
            # Release the seats (never above the vehicle capacity).
            ride.available_seats = min(
                ride.total_seats, ride.available_seats + booking.seats_requested
            )
            ride.save(update_fields=["available_seats"])

        booking.booking_status = Booking.Status.CANCELLED
        booking.save(update_fields=["booking_status", "updated_at"])
        return booking
