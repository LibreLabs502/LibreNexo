from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()


class RegisterTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.data = {
            "username": "usuario_prueba", "email": "persona@example.com", "full_name": "Persona de prueba",
            "password": "Nube!73-Rio-Verde", "confirm_password": "Nube!73-Rio-Verde",
        }

    def test_register_hashes_password_and_allows_login(self):
        response = self.client.post(reverse("register"), self.data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(username=self.data["username"])
        self.assertTrue(user.check_password(self.data["password"]))
        self.assertNotEqual(user.password, self.data["password"])
        self.assertNotIn("password", response.data)
        self.assertNotIn("confirm_password", response.data)
        response = self.client.post(reverse("login"), {
            "username": self.data["username"], "password": self.data["password"],
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data)

    def test_mismatch_and_weak_password_do_not_create_users(self):
        response = self.client.post(reverse("register"), {**self.data, "confirm_password": "otra"}, format="json")
        self.assertEqual(response.status_code, 400)
        response = self.client.post(reverse("register"), {
            **self.data, "password": "12345678", "confirm_password": "12345678",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_duplicate_username_is_rejected(self):
        self.client.post(reverse("register"), self.data, format="json")
        self.assertEqual(self.client.post(reverse("register"), self.data, format="json").status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_public_registration_cannot_grant_privileges(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer expired-token")
        response = self.client.post(reverse("register"), {
            **self.data, "is_superuser": True, "is_staff": True,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(username=self.data["username"])
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
