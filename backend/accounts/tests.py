from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser


class AuthTests(APITestCase):
    def test_register_always_creates_client(self):
        r = self.client.post(
            "/api/accounts/register/",
            {"email": "a@b.com", "password": "S3cret-pass", "user_type": "admin"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        user = CustomUser.objects.get(email="a@b.com")
        self.assertEqual(user.user_type, "client")
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password("S3cret-pass"))

    def test_login_invalid_credentials(self):
        r = self.client.post(
            "/api/accounts/login/", {"email": "x@y.com", "password": "nope"}, format="json"
        )
        self.assertEqual(r.status_code, status.HTTP_400_BAD_REQUEST)

    def test_jwt_flow(self):
        CustomUser.objects.create_user("j@w.t", "S3cret-pass", user_type="client")
        r = self.client.post(
            "/api/token/", {"email": "j@w.t", "password": "S3cret-pass"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)
