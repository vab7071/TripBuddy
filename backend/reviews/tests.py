from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from bookings.models import Booking
from rides.models import Ride
from rides.tests import make_booking, make_ride, make_user

from .models import Review

LIST = "/api/reviews/"
MINE = "/api/reviews/mine/"
PENDING = "/api/reviews/pending/"


class ReviewBase(APITestCase):
    def setUp(self):
        self.driver = make_user("driver@example.com", "Driver")
        self.p1 = make_user("p1@example.com", "Passenger One")
        self.p2 = make_user("p2@example.com", "Passenger Two")
        self.pending_p = make_user("pending@example.com", "Pending Pass")
        self.stranger = make_user("stranger@example.com", "Stranger")

        self.ride = make_ride(
            self.driver,
            departure_datetime=timezone.now() - timedelta(days=1),
            status=Ride.Status.COMPLETED,
            available_seats=1,
        )
        make_booking(self.p1, self.ride, state="confirmed")
        make_booking(self.p2, self.ride, state="confirmed")
        make_booking(self.pending_p, self.ride, state="cancelled")

    def post(self, user, ride=None, target=None, rating=5, **extra):
        self.client.force_authenticate(user)
        data = {
            "ride": (ride or self.ride).id,
            "reviewed_user": (target or self.driver).id,
            "rating": rating,
            "comment": "Great trip",
        }
        data.update(extra)
        return self.client.post(LIST, data, format="json")


class CreateReviewTests(ReviewBase):
    def test_requires_login(self):
        res = self.client.post(LIST, {"ride": self.ride.id, "reviewed_user": self.driver.id, "rating": 5}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_passenger_reviews_driver(self):
        res = self.post(self.p1)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        review = Review.objects.get()
        self.assertEqual(review.reviewer, self.p1)
        self.assertEqual(review.reviewed_user, self.driver)
        self.assertEqual(review.rating, 5)

    def test_driver_reviews_confirmed_passenger(self):
        res = self.post(self.driver, target=self.p1, rating=4)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_cannot_review_before_ride_completed(self):
        self.ride.status = Ride.Status.SCHEDULED
        self.ride.save()
        res = self.post(self.p1)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Review.objects.count(), 0)

    def test_cannot_review_cancelled_ride(self):
        self.ride.status = Ride.Status.CANCELLED
        self.ride.save()
        self.assertEqual(self.post(self.p1).status_code, status.HTTP_400_BAD_REQUEST)

    def test_stranger_cannot_review(self):
        self.assertEqual(self.post(self.stranger).status_code, status.HTTP_403_FORBIDDEN)

    def test_unconfirmed_passenger_cannot_review(self):
        self.assertEqual(self.post(self.pending_p).status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_review_yourself(self):
        res = self.post(self.p1, target=self.p1)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_passenger_cannot_review_another_passenger(self):
        res = self.post(self.p1, target=self.p2)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_driver_cannot_review_non_participant(self):
        res = self.post(self.driver, target=self.stranger)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_driver_cannot_review_unconfirmed_passenger(self):
        res = self.post(self.driver, target=self.pending_p)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_review_rejected(self):
        self.assertEqual(self.post(self.p1).status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.post(self.p1).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Review.objects.count(), 1)

    def test_invalid_ratings_rejected(self):
        for rating in (0, 6, -1):
            res = self.post(self.p1, rating=rating)
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("rating", res.data)

    def test_unknown_ride_returns_404(self):
        self.client.force_authenticate(self.p1)
        res = self.client.post(LIST, {"ride": 99999, "reviewed_user": self.driver.id, "rating": 5}, format="json")
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_overlong_comment_rejected(self):
        res = self.post(self.p1, comment="x" * 1001)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("comment", res.data)

    def test_comment_is_optional(self):
        self.client.force_authenticate(self.p1)
        res = self.client.post(
            LIST, {"ride": self.ride.id, "reviewed_user": self.driver.id, "rating": 3}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)


class ReadReviewTests(ReviewBase):
    def setUp(self):
        super().setUp()
        self.post(self.p1, rating=5)
        self.post(self.p2, rating=3)
        self.post(self.driver, target=self.p1, rating=4)
        self.client.force_authenticate(None)

    def test_list_is_public(self):
        res = self.client.get(LIST)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["count"], 3)

    def test_stale_token_does_not_break_public_list(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not.a.real.token")
        self.assertEqual(self.client.get(LIST).status_code, status.HTTP_200_OK)

    def test_filter_by_reviewed_user(self):
        res = self.client.get(LIST, {"reviewed_user": self.driver.id})
        self.assertEqual(res.data["count"], 2)

    def test_reviews_do_not_expose_contact_details(self):
        res = self.client.get(LIST)
        person = res.data["results"][0]["reviewer"]
        self.assertNotIn("email", person)
        self.assertNotIn("phone_number", person)

    def test_mine_requires_login_and_lists_own(self):
        self.assertEqual(self.client.get(MINE).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.p1)
        self.assertEqual(self.client.get(MINE).data["count"], 1)

    def test_no_edit_or_delete(self):
        review = Review.objects.first()
        self.client.force_authenticate(self.p1)
        url = f"{LIST}{review.id}/"
        self.assertEqual(self.client.patch(url, {"rating": 1}, format="json").status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_driver_rating_average_appears_on_ride_api(self):
        # ratings received by the driver: 5 and 3 -> average 4.0
        ride = make_ride(self.driver)
        res = self.client.get(f"/api/rides/{ride.id}/")
        self.assertEqual(res.data["driver"]["rating"], {"average": 4.0, "count": 2})


class PendingReviewTests(ReviewBase):
    def test_pending_requires_login(self):
        self.assertEqual(self.client.get(PENDING).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_passenger_sees_driver_to_review(self):
        self.client.force_authenticate(self.p1)
        res = self.client.get(PENDING)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["reviewed_user"]["id"], self.driver.id)

    def test_driver_sees_each_confirmed_passenger(self):
        self.client.force_authenticate(self.driver)
        ids = {item["reviewed_user"]["id"] for item in self.client.get(PENDING).data}
        self.assertEqual(ids, {self.p1.id, self.p2.id})

    def test_reviewed_items_disappear_from_pending(self):
        self.post(self.p1)
        self.assertEqual(len(self.client.get(PENDING).data), 0)

    def test_unconfirmed_passenger_has_nothing_pending(self):
        self.client.force_authenticate(self.pending_p)
        self.assertEqual(len(self.client.get(PENDING).data), 0)
