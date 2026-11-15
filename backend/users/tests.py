from rest_framework import status
from rest_framework.test import APITestCase

from .models import User

REGISTER = "/api/auth/register/"
LOGIN = "/api/auth/login/"
REFRESH = "/api/auth/refresh/"
LOGOUT = "/api/auth/logout/"
ME = "/api/users/me/"
CHANGE_PW = "/api/users/me/change-password/"

PASSWORD = "StrongPass#2026"


class AuthTests(APITestCase):
    def setUp(self):
        self.payload = {
            "full_name": "Test Passenger",
            "email": "Test@Example.com",
            "phone_number": "9876543210",
            "password": PASSWORD,
            "password_confirm": PASSWORD,
        }

    def register(self, **overrides):
        return self.client.post(REGISTER, {**self.payload, **overrides}, format="json")

    def login(self, email="test@example.com", password=PASSWORD):
        return self.client.post(LOGIN, {"email": email, "password": password}, format="json")

    def authenticate(self):
        tokens = self.register().data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return tokens

    # ---------------------------------------------------------- registration
    def test_register_success_returns_tokens_and_hashes_password(self):
        res = self.register()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertNotIn("password", res.data["user"])
        user = User.objects.get(email="test@example.com")  # stored lowercase
        self.assertNotEqual(user.password, PASSWORD)       # stored hashed
        self.assertTrue(user.check_password(PASSWORD))

    def test_register_duplicate_email_rejected_case_insensitive(self):
        self.register()
        res = self.register(email="TEST@example.com")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res.data)

    def test_register_password_mismatch(self):
        res = self.register(password_confirm="Different#123")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", res.data)

    def test_register_weak_password_rejected(self):
        res = self.register(password="12345678", password_confirm="12345678")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data)

    def test_register_invalid_phone_rejected(self):
        res = self.register(phone_number="abc")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("phone_number", res.data)

    # ----------------------------------------------------------------- login
    def test_login_success(self):
        self.register()
        res = self.login(email="TEST@example.com")  # case-insensitive email
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.data)
        self.assertEqual(res.data["user"]["email"], "test@example.com")

    def test_login_wrong_password(self):
        self.register()
        res = self.login(password="WrongPass#999")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_unknown_email(self):
        res = self.login(email="nobody@example.com")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    # --------------------------------------------------------------- profile
    def test_profile_requires_authentication(self):
        self.assertEqual(self.client.get(ME).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_get_and_update(self):
        self.authenticate()
        res = self.client.get(ME)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        res = self.client.patch(ME, {"full_name": "New Name"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(User.objects.get(email="test@example.com").full_name, "New Name")

    def test_email_cannot_be_changed_via_profile(self):
        self.authenticate()
        self.client.patch(ME, {"email": "hacker@example.com"}, format="json")
        self.assertTrue(User.objects.filter(email="test@example.com").exists())
        self.assertFalse(User.objects.filter(email="hacker@example.com").exists())

    # ---------------------------------------------------------------- logout
    def test_logout_blacklists_refresh_token(self):
        tokens = self.authenticate()
        res = self.client.post(LOGOUT, {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        res = self.client.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_requires_refresh_token(self):
        self.authenticate()
        res = self.client.post(LOGOUT, {}, format="json")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    # ------------------------------------------------------- change password
    def test_change_password_success(self):
        self.authenticate()
        res = self.client.post(
            CHANGE_PW, {"old_password": PASSWORD, "new_password": "BrandNew#2026"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.client.credentials()  # remove auth header
        self.assertEqual(self.login(password="BrandNew#2026").status_code, status.HTTP_200_OK)
        self.assertEqual(self.login(password=PASSWORD).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_change_password_wrong_old_password(self):
        self.authenticate()
        res = self.client.post(
            CHANGE_PW, {"old_password": "Nope#12345", "new_password": "BrandNew#2026"}, format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
