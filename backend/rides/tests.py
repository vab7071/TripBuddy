from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from bookings.models import Booking
from users.models import User

from .models import Ride

LIST = "/api/rides/"
MINE = "/api/rides/mine/"


def detail(pk):
    return f"/api/rides/{pk}/"


def make_user(email, name="Test User"):
    return User.objects.create_user(
        email=email, password="Zebra!Lamp#771", full_name=name, phone_number="9876543210"
    )


def make_ride(driver, **overrides):
    data = dict(
        driver=driver,
        source="Pune",
        destination="Mumbai",
        departure_datetime=timezone.now() + timedelta(days=2),
        total_seats=3,
        available_seats=3,
        price_per_seat=Decimal("350.00"),
        vehicle_details="Honda City MH12AB1234",
    )
    data.update(overrides)
    return Ride.objects.create(**data)


def make_booking(passenger, ride, seats=1, state="pending"):
    return Booking.objects.create(
        passenger=passenger,
        ride=ride,
        seats_requested=seats,
        total_price=ride.price_per_seat * seats,
        booking_status=state,
    )


def payload(**overrides):
    data = {
        "source": "Pune",
        "destination": "Mumbai",
        "departure_datetime": (timezone.now() + timedelta(days=3)).isoformat(),
        "total_seats": 3,
        "price_per_seat": "400.00",
        "vehicle_details": "Maruti Swift MH14XY9999",
        "description": "Non-smoking ride",
    }
    data.update(overrides)
    return data


