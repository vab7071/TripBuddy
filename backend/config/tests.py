from rest_framework import status
from rest_framework.test import APITestCase

from rides.tests import make_user

STATS = "/api/stats/"


class StatsTests(APITestCase):
    def test_requires_login(self):
        self.assertEqual(self.client.get(STATS).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_normal_user_forbidden(self):
        self.client.force_authenticate(make_user("user@example.com"))
        self.assertEqual(self.client.get(STATS).status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_sees_statistics(self):
        staff = make_user("staff@example.com")
        staff.is_staff = True
        staff.save()
        self.client.force_authenticate(staff)
        res = self.client.get(STATS)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        for key in ("users", "rides", "bookings", "confirmed_booking_value", "reviews", "average_rating"):
            self.assertIn(key, res.data)
