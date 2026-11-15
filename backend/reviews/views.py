from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import services
from .models import Review
from .serializers import ReviewCreateSerializer, ReviewPersonSerializer, ReviewSerializer


class ReviewViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """No update or delete: published reviews stay as written (admins can moderate)."""

    serializer_class = ReviewSerializer
    filterset_fields = ["reviewed_user", "reviewer", "ride", "rating"]
    ordering_fields = ["created_at", "rating"]
    ordering = ["-created_at"]

    def initialize_request(self, request, *args, **kwargs):
        # Same technique as rides: a stale token must not break PUBLIC reads.
        action_name = self.action_map.get(request.method.lower())
        self._is_public_call = action_name in ("list", "retrieve")
        return super().initialize_request(request, *args, **kwargs)

    def get_authenticators(self):
        if getattr(self, "_is_public_call", False):
            return []
        return super().get_authenticators()

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Review.objects.select_related("reviewer", "reviewed_user", "ride")
        if self.action == "mine":
            return queryset.filter(reviewer=self.request.user)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        review = services.create_review(
            reviewer=request.user,
            ride_id=data["ride"],
            reviewed_user_id=data["reviewed_user"],
            rating=data["rating"],
            comment=data.get("comment", ""),
        )
        review = self.get_queryset().get(pk=review.pk)
        return Response(self.get_serializer(review).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def mine(self, request):
        """Reviews I have written."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)

    @action(detail=False, methods=["get"])
    def pending(self, request):
        """Completed rides where I can still leave a review (drives the 'Rate' buttons)."""
        items = [
            {
                "ride": ride.id,
                "ride_summary": f"{ride.source} → {ride.destination}",
                "departure_datetime": ride.departure_datetime,
                "reviewed_user": ReviewPersonSerializer(person, context={"request": request}).data,
            }
            for ride, person in services.reviewable_targets(request.user)
        ]
        return Response(items)
