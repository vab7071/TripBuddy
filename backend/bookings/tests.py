import threading
from datetime import timedelta
from decimal import Decimal

from django.db import connection
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from rides.models import Ride
from rides.tests import make_booking, make_ride, make_user

from . import services
from .models import Booking

LIST = "/api/bookings/"
INCOMING = "/api/bookings/incoming/"


def detail(pk):
    return f"/api/bookings/{pk}/"


def act(pk, name):
    return f"/api/bookings/{pk}/{name}/"


class BookingBase(APITestCase):
    def setUp(self):
        self.driver = make_user("driver@example.com", "Driver")
        self.p1 = make_user("p1@example.com", "Passenger One")
        self.p2 = make_user("p2@example.com", "Passenger Two")
        self.stranger = make_user("stranger@example.com", "Stranger")
        self.ride = make_ride(self.driver)  # 3 seats, Rs 350 each, departs in 2 days

    def login(self, user):
        self.client.force_authenticate(user)


# ============================================================ requesting seats
class CreateBookingTests(BookingBase):
    def book(self, user, seats=1, ride=None):
        self.login(user)
        return self.client.post(
            LIST, {"ride": (ride or self.ride).id, "seats_requested": seats}, format="json"
        )

    def test_requires_login(self):
        res = self.client.post(LIST, {"ride": self.ride.id, "seats_requested": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_success_is_pending_and_does_not_deduct_seats(self):
        res = self.book(self.p1, seats=2)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data["booking_status"], "pending")
        self.assertEqual(Decimal(res.data["total_price"]), Decimal("700.00"))
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 3)  # unchanged until approval

    def test_cannot_book_own_ride(self):
        res = self.book(self.driver)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Booking.objects.count(), 0)

    def test_cannot_request_more_than_available(self):
        self.ride.available_seats = 1
        self.ride.save()
        res = self.book(self.p1, seats=2)
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)

    def test_invalid_seat_counts_rejected(self):
        for seats in (0, -1, 9):
            res = self.book(self.p1, seats=seats)
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("seats_requested", res.data)

    def test_unknown_ride_rejected(self):
        self.login(self.p1)
        res = self.client.post(LIST, {"ride": 99999, "seats_requested": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ride", res.data)

    def test_duplicate_active_booking_rejected(self):
        self.assertEqual(self.book(self.p1).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.book(self.p1).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Booking.objects.filter(passenger=self.p1).count(), 1)

    def test_can_rebook_after_rejection(self):
        make_booking(self.p1, self.ride, state="rejected")
        self.assertEqual(self.book(self.p1).status_code, status.HTTP_201_CREATED)

    def test_cannot_book_cancelled_ride(self):
        self.ride.status = Ride.Status.CANCELLED
        self.ride.save()
        self.assertEqual(self.book(self.p1).status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_book_departed_ride(self):
        self.ride.departure_datetime = timezone.now() - timedelta(hours=1)
        self.ride.save()
        self.assertEqual(self.book(self.p1).status_code, status.HTTP_400_BAD_REQUEST)


# ================================================================ viewing
class ViewBookingTests(BookingBase):
    def test_my_bookings_lists_only_mine(self):
        make_booking(self.p1, self.ride)
        make_booking(self.p2, self.ride)
        self.login(self.p1)
        res = self.client.get(LIST)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["passenger"]["id"], self.p1.id)

    def test_filter_my_bookings_by_status(self):
        make_booking(self.p1, self.ride, state="cancelled")
        make_booking(self.p1, self.ride, state="pending")
        self.login(self.p1)
        res = self.client.get(LIST, {"booking_status": "pending"})
        self.assertEqual(res.data["count"], 1)

    def test_stranger_cannot_see_booking(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.stranger)
        self.assertEqual(self.client.get(detail(booking.id)).status_code, status.HTTP_404_NOT_FOUND)

    def test_passenger_and_driver_can_see_booking(self):
        booking = make_booking(self.p1, self.ride)
        for user in (self.p1, self.driver):
            self.login(user)
            self.assertEqual(self.client.get(detail(booking.id)).status_code, status.HTTP_200_OK)

    def test_driver_inbox_shows_requests_on_own_rides_only(self):
        make_booking(self.p1, self.ride)
        make_booking(self.p2, self.ride)
        self.login(self.driver)
        self.assertEqual(self.client.get(INCOMING).data["count"], 2)
        self.login(self.p1)  # p1 drives nothing
        self.assertEqual(self.client.get(INCOMING).data["count"], 0)

    def test_inbox_requires_login(self):
        self.assertEqual(self.client.get(INCOMING).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_phone_numbers_hidden_until_confirmed(self):
        self.driver.phone_number = "9111111111"
        self.driver.save()
        self.p1.phone_number = "9222222222"
        self.p1.save()
        booking = make_booking(self.p1, self.ride, state="pending")

        self.login(self.p1)
        self.assertIsNone(self.client.get(detail(booking.id)).data["driver_phone"])
        self.login(self.driver)
        self.assertIsNone(self.client.get(detail(booking.id)).data["passenger_phone"])

        booking.booking_status = Booking.Status.CONFIRMED
        booking.save()

        self.login(self.p1)
        self.assertEqual(self.client.get(detail(booking.id)).data["driver_phone"], "9111111111")
        self.login(self.driver)
        self.assertEqual(self.client.get(detail(booking.id)).data["passenger_phone"], "9222222222")


# ============================================================ approve / reject
class ApproveRejectTests(BookingBase):
    def test_driver_approves_and_seats_are_deducted(self):
        booking = make_booking(self.p1, self.ride, seats=2)
        self.login(self.driver)
        res = self.client.post(act(booking.id, "approve"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["booking_status"], "confirmed")
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 1)

    def test_passenger_cannot_approve_own_booking(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.p1)
        self.assertEqual(self.client.post(act(booking.id, "approve")).status_code, status.HTTP_403_FORBIDDEN)
        booking.refresh_from_db()
        self.assertEqual(booking.booking_status, "pending")

    def test_stranger_cannot_approve(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.stranger)
        self.assertEqual(self.client.post(act(booking.id, "approve")).status_code, status.HTTP_404_NOT_FOUND)

    def test_approve_requires_login(self):
        booking = make_booking(self.p1, self.ride)
        self.assertEqual(self.client.post(act(booking.id, "approve")).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_approval_rechecks_available_seats(self):
        booking = make_booking(self.p1, self.ride, seats=2)
        self.ride.available_seats = 1  # seats vanished after the request was made
        self.ride.save()
        self.login(self.driver)
        res = self.client.post(act(booking.id, "approve"))
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        booking.refresh_from_db()
        self.assertEqual(booking.booking_status, "pending")

    def test_second_approval_that_would_overbook_fails(self):
        b1 = make_booking(self.p1, self.ride, seats=2)
        b2 = make_booking(self.p2, self.ride, seats=2)  # 2 + 2 > 3 seats
        self.login(self.driver)
        self.assertEqual(self.client.post(act(b1.id, "approve")).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.post(act(b2.id, "approve")).status_code, status.HTTP_409_CONFLICT)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 1)
        b2.refresh_from_db()
        self.assertEqual(b2.booking_status, "pending")

    def test_cannot_approve_twice_or_deduct_twice(self):
        booking = make_booking(self.p1, self.ride, seats=1)
        self.login(self.driver)
        self.client.post(act(booking.id, "approve"))
        res = self.client.post(act(booking.id, "approve"))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 2)

    def test_cannot_approve_after_departure(self):
        booking = make_booking(self.p1, self.ride)
        self.ride.departure_datetime = timezone.now() - timedelta(hours=1)
        self.ride.save()
        self.login(self.driver)
        self.assertEqual(self.client.post(act(booking.id, "approve")).status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_approve_rejected_booking(self):
        booking = make_booking(self.p1, self.ride, state="rejected")
        self.login(self.driver)
        self.assertEqual(self.client.post(act(booking.id, "approve")).status_code, status.HTTP_400_BAD_REQUEST)

    def test_driver_rejects_without_touching_seats(self):
        booking = make_booking(self.p1, self.ride, seats=2)
        self.login(self.driver)
        res = self.client.post(act(booking.id, "reject"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["booking_status"], "rejected")
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 3)

    def test_cannot_reject_confirmed_booking(self):
        booking = make_booking(self.p1, self.ride, state="confirmed")
        self.login(self.driver)
        self.assertEqual(self.client.post(act(booking.id, "reject")).status_code, status.HTTP_400_BAD_REQUEST)

    def test_passenger_cannot_reject(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.p1)
        self.assertEqual(self.client.post(act(booking.id, "reject")).status_code, status.HTTP_403_FORBIDDEN)


# ================================================================== cancel
class CancelBookingTests(BookingBase):
    def test_cancel_pending_leaves_seats_unchanged(self):
        booking = make_booking(self.p1, self.ride, seats=2)
        self.login(self.p1)
        res = self.client.post(act(booking.id, "cancel"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["booking_status"], "cancelled")
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 3)

    def test_cancel_confirmed_releases_seats(self):
        self.ride.available_seats = 1  # 2 seats currently held by the booking
        self.ride.save()
        booking = make_booking(self.p1, self.ride, seats=2, state="confirmed")
        self.login(self.p1)
        res = self.client.post(act(booking.id, "cancel"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 3)

    def test_cannot_cancel_confirmed_within_two_hours(self):
        self.ride.departure_datetime = timezone.now() + timedelta(hours=1)
        self.ride.available_seats = 2
        self.ride.save()
        booking = make_booking(self.p1, self.ride, seats=1, state="confirmed")
        self.login(self.p1)
        res = self.client.post(act(booking.id, "cancel"))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        booking.refresh_from_db()
        self.ride.refresh_from_db()
        self.assertEqual(booking.booking_status, "confirmed")
        self.assertEqual(self.ride.available_seats, 2)

    def test_driver_cannot_cancel_a_passengers_booking(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.driver)
        self.assertEqual(self.client.post(act(booking.id, "cancel")).status_code, status.HTTP_403_FORBIDDEN)

    def test_stranger_cannot_cancel(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.stranger)
        self.assertEqual(self.client.post(act(booking.id, "cancel")).status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_cancel_twice_or_release_seats_twice(self):
        self.ride.available_seats = 2
        self.ride.save()
        booking = make_booking(self.p1, self.ride, seats=1, state="confirmed")
        self.login(self.p1)
        self.client.post(act(booking.id, "cancel"))
        res = self.client.post(act(booking.id, "cancel"))
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.available_seats, 3)

    def test_cannot_cancel_after_departure(self):
        booking = make_booking(self.p1, self.ride)
        self.ride.departure_datetime = timezone.now() - timedelta(hours=1)
        self.ride.save()
        self.login(self.p1)
        self.assertEqual(self.client.post(act(booking.id, "cancel")).status_code, status.HTTP_400_BAD_REQUEST)

    def test_can_rebook_after_cancelling(self):
        booking = make_booking(self.p1, self.ride)
        self.login(self.p1)
        self.client.post(act(booking.id, "cancel"))
        res = self.client.post(LIST, {"ride": self.ride.id, "seats_requested": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)


# ============================================================ concurrency
class ConcurrencyTests(TransactionTestCase):
    """
    TransactionTestCase really COMMITS to the database (APITestCase wraps each test in
    one big transaction), so several threads can genuinely compete for the same row.
    """

    def test_simultaneous_approvals_never_overbook(self):
        driver = make_user("driver@example.com", "Driver")
        ride = make_ride(driver, total_seats=2, available_seats=2)
        booking_ids = [
            make_booking(make_user(f"p{i}@example.com", f"P{i}"), ride, seats=1).pk
            for i in range(6)
        ]

        barrier = threading.Barrier(len(booking_ids), timeout=15)
        results = []

        def worker(booking_id):
            try:
                barrier.wait()  # release all threads at the same instant
                services.approve_booking(booking_id)
                results.append("approved")
            except services.BookingConflict:
                results.append("full")
            except Exception as exc:  # anything unexpected must fail the test
                results.append(f"error: {exc!r}")
            finally:
                connection.close()  # each thread owns its own DB connection

        threads = [threading.Thread(target=worker, args=(pk,)) for pk in booking_ids]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)

        self.assertEqual(results.count("approved"), 2, results)
        self.assertEqual(results.count("full"), 4, results)

        ride.refresh_from_db()
        self.assertEqual(ride.available_seats, 0)
        confirmed = Booking.objects.filter(ride=ride, booking_status="confirmed")
        self.assertEqual(sum(b.seats_requested for b in confirmed), 2)
