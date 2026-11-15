from rest_framework.permissions import BasePermission


class IsBookingDriver(BasePermission):
    """Only the driver of the booked ride may approve or reject."""

    message = "Only the driver of this ride can approve or reject booking requests."

    def has_object_permission(self, request, view, obj):
        return obj.ride.driver_id == request.user.id


class IsBookingPassenger(BasePermission):
    """Only the passenger who made the booking may cancel it."""

    message = "Only the passenger who made this booking can cancel it."

    def has_object_permission(self, request, view, obj):
        return obj.passenger_id == request.user.id
