from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationSecurityTests(APITestCase):
    def test_public_register_endpoint_is_blocked(self):
        payload = {
            "username": "nora",
            "email": "nora@example.com",
            "first_name": "Nora",
            "last_name": "Bennani",
            "password": "SecurePass123",
            "password_confirm": "SecurePass123",
            "role": User.Role.ADMIN,
        }

        response = self.client.post("/api/auth/register/", payload, format="json")

        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_admin_register_can_create_user_and_hash_password_securely(self):
        admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="SecurePass123",
            role=User.Role.ADMIN,
        )
        self.client.force_authenticate(user=admin)
        payload = {
            "username": "nora",
            "email": "nora@example.com",
            "first_name": "Nora",
            "last_name": "Bennani",
            "password": "SecurePass123",
            "password_confirm": "SecurePass123",
            "role": User.Role.ADMIN,
        }

        response = self.client.post("/api/auth/register/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="nora")
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertNotEqual(user.password, payload["password"])
        self.assertTrue(user.check_password(payload["password"]))
        self.assertIn(user.password.split("$", 1)[0], {"bcrypt_sha256", "pbkdf2_sha256", "pbkdf2_sha1"})

    def test_collaborator_cannot_access_user_management_api(self):
        collaborator = User.objects.create_user(
            username="collab",
            email="collab@example.com",
            password="SecurePass123",
            role=User.Role.COLLABORATOR,
        )
        self.client.force_authenticate(user=collaborator)

        response = self.client.get("/api/auth/users/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
