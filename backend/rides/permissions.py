from rest_framework.permissions import BasePermission


class IsRideDriver(BasePermission):
    """Object-level rule: only the driver who published the ride may modify it."""

    message = "Only the driver of this ride can perform this action."

    def has_object_permission(self, request, view, obj):
        return obj.driver_id == request.user.id
