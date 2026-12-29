"""Tests for the Google ID-token authentication feature.

Run with:  .\\.venv\\Scripts\\python.exe -m unittest test_google_auth -v
or:        .\\.venv\\Scripts\\python.exe -m unittest discover -v
"""

import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TEST_DIR = tempfile.mkdtemp(prefix="cognitara_google_tests_")
TEST_DB = os.path.join(TEST_DIR, "cognitara_test.db")
os.environ["COGNITARA_DB"] = TEST_DB

import db  # noqa: E402
import engine  # noqa: E402
import app as app_module  # noqa: E402
import google_auth  # noqa: E402


VALID_CLAIMS = {
    "sub": "google-sub-123",
    "email": "grace@example.com",
    "email_verified": True,
    "name": "Grace Hopper",
    "picture": "https://example.com/grace.png",
    "aud": "test-client-id",
    "iss": "https://accounts.google.com",
}


class CognitaraTestCase(unittest.TestCase):
    def setUp(self):
        os.environ["COGNITARA_ENV"] = "development"
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)
        db.DB_PATH = TEST_DB
        app_module.DB_PATH = TEST_DB
        db.initialize_database()
        # Reset the in-memory auth rate limiter between tests.
        app_module._google_auth_attempts.clear()
        self.client = app_module.app.test_client()

    # -- helpers -----------------------------------------------------------

    def sign_in_with_google(self, claims=None):
        """POST /api/auth/google with a patched verifier."""
        if claims is None:
            claims = VALID_CLAIMS
        with mock.patch("google_auth.verify_google_id_token", return_value=claims):
            return self.client.post("/api/auth/google", json={"id_token": "fake.token"})

    def enable_csrf(self):
        app_module.app.config["CSRF_ENABLED"] = True
        app_module.app.config["CSRF_FORCE_IN_TESTS"] = True

    def disable_csrf(self):
        app_module.app.config["CSRF_ENABLED"] = True
        app_module.app.config["CSRF_FORCE_IN_TESTS"] = False


