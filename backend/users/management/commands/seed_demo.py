"""
Create a repeatable demo data set.

    python manage.py seed_demo

Safe to run many times: it removes only users whose email ends with
@demo.tripbuddy.test (and, via cascade, their rides, bookings and reviews),
then rebuilds them. Your own accounts are never touched.
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from bookings import services
from bookings.models import Booking
from reviews.models import Review
from rides.models import Ride
from users.models import User

DOMAIN = "@demo.tripbuddy.test"
PASSWORD = "Demo!Trip#2026"

DRIVERS = [
    ("Rohan Mehta", "9900000001"),
    ("Priya Nair", "9900000002"),
    ("Arjun Deshpande", "9900000003"),
]
PASSENGERS = [
    ("Sneha Kulkarni", "9800000001"),
    ("Imran Shaikh", "9800000002"),
    ("Kavya Iyer", "9800000003"),
    ("Vikram Joshi", "9800000004"),
]

# (driver index, source, destination, days from now, hour, seats, price, vehicle, note)
UPCOMING = [
    (0, "Pune", "Mumbai", 1, 7, 3, "350", "Honda City MH12AB1234", "AC car, one stop at Lonavala."),
    (0, "Mumbai", "Pune", 2, 18, 4, "380", "Honda City MH12AB1234", "Evening return trip."),
    (1, "Pune", "Nashik", 2, 8, 3, "300", "Maruti Ertiga MH14CD5678", "Luggage space available."),
    (1, "Nashik", "Pune", 3, 17, 2, "320", "Maruti Ertiga MH14CD5678", "Non-smoking ride."),
    (2, "Pune", "Goa", 4, 6, 3, "900", "Toyota Innova MH12EF9012", "Overnight trip, music welcome."),
    (2, "Mumbai", "Nashik", 5, 9, 4, "280", "Hyundai Creta MH02GH3456", "Direct, no stops."),
    (0, "Pune", "Mumbai", 6, 7, 3, "340", "Honda City MH12AB1234", "Weekday commute."),
    (1, "Pune", "Kolhapur", 7, 8, 3, "450", "Maruti Ertiga MH14CD5678", "Two short breaks."),
]


class Command(BaseCommand):
    help = "Create demo drivers, passengers, rides, bookings and reviews."

    @transaction.atomic
    def handle(self, *args, **options):
        removed, _ = User.objects.filter(email__endswith=DOMAIN).delete()
        if removed:
            self.stdout.write(f"Removed {removed} old demo records.")

        now = timezone.now()

        def make_user(name, phone):
            email = name.lower().replace(" ", ".") + DOMAIN
            return User.objects.create_user(
                email=email, password=PASSWORD, full_name=name, phone_number=phone
            )

        drivers = [make_user(*d) for d in DRIVERS]
        passengers = [make_user(*p) for p in PASSENGERS]
        sneha, imran, kavya, vikram = passengers

        # ---- upcoming rides
        rides = []
        for d, src, dst, days, hour, seats, price, vehicle, note in UPCOMING:
            when = (now + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
            rides.append(Ride.objects.create(
                driver=drivers[d], source=src, destination=dst, departure_datetime=when,
                total_seats=seats, available_seats=seats, price_per_seat=Decimal(price),
                vehicle_details=vehicle, description=note,
            ))

        # ---- bookings in every state, created through the real service layer
        def book(passenger, ride, seats, outcome):
            booking = services.create_booking(passenger, ride.id, seats)
            if outcome == "approve":
                services.approve_booking(booking.id)
            elif outcome == "reject":
                services.reject_booking(booking.id)
            elif outcome == "cancel":
                services.cancel_booking(booking.id)
            return booking

        book(sneha, rides[0], 1, "approve")   # Pune -> Mumbai: 2 of 3 seats left
        book(imran, rides[0], 1, "pending")   # waiting for the driver
        book(kavya, rides[0], 1, "reject")    # rejected
        book(sneha, rides[2], 2, "approve")   # Pune -> Nashik: 1 of 3 left
        book(vikram, rides[2], 1, "approve")  # now full
        book(imran, rides[4], 1, "pending")   # Pune -> Goa
        book(kavya, rides[4], 1, "approve")
        book(vikram, rides[5], 2, "cancel")   # cancelled by passenger

        # ---- completed past rides with reviews
        def past_ride(driver, src, dst, days_ago, price, vehicle, passengers_in):
            when = now - timedelta(days=days_ago)
            ride = Ride.objects.create(
                driver=driver, source=src, destination=dst, departure_datetime=when,
                total_seats=4, available_seats=4 - len(passengers_in),
                price_per_seat=Decimal(price), vehicle_details=vehicle,
                description="Completed demo ride.", status=Ride.Status.COMPLETED,
            )
            for p in passengers_in:
                Booking.objects.create(
                    passenger=p, ride=ride, seats_requested=1,
                    total_price=Decimal(price), booking_status=Booking.Status.CONFIRMED,
                )
            return ride

        r1 = past_ride(drivers[0], "Pune", "Mumbai", 5, "350", "Honda City MH12AB1234", [sneha, imran])
        r2 = past_ride(drivers[1], "Nashik", "Pune", 9, "320", "Maruti Ertiga MH14CD5678", [kavya, vikram])
        r3 = past_ride(drivers[2], "Pune", "Goa", 14, "900", "Toyota Innova MH12EF9012", [sneha])

        reviews = [
            (sneha, drivers[0], r1, 5, "Punctual and very friendly."),
            (imran, drivers[0], r1, 4, "Smooth drive, comfortable car."),
            (kavya, drivers[1], r2, 5, "Great conversation, safe driving."),
            (vikram, drivers[1], r2, 4, "On time and clean car."),
            (sneha, drivers[2], r3, 5, "Perfect overnight trip."),
            (drivers[0], sneha, r1, 5, "Polite and on time passenger."),
        ]
        for reviewer, target, ride, rating, comment in reviews:
            Review.objects.create(reviewer=reviewer, reviewed_user=target, ride=ride,
                                  rating=rating, comment=comment)

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(drivers)} drivers, {len(passengers)} passengers, "
            f"{Ride.objects.filter(driver__email__endswith=DOMAIN).count()} rides, "
            f"{Booking.objects.filter(passenger__email__endswith=DOMAIN).count()} bookings, "
            f"{Review.objects.filter(reviewer__email__endswith=DOMAIN).count()} reviews."
        ))
        self.stdout.write(f"Demo login (all demo accounts): password {PASSWORD}")
        self.stdout.write("Example: rohan.mehta" + DOMAIN + "  (driver),  sneha.kulkarni" + DOMAIN + "  (passenger)")
