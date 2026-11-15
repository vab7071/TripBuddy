from django.db.models import Q
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import Booking
from .permissions import IsBookingDriver, IsBookingPassenger
from .serializers import BookingCreateSerializer, BookingSerializer


class BookingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Thin HTTP layer. All business rules are in bookings/services.py."""

    serializer_class = BookingSerializer
    filterset_fields = ["booking_status", "ride"]
    ordering_fields = ["created_at"]

    def get_permissions(self):
        if self.action in ("approve", "reject"):
            return [IsAuthenticated(), IsBookingDriver()]
        if self.action == "cancel":
            return [IsAuthenticated(), IsBookingPassenger()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = Booking.objects.select_related("ride", "ride__driver", "passenger")
        if self.action == "list":      # my bookings as a passenger
            return queryset.filter(passenger=user)
        if self.action == "incoming":  # requests on rides I drive
            return queryset.filter(ride__driver=user)
        # detail/approve/reject/cancel: only the two people involved can even see it
        return queryset.filter(Q(passenger=user) | Q(ride__driver=user))

    def _respond(self, booking_id, http_status=status.HTTP_200_OK):
        """Re-read the booking with its relations and serialise it."""
        booking = self.get_queryset().get(pk=booking_id)
        return Response(self.get_serializer(booking).data, status=http_status)

    # ------------------------------------------------------------- create
    def create(self, request, *args, **kwargs):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        booking = services.create_booking(
            passenger=request.user,
            ride_id=serializer.validated_data["ride"].pk,
            seats=serializer.validated_data["seats_requested"],
        )
        return self._respond(booking.pk, status.HTTP_201_CREATED)

    # ------------------------------------------------------ driver's inbox
    @action(detail=False, methods=["get"])
    def incoming(self, request):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    # -------------------------------------------------------- state changes
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        booking = self.get_object()  # 404 if not involved, 403 if not the driver
        services.approve_booking(booking.pk)
        return self._respond(booking.pk)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        booking = self.get_object()
        services.reject_booking(booking.pk)
        return self._respond(booking.pk)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()  # 403 if not the passenger who booked
        services.cancel_booking(booking.pk)
        return self._respond(booking.pk)
