"""
Review business rules (eligibility, duplicates).
A review is allowed only between two participants of a COMPLETED ride:
  - a confirmed passenger may review the driver
  - the driver may review a confirmed passenger
"""
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import APIException

from bookings.models import Booking
from rides.models import Ride

from .models import Review


class ReviewError(APIException):
    status_code = 400
    default_detail = "Invalid review."
    default_code = "review_error"


class ReviewForbidden(APIException):
    status_code = 403
    default_detail = "You are not allowed to review this ride."
    default_code = "review_forbidden"


class ReviewConflict(APIException):
    status_code = 409
    default_detail = "You have already reviewed this person for this ride."
    default_code = "review_conflict"


def _confirmed_passenger_ids(ride):
    return set(
        Booking.objects.filter(ride=ride, booking_status=Booking.Status.CONFIRMED)
        .values_list("passenger_id", flat=True)
    )


def create_review(reviewer, ride_id, reviewed_user_id, rating, comment=""):
    ride = get_object_or_404(Ride, pk=ride_id)

    if ride.status != Ride.Status.COMPLETED:
        raise ReviewError("You can review a ride only after it has been completed.")

    if reviewer.id == reviewed_user_id:
        raise ReviewError("You cannot review yourself.")

    passengers = _confirmed_passenger_ids(ride)
    reviewer_is_driver = ride.driver_id == reviewer.id
    reviewer_is_passenger = reviewer.id in passengers

    if not (reviewer_is_driver or reviewer_is_passenger):
        raise ReviewForbidden("Only the driver and confirmed passengers of this ride can leave reviews.")

    if reviewer_is_passenger and reviewed_user_id != ride.driver_id:
        raise ReviewError("Passengers can review only the driver of the ride.")
    if reviewer_is_driver and reviewed_user_id not in passengers:
        raise ReviewError("Drivers can review only confirmed passengers of the ride.")

    try:
        with transaction.atomic():
            return Review.objects.create(
                reviewer=reviewer,
                reviewed_user_id=reviewed_user_id,
                ride=ride,
                rating=rating,
                comment=comment.strip(),
            )
    except IntegrityError:
        # Two identical requests at the same instant: the DB unique constraint wins.
        raise ReviewConflict()


def reviewable_targets(user):
    """List of (ride, person) pairs the user can still review."""
    already = set(
        Review.objects.filter(reviewer=user).values_list("ride_id", "reviewed_user_id")
    )
    targets = []

    # As a passenger: the driver of each completed ride I was confirmed on
    bookings = Booking.objects.filter(
        passenger=user, booking_status=Booking.Status.CONFIRMED, ride__status=Ride.Status.COMPLETED
    ).select_related("ride", "ride__driver")
    for b in bookings:
        if (b.ride_id, b.ride.driver_id) not in already:
            targets.append((b.ride, b.ride.driver))

    # As a driver: each confirmed passenger on my completed rides
    bookings = Booking.objects.filter(
        ride__driver=user, booking_status=Booking.Status.CONFIRMED, ride__status=Ride.Status.COMPLETED
    ).select_related("ride", "passenger")
    for b in bookings:
        if (b.ride_id, b.passenger_id) not in already:
            targets.append((b.ride, b.passenger))

    return targets