class TestGoogleTokenVerification(CognitaraTestCase):
    """Unit tests for google_auth.verify_google_id_token (injected verifier)."""

    def _verify(self, claims):
        def fake(token, audience=None, issuer=None):
            if audience != "test-client-id":
                raise ValueError("wrong audience")
            if issuer != "https://accounts.google.com":
                raise ValueError("wrong issuer")
            return claims
        return google_auth.verify_google_id_token(
            "fake.token", verify_func=fake, audience="test-client-id"
        )

    def test_valid_claims_accepted(self):
        result = self._verify(dict(VALID_CLAIMS))
        self.assertEqual(result["sub"], "google-sub-123")
        self.assertTrue(result["email_verified"])

    def test_missing_required_claims(self):
        with self.assertRaises(google_auth.GoogleAuthError):
            self._verify({"sub": "x"})
        with self.assertRaises(google_auth.GoogleAuthError):
            self._verify({"sub": "x", "email": "a@b.c"})

    def test_unverified_email_rejected(self):
        claims = dict(VALID_CLAIMS)
        claims["email_verified"] = False
        with self.assertRaises(google_auth.GoogleAuthError):
            self._verify(claims)

    def test_verifier_exception_is_wrapped(self):
        def fake(token, audience=None, issuer=None):
            raise ValueError("expired")
        with self.assertRaises(google_auth.GoogleAuthError):
            google_auth.verify_google_id_token(
                "tok", verify_func=fake, audience="test-client-id"
            )

    def test_blank_token_rejected(self):
        with self.assertRaises(google_auth.GoogleAuthError):
            google_auth.verify_google_id_token("   ")

    def test_missing_client_id_config(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GOOGLE_CLIENT_ID", None)
            with self.assertRaises(google_auth.GoogleAuthConfigError):
                google_auth.verify_google_id_token(
                    "tok", verify_func=lambda *a, **k: {}, audience=None
                )


class TestGoogleAuthEndpoints(CognitaraTestCase):
    # ---- valid token / new student registration ---------------------------

    def test_valid_google_identity_creates_student_and_session(self):
        response = self.sign_in_with_google()
        self.assertEqual(response.status_code, 200, response.get_json())
        body = response.get_json()
        self.assertTrue(body["authenticated"])
        self.assertEqual(body["student"], "Grace Hopper")
        self.assertEqual(body["email"], "grace@example.com")
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        me_body = me.get_json()
        self.assertTrue(me_body["authenticated"])
        self.assertEqual(me_body["student"], "Grace Hopper")
        self.assertEqual(me_body["email"], "grace@example.com")
        row = db.fetch_student_by_name("Grace Hopper")
        self.assertIsNotNone(row)
        self.assertEqual(row["google_sub"], "google-sub-123")
        self.assertEqual(row["google_email"], "grace@example.com")
        self.assertEqual(row["google_picture"], "https://example.com/grace.png")
        progress = self.client.get("/api/progress?topic=arrays").get_json()
        self.assertEqual(progress["student"], "Grace Hopper")

    def test_duplicate_google_login_is_idempotent(self):
        self.sign_in_with_google()
        second = self.sign_in_with_google()
        self.assertEqual(second.status_code, 200, second.get_json())
        self.assertEqual(second.get_json()["student"], "Grace Hopper")
        # Only one student row for this Google subject.
        rows = db.fetch_students()
        self.assertEqual(len(rows), 1)
        self.assertIsNotNone(db.fetch_student_by_google_sub("google-sub-123"))

    def test_existing_google_student_login_returns_same_account(self):
        self.sign_in_with_google()
        other_claims = dict(VALID_CLAIMS, name="Grace H.", picture=None)
        response = self.sign_in_with_google(other_claims)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["student"], "Grace Hopper")
        self.assertIsNotNone(db.fetch_student_by_google_sub("google-sub-123"))
        rows = db.fetch_students()
        self.assertEqual(len(rows), 1)

    def test_invalid_token_rejected_401(self):
        with mock.patch(
            "google_auth.verify_google_id_token",
            side_effect=google_auth.GoogleAuthError("bad"),
        ):
            response = self.client.post("/api/auth/google", json={"id_token": "fake.token"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"], "Invalid Google ID token.")

    def test_missing_id_token_rejected_400(self):
        response = self.client.post("/api/auth/google", json={})
        self.assertEqual(response.status_code, 400)
        response = self.client.post("/api/auth/google", json={"id_token": 123})
        self.assertEqual(response.status_code, 400)

    def test_unexpected_field_rejected(self):
        response = self.client.post(
            "/api/auth/google", json={"id_token": "x", "student": "y"}
        )
        self.assertEqual(response.status_code, 400)

    def test_missing_google_client_id_config_gives_503(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GOOGLE_CLIENT_ID", None)
            with mock.patch(
                "google_auth.verify_google_id_token",
                side_effect=google_auth.GoogleAuthConfigError(
                    "GOOGLE_CLIENT_ID is not configured on the server."
                ),
            ):
                response = self.client.post(
                    "/api/auth/google", json={"id_token": "fake.token"}
                )
        self.assertEqual(response.status_code, 503)
        self.assertIn("GOOGLE_CLIENT_ID", response.get_json()["error"])

    # ---- session endpoints -------------------------------------------------

    def test_me_unauthenticated_401(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.get_json()["authenticated"])

    def test_me_after_google_sign_in(self):
        self.sign_in_with_google()
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body["authenticated"])
        self.assertEqual(body["student"], "Grace Hopper")

    def test_logout_clears_session(self):
        self.sign_in_with_google()
        response = self.client.post("/api/auth/logout")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["logged_out"])
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 401)

    def test_logout_requires_csrf_when_csrf_enabled(self):
        self.enable_csrf()
        try:
            response = self.client.post("/api/auth/logout")
            self.assertEqual(response.status_code, 403)
        finally:
            self.disable_csrf()

    def test_auth_google_csrf_missing_token_rejected(self):
        self.enable_csrf()
        try:
            response = self.client.post(
                "/api/auth/google", json={"id_token": "x"}
            )
            self.assertEqual(response.status_code, 403)
        finally:
            self.disable_csrf()

    def test_auth_google_csrf_valid_token_accepted(self):
        self.enable_csrf()
        try:
            token_resp = self.client.get("/api/csrf-token")
            token = token_resp.get_json()["csrf_token"]
            with mock.patch(
                "google_auth.verify_google_id_token", return_value=VALID_CLAIMS
            ):
                response = self.client.post(
                    "/api/auth/google",
                    json={"id_token": "fake.token"},
                    headers={"X-CSRF-Token": token},
                )
            self.assertEqual(response.status_code, 200, response.get_json())
            self.assertTrue(response.get_json()["authenticated"])
        finally:
            self.disable_csrf()

    # ---- rate limiting ------------------------------------------------------

    def test_google_auth_rate_limited(self):
        app_module._GOOGLE_AUTH_RATE_LIMIT = 1
        app_module._GOOGLE_AUTH_RATE_WINDOW = 60.0
        try:
            with mock.patch(
                "google_auth.verify_google_id_token", return_value=VALID_CLAIMS
            ):
                first = self.client.post(
                    "/api/auth/google", json={"id_token": "fake.token"}
                )
                second = self.client.post(
                    "/api/auth/google", json={"id_token": "fake.token"}
                )
            self.assertEqual(first.status_code, 200, first.get_json())
            self.assertEqual(second.status_code, 429)
        finally:
            app_module._GOOGLE_AUTH_RATE_LIMIT = int(
                os.environ.get("COGNITARA_GOOGLE_AUTH_RATE_LIMIT", "10")
            )
            app_module._GOOGLE_AUTH_RATE_WINDOW = float(
                os.environ.get("COGNITARA_GOOGLE_AUTH_RATE_WINDOW", "60")
            )

    # ---- identity safety ----------------------------------------------------

    def test_request_student_param_never_overrides_google_session(self):
        self.sign_in_with_google()
        progress = self.client.get("/api/progress?topic=arrays&student=SomeoneElse").get_json()
        self.assertEqual(progress["student"], "Grace Hopper")
        me = self.client.get("/api/auth/me?student=SomeoneElse")
        self.assertEqual(me.get_json()["student"], "Grace Hopper")

    def test_existing_name_student_not_merged_with_google_account(self):
        self.client.post("/api/student", json={"student": "Grace Hopper"})
        response = self.sign_in_with_google()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["student"], "Grace Hopper (2)")
        rows = db.fetch_students()
        self.assertEqual(len(rows), 2)
        self.assertIsNotNone(db.fetch_student_by_google_sub("google-sub-123"))

    def test_student_a_cannot_access_student_b_data(self):
        self.sign_in_with_google()
        a = self.client.get("/api/progress?topic=arrays").get_json()
        self.assertEqual(a["student"], "Grace Hopper")
        other = dict(VALID_CLAIMS, sub="google-sub-456", email="bob@example.com", name="Bob Marley")
        self.sign_in_with_google(other)
        b = self.client.get("/api/progress?topic=arrays").get_json()
        self.assertEqual(b["student"], "Bob Marley")
        # A fresh session (fresh client) sees only A's data.
        client2 = app_module.app.test_client()
        with mock.patch("google_auth.verify_google_id_token", return_value=VALID_CLAIMS):
            resp = client2.post("/api/auth/google", json={"id_token": "t"})
        self.assertEqual(resp.status_code, 200)
        a2 = client2.get("/api/progress?topic=arrays").get_json()
        self.assertEqual(a2["student"], "Grace Hopper")

    def test_existing_learning_functionality_works_after_google_sign_in(self):
        self.sign_in_with_google()
        answers = [
            {"id": q["id"], "answer": q["answer"]}
            for q in engine.question_bank("diagnostic", "recursion")
        ]
        response = self.client.post("/api/submit", json={
            "stage": "diagnostic", "topic": "recursion", "answers": answers,
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()
        self.assertEqual(data["student"], "Grace Hopper")
        self.assertEqual(data["score"], data["total"])


class TestGoogleAuthDatabase(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(
            tempfile.mkdtemp(prefix="cognitara_google_db_"), "t.db"
        )
        db.DB_PATH = self.test_db
        db.initialize_database()

    def test_students_table_has_google_columns_and_unique_index(self):
        con = sqlite3.connect(self.test_db)
        cols = {row[1] for row in con.execute("PRAGMA table_info(students)")}
        self.assertIn("google_sub", cols)
        self.assertIn("google_email", cols)
        self.assertIn("google_picture", cols)
        self.assertIn("last_login", cols)
        indexes = [row[1] for row in con.execute("PRAGMA index_list(students)")]
        self.assertIn("idx_students_google_sub", indexes)
        con.close()

    def test_upsert_google_student_creates_then_reuses(self):
        name = db.upsert_google_student("sub-1", "a@b.c", "A One", "http://x/y.png")
        self.assertEqual(name, "A One")
        again = db.upsert_google_student("sub-1", "a@b.c", "A One", "http://x/y.png")
        self.assertEqual(again, "A One")
        rows = db.fetch_students()
        self.assertEqual(len(rows), 1)
        row = db.fetch_student_by_google_sub("sub-1")
        self.assertEqual(row["google_sub"], "sub-1")
        self.assertEqual(row["last_login"], row["created_at"])


if __name__ == "__main__":
    unittest.main()
