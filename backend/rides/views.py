from django.db import transaction
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from bookings.models import Booking

from .filters import RideFilter
from .models import Ride
from .permissions import IsRideDriver
from .serializers import RideSerializer

ACTIVE_BOOKING_STATES = [Booking.Status.PENDING, Booking.Status.CONFIRMED]


class RideViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """No DELETE: rides are cancelled (kept for history) rather than erased."""

    serializer_class = RideSerializer
    filterset_class = RideFilter
    search_fields = ["source", "destination", "vehicle_details"]
    ordering_fields = ["departure_datetime", "price_per_seat", "created_at"]
    ordering = ["departure_datetime"]

    def initialize_request(self, request, *args, **kwargs):
        # DRF builds the authenticators BEFORE it sets self.action, so we work out
        # here, from the HTTP method, whether this call is a public one.
        action_name = self.action_map.get(request.method.lower())
        self._is_public_call = action_name in ("list", "retrieve")
        return super().initialize_request(request, *args, **kwargs)

    def get_authenticators(self):
        # Public endpoints ignore the Authorization header, so a stale token in the
        # browser can never break searching.
        if getattr(self, "_is_public_call", False):
            return []
        return super().get_authenticators()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        if self.action in ("update", "partial_update", "cancel", "complete"):
            return [IsAuthenticated(), IsRideDriver()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Ride.objects.select_related("driver")
        if self.action == "list":  # search results: only upcoming, scheduled rides
            return queryset.filter(
                status=Ride.Status.SCHEDULED, departure_datetime__gt=timezone.now()
            )
        if self.action == "mine":
            return queryset.filter(driver=self.request.user)
        return queryset

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """GET /api/rides/mine/ - every ride I published, any status."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        ride = self.get_object()  # 404 if missing, 403 if not the driver
        with transaction.atomic():
            ride = Ride.objects.select_for_update().get(pk=ride.pk)
            if ride.status != Ride.Status.SCHEDULED:
                return Response(
                    {"detail": "Only scheduled rides can be cancelled."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ride.status = Ride.Status.CANCELLED
            ride.available_seats = ride.total_seats
            ride.save(update_fields=["status", "available_seats"])
            Booking.objects.filter(ride=ride, booking_status__in=ACTIVE_BOOKING_STATES).update(
                booking_status=Booking.Status.CANCELLED, updated_at=timezone.now()
            )
        return Response(self.get_serializer(ride).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        ride = self.get_object()
        with transaction.atomic():
            ride = Ride.objects.select_for_update().get(pk=ride.pk)
            if ride.status != Ride.Status.SCHEDULED:
                return Response(
                    {"detail": "Only scheduled rides can be completed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if ride.departure_datetime > timezone.now():
                return Response(
                    {"detail": "A ride can be marked completed only after its departure time."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ride.status = Ride.Status.COMPLETED
            ride.save(update_fields=["status"])
            # Requests the driver never answered are closed. Confirmed ones stay.
            Booking.objects.filter(ride=ride, booking_status=Booking.Status.PENDING).update(
                booking_status=Booking.Status.CANCELLED, updated_at=timezone.now()
            )
        return Response(self.get_serializer(ride).data)
