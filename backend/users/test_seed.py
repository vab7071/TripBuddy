from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from bookings.models import Booking
from rides.models import Ride
from users.models import User


class SeedDemoTests(TestCase):
    def test_seed_is_repeatable_and_keeps_seats_consistent(self):
        call_command("seed_demo", stdout=StringIO())
        first = (User.objects.count(), Ride.objects.count(), Booking.objects.count())
        call_command("seed_demo", stdout=StringIO())
        second = (User.objects.count(), Ride.objects.count(), Booking.objects.count())
        self.assertEqual(first, second)

        for ride in Ride.objects.filter(status="scheduled"):
            confirmed = sum(
                b.seats_requested for b in ride.bookings.filter(booking_status="confirmed")
            )
            self.assertEqual(ride.available_seats, ride.total_seats - confirmed)