class PublishRideTests(APITestCase):
    def setUp(self):
        self.driver = make_user("driver@example.com", "Driver")

    def test_publish_requires_login(self):
        res = self.client.post(LIST, payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_publish_success_sets_driver_and_free_seats(self):
        self.client.force_authenticate(self.driver)
        res = self.client.post(LIST, payload(), format="json")
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        ride = Ride.objects.get(pk=res.data["id"])
        self.assertEqual(ride.driver, self.driver)
        self.assertEqual(ride.available_seats, 3)
        self.assertEqual(ride.status, Ride.Status.SCHEDULED)

    def test_client_cannot_set_protected_fields(self):
        self.client.force_authenticate(self.driver)
        other = make_user("other@example.com")
        res = self.client.post(
            LIST,
            payload(available_seats=1, status="completed", driver=other.id),
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        ride = Ride.objects.get(pk=res.data["id"])
        self.assertEqual(ride.available_seats, 3)
        self.assertEqual(ride.status, Ride.Status.SCHEDULED)
        self.assertEqual(ride.driver, self.driver)

    def test_past_departure_rejected(self):
        self.client.force_authenticate(self.driver)
        past = (timezone.now() - timedelta(hours=1)).isoformat()
        res = self.client.post(LIST, payload(departure_datetime=past), format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("departure_datetime", res.data)

    def test_same_source_and_destination_rejected(self):
        self.client.force_authenticate(self.driver)
        res = self.client.post(LIST, payload(source="Pune", destination=" pune "), format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("destination", res.data)

    def test_invalid_seat_counts_rejected(self):
        self.client.force_authenticate(self.driver)
        for seats in (0, 9):
            res = self.client.post(LIST, payload(total_seats=seats), format="json")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("total_seats", res.data)

    def test_non_positive_price_rejected(self):
        self.client.force_authenticate(self.driver)
        for price in ("0", "-50"):
            res = self.client.post(LIST, payload(price_per_seat=price), format="json")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("price_per_seat", res.data)

    def test_missing_fields_rejected(self):
        self.client.force_authenticate(self.driver)
        res = self.client.post(LIST, {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        for field in ("source", "destination", "departure_datetime", "total_seats", "price_per_seat"):
            self.assertIn(field, res.data)


class SearchRideTests(APITestCase):
    def setUp(self):
        self.driver = make_user("driver@example.com", "Driver")
        self.pune_mumbai = make_ride(self.driver)
        self.pune_goa = make_ride(
            self.driver, destination="Goa", price_per_seat=Decimal("900.00"),
            departure_datetime=timezone.now() + timedelta(days=5),
        )
        self.delhi_jaipur = make_ride(
            self.driver, source="Delhi", destination="Jaipur", price_per_seat=Decimal("500.00"),
        )

    def test_search_is_public_and_paginated(self):
        res = self.client.get(LIST)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 3)
        self.assertIn("results", res.data)

    def test_stale_token_does_not_break_public_search(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not.a.real.token")
        self.assertEqual(self.client.get(LIST).status_code, status.HTTP_200_OK)

    def test_filter_by_source_partial_and_case_insensitive(self):
        res = self.client.get(LIST, {"source": "pun"})
        self.assertEqual(res.data["count"], 2)

    def test_filter_by_source_and_destination(self):
        res = self.client.get(LIST, {"source": "pune", "destination": "mumbai"})
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["id"], self.pune_mumbai.id)

    def test_filter_by_date(self):
        day = timezone.localtime(self.pune_goa.departure_datetime).date().isoformat()
        res = self.client.get(LIST, {"date": day})
        self.assertEqual(res.data["count"], 1)
        self.assertEqual(res.data["results"][0]["id"], self.pune_goa.id)

    def test_filter_by_price_and_seats(self):
        res = self.client.get(LIST, {"max_price": "500"})
        self.assertEqual(res.data["count"], 2)
        res = self.client.get(LIST, {"min_price": "600"})
        self.assertEqual(res.data["count"], 1)
        self.pune_mumbai.available_seats = 1
        self.pune_mumbai.save()
        res = self.client.get(LIST, {"seats": 2})
        self.assertEqual(res.data["count"], 2)

    def test_ordering_by_price(self):
        res = self.client.get(LIST, {"ordering": "-price_per_seat"})
        prices = [Decimal(r["price_per_seat"]) for r in res.data["results"]]
        self.assertEqual(prices, sorted(prices, reverse=True))

    def test_search_hides_past_and_cancelled_rides(self):
        make_ride(self.driver, departure_datetime=timezone.now() - timedelta(days=1))
        make_ride(self.driver, status=Ride.Status.CANCELLED)
        self.assertEqual(self.client.get(LIST).data["count"], 3)

    def test_detail_is_public_and_hides_driver_phone(self):
        res = self.client.get(detail(self.pune_mumbai.id))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertNotIn("phone_number", res.data["driver"])
        self.assertNotIn("email", res.data["driver"])
        self.assertIn("rating", res.data["driver"])

    def test_detail_not_found(self):
        self.assertEqual(self.client.get(detail(99999)).status_code, status.HTTP_404_NOT_FOUND)


class ManageRideTests(APITestCase):
    def setUp(self):
        self.driver = make_user("driver@example.com", "Driver")
        self.other = make_user("other@example.com", "Other")
        self.p1 = make_user("p1@example.com", "Passenger One")
        self.p2 = make_user("p2@example.com", "Passenger Two")
        self.ride = make_ride(self.driver)

    # --------------------------------------------------------------- editing
    def test_only_driver_can_edit(self):
        self.client.force_authenticate(self.other)
        res = self.client.patch(detail(self.ride.id), {"price_per_seat": "100"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.driver)
        res = self.client.patch(detail(self.ride.id), {"price_per_seat": "100"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.price_per_seat, Decimal("100.00"))

    def test_edit_requires_login(self):
        res = self.client.patch(detail(self.ride.id), {"price_per_seat": "100"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cannot_reduce_total_below_confirmed_seats(self):
        self.ride.available_seats = 1
        self.ride.save()
        make_booking(self.p1, self.ride, seats=2, state="confirmed")
        self.client.force_authenticate(self.driver)
        res = self.client.patch(detail(self.ride.id), {"total_seats": 1}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("total_seats", res.data)

    def test_increasing_total_recalculates_available(self):
        self.ride.available_seats = 1
        self.ride.save()
        make_booking(self.p1, self.ride, seats=2, state="confirmed")
        self.client.force_authenticate(self.driver)
        res = self.client.patch(detail(self.ride.id), {"total_seats": 5}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.total_seats, 5)
        self.assertEqual(self.ride.available_seats, 3)

    def test_cannot_edit_cancelled_ride(self):
        self.ride.status = Ride.Status.CANCELLED
        self.ride.save()
        self.client.force_authenticate(self.driver)
        res = self.client.patch(detail(self.ride.id), {"price_per_seat": "100"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_not_allowed(self):
        self.client.force_authenticate(self.driver)
        res = self.client.delete(detail(self.ride.id))
        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # ---------------------------------------------------------------- cancel
    def test_cancel_by_driver_cancels_active_bookings(self):
        self.ride.available_seats = 2
        self.ride.save()
        confirmed = make_booking(self.p1, self.ride, seats=1, state="confirmed")
        pending = make_booking(self.p2, self.ride, seats=1, state="pending")
        self.client.force_authenticate(self.driver)
        res = self.client.post(f"{detail(self.ride.id)}cancel/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.ride.refresh_from_db()
        confirmed.refresh_from_db()
        pending.refresh_from_db()
        self.assertEqual(self.ride.status, Ride.Status.CANCELLED)
        self.assertEqual(self.ride.available_seats, self.ride.total_seats)
        self.assertEqual(confirmed.booking_status, Booking.Status.CANCELLED)
        self.assertEqual(pending.booking_status, Booking.Status.CANCELLED)

    def test_cancel_by_non_driver_forbidden(self):
        self.client.force_authenticate(self.other)
        res = self.client.post(f"{detail(self.ride.id)}cancel/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.ride.refresh_from_db()
        self.assertEqual(self.ride.status, Ride.Status.SCHEDULED)

    def test_cancel_twice_rejected(self):
        self.client.force_authenticate(self.driver)
        self.client.post(f"{detail(self.ride.id)}cancel/")
        res = self.client.post(f"{detail(self.ride.id)}cancel/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # -------------------------------------------------------------- complete
    def test_complete_before_departure_rejected(self):
        self.client.force_authenticate(self.driver)
        res = self.client.post(f"{detail(self.ride.id)}complete/")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_complete_after_departure_succeeds(self):
        self.ride.departure_datetime = timezone.now() - timedelta(hours=3)
        self.ride.save()
        confirmed = make_booking(self.p1, self.ride, state="confirmed")
        pending = make_booking(self.p2, self.ride, state="pending")
        self.client.force_authenticate(self.driver)
        res = self.client.post(f"{detail(self.ride.id)}complete/")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.ride.refresh_from_db()
        confirmed.refresh_from_db()
        pending.refresh_from_db()
        self.assertEqual(self.ride.status, Ride.Status.COMPLETED)
        self.assertEqual(confirmed.booking_status, Booking.Status.CONFIRMED)
        self.assertEqual(pending.booking_status, Booking.Status.CANCELLED)

    def test_complete_by_non_driver_forbidden(self):
        self.client.force_authenticate(self.other)
        res = self.client.post(f"{detail(self.ride.id)}complete/")
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    # ------------------------------------------------------------------ mine
    def test_mine_requires_login(self):
        self.assertEqual(self.client.get(MINE).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_mine_lists_only_own_rides_including_cancelled(self):
        make_ride(self.driver, status=Ride.Status.CANCELLED)
        make_ride(self.other)
        self.client.force_authenticate(self.driver)
        res = self.client.get(MINE)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 2)
        for item in res.data["results"]:
            self.assertEqual(item["driver"]["id"], self.driver.id)
