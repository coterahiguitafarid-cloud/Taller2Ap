import unittest
from datetime import datetime, timezone

from bson import ObjectId
from pydantic import ValidationError

from app.main import app
from app.models import UserCreate, UserRole, UserUpdate
from app.routers.users import serialize_user, user_document


class UserModelTests(unittest.TestCase):
    def test_email_is_normalized_to_lowercase(self) -> None:
        user = UserCreate(name="Farid", email="  Farid@Example.COM  ")
        self.assertEqual(user.email, "farid@example.com")

    def test_new_users_default_to_customer_role(self) -> None:
        user = UserCreate(name="Farid", email="farid@example.com")
        self.assertEqual(user.role, UserRole.customer)

    def test_update_requires_at_least_one_field(self) -> None:
        with self.assertRaises(ValidationError):
            UserUpdate()

    def test_user_document_stores_role_as_string(self) -> None:
        document = user_document(
            UserCreate(
                name="Farid",
                email="farid@example.com",
                role=UserRole.administrator,
            )
        )
        self.assertEqual(document["role"], "administrador")
        self.assertEqual(document["email"], "farid@example.com")
        self.assertIsInstance(document["created_at"], datetime)

    def test_serialize_user_returns_a_complete_user(self) -> None:
        user = serialize_user(
            {
                "_id": ObjectId("64b000000000000000000002"),
                "name": "Farid",
                "email": "farid@example.com",
                "role": "administrador",
                "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
            }
        )

        self.assertEqual(user.id, "64b000000000000000000002")
        self.assertEqual(user.role, UserRole.administrator)
        self.assertEqual(user.email, "farid@example.com")


class UserRouteTests(unittest.TestCase):
    def test_user_crud_routes_are_registered(self) -> None:
        paths = app.openapi()["paths"]
        expected = {
            ("/api/users", "get"),
            ("/api/users", "post"),
            ("/api/users/{user_id}", "get"),
            ("/api/users/{user_id}", "put"),
            ("/api/users/{user_id}", "delete"),
        }
        for path, method in expected:
            self.assertIn(path, paths)
            self.assertIn(method, paths[path])


if __name__ == "__main__":
    unittest.main()
