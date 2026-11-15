from django.db.models import Avg, Count, Sum
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from bookings.models import Booking
from reviews.models import Review
from rides.models import Ride
from users.models import User


class PlatformStatsView(APIView):
    """GET /api/stats/ - platform-wide numbers. Staff accounts only."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        bookings = Booking.objects.values("booking_status").annotate(n=Count("id"))
        rides = Ride.objects.values("status").annotate(n=Count("id"))
        revenue = (
            Booking.objects.filter(booking_status=Booking.Status.CONFIRMED)
            .aggregate(total=Sum("total_price"))["total"]
            or 0
        )
        return Response(
            {
                "users": User.objects.count(),
                "rides": {row["status"]: row["n"] for row in rides},
                "bookings": {row["booking_status"]: row["n"] for row in bookings},
                "confirmed_booking_value": revenue,
                "reviews": Review.objects.count(),
                "average_rating": Review.objects.aggregate(a=Avg("rating"))["a"],
            }
        )
