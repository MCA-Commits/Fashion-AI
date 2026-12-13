import os
import unittest

from werkzeug.security import generate_password_hash

os.environ.setdefault("FLASK_SECRET_KEY", "unit-test-secret")
import app as backend


class FakeUsersCollection:
    def __init__(self, users):
        self.users = users

    def find_one(self, query, projection=None):
        for user in self.users:
            if user["email"] == query.get("email"):
                return {
                    key: value
                    for key, value in user.items()
                    if not projection or key != "_id"
                }
        return None


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.user = {
            "name": "Demo User 1",
            "email": "demo1@example.test",
            "password_hash": generate_password_hash("test-password-123"),
        }
        self.original_collection = backend.users_collection
        backend.users_collection = FakeUsersCollection([self.user])
        backend.app.config.update(TESTING=True, SECRET_KEY="unit-test-secret")
        self.client = backend.app.test_client()

    def tearDown(self):
        backend.users_collection = self.original_collection

    def test_login_returns_safe_profile_and_session(self):
        response = self.client.post(
            "/api/auth/login",
            json={"email": "DEMO1@example.test", "password": "test-password-123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["user"],
            {"name": "Demo User 1", "email": "demo1@example.test"},
        )
        self.assertNotIn("password_hash", response.get_json())
        self.assertTrue(response.headers.get("Set-Cookie", "").startswith("session="))

        session_response = self.client.get("/api/auth/session")
        self.assertEqual(session_response.status_code, 200)
        self.assertEqual(session_response.get_json()["user"]["email"], "demo1@example.test")

    def test_invalid_password_is_rejected(self):
        response = self.client.post(
            "/api/auth/login",
            json={"email": "demo1@example.test", "password": "incorrect"},
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"], "Invalid email or password")

    def test_missing_login_fields_are_rejected(self):
        response = self.client.post("/api/auth/login", json={"email": "demo1@example.test"})
        self.assertEqual(response.status_code, 400)

    def test_frontend_origin_can_use_session_credentials(self):
        response = self.client.options(
            "/api/auth/login",
            headers={
                "Origin": "http://127.0.0.1:5500",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://127.0.0.1:5500",
        )
        self.assertEqual(response.headers.get("Access-Control-Allow-Credentials"), "true")

    def test_logout_clears_session(self):
        self.client.post(
            "/api/auth/login",
            json={"email": "demo1@example.test", "password": "test-password-123"},
        )
        response = self.client.post("/api/auth/logout")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/session").status_code, 401)


if __name__ == "__main__":
    unittest.main()
