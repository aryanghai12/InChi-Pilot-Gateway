"""
Accounts and configuration fixes: user reactivation (ISSUE-010), CSRF error code (ISSUE-011),
schema access (ISSUE-015), no CORS (ISSUE-017), secure settings defaults (ISSUE-041) and
user-management audit atomicity (ISSUE-006).

All users are synthetic. No real secret is used: the settings tests pass throwaway values.
"""

import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.db import DatabaseError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent

BACKEND_DIR = Path(__file__).resolve().parents[3]


class AccountsFixBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="w6-admin@example.test",
            password="Synthetic-Pass-6!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=True,
        )
        self.analyst = User.objects.create_user(
            email="w6-analyst@example.test",
            password="Synthetic-Pass-5!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )

    def client_as(self, user=None, enforce_csrf=False):
        client = APIClient(enforce_csrf_checks=enforce_csrf)
        if user is not None:
            client.force_login(user)
        return client


class UserReactivationTests(AccountsFixBase):
    """ISSUE-010: an admin can reactivate a deactivated user; the change is audited."""

    def test_admin_reactivates_user_with_audit(self):
        self.analyst.is_active = False
        self.analyst.save()
        response = self.client_as(self.admin).post(
            f"/api/v1/auth/users/{self.analyst.pk}/activate/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.analyst.refresh_from_db()
        self.assertTrue(self.analyst.is_active)
        event = AuditEvent.objects.get(
            action="activate", object_id=str(self.analyst.pk)
        )
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.changes["is_active"], {"before": False, "after": True})

    def test_non_admin_cannot_reactivate(self):
        response = self.client_as(self.analyst).post(
            f"/api/v1/auth/users/{self.admin.pk}/activate/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_reactivation_rolls_back_if_audit_fails(self):
        # ISSUE-006 for user management.
        self.analyst.is_active = False
        self.analyst.save()
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            response = self.client_as(self.admin).post(
                f"/api/v1/auth/users/{self.analyst.pk}/activate/", {}, format="json"
            )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.analyst.refresh_from_db()
        self.assertFalse(self.analyst.is_active)


class CsrfErrorCodeTests(AccountsFixBase):
    """ISSUE-011: a signed-in unsafe request without the CSRF token returns csrf_failed."""

    def test_missing_token_returns_csrf_failed(self):
        client = self.client_as(self.analyst, enforce_csrf=True)
        response = client.post(
            "/api/v1/suppliers/",
            {"legal_name": "No Token", "country_of_registration": "IN"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.json()["code"], "csrf_failed")

    def test_valid_token_passes(self):
        client = self.client_as(self.analyst, enforce_csrf=True)
        token = client.get("/api/v1/auth/csrf/").cookies["csrftoken"].value
        response = client.post(
            "/api/v1/suppliers/",
            {"legal_name": "With Token", "country_of_registration": "IN"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )

    def test_role_denial_is_still_permission_denied(self):
        response = self.client_as(self.analyst).get("/api/v1/auth/users/")
        self.assertEqual(response.json()["code"], "permission_denied")


class SchemaAccessTests(AccountsFixBase):
    """ISSUE-015: the live OpenAPI schema and Swagger UI need a signed-in session."""

    def test_anonymous_denied(self):
        for url in ("/api/schema/", "/api/docs/"):
            with self.subTest(url=url):
                self.assertEqual(
                    APIClient().get(url).status_code, status.HTTP_401_UNAUTHORIZED
                )

    def test_signed_in_user_allowed(self):
        client = self.client_as(self.analyst)
        for url in ("/api/schema/", "/api/docs/"):
            with self.subTest(url=url):
                self.assertEqual(client.get(url).status_code, status.HTTP_200_OK)


class NoCorsTests(AccountsFixBase):
    """ISSUE-017: single-origin design (TD-09); no CORS app, middleware or headers."""

    def test_cors_removed(self):
        self.assertNotIn("corsheaders", settings.INSTALLED_APPS)
        self.assertFalse(any("cors" in m.lower() for m in settings.MIDDLEWARE))
        response = APIClient().get(
            "/api/v1/health/", HTTP_ORIGIN="http://localhost:3000"
        )
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)
        self.assertNotIn("Access-Control-Allow-Credentials", response.headers)


class SecureSettingsDefaultsTests(TestCase):
    """ISSUE-041: no fallback secret, DEBUG off by default, SQLite only on request."""

    def load_settings(self, **env):
        # A child process imports config.settings with controlled variables. Variables set to ""
        # are present-but-empty, so python-dotenv does not fill them from a local backend/.env.
        child_env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("SECRET_KEY", "DEBUG", "DATABASE_URL", "USE_SQLITE")
        }
        child_env.update(
            {"SECRET_KEY": "", "DEBUG": "", "DATABASE_URL": "", "USE_SQLITE": ""}
        )
        child_env.update(env)
        code = "import config.settings as s; print(s.DEBUG, s.DATABASES['default']['ENGINE'])"
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=BACKEND_DIR,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def test_missing_secret_key_refuses_to_start(self):
        result = self.load_settings(USE_SQLITE="True")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ImproperlyConfigured", result.stderr)
        self.assertIn("SECRET_KEY is not set", result.stderr)

    def test_missing_database_refuses_to_start(self):
        result = self.load_settings(SECRET_KEY="throwaway-test-value-not-a-secret")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DATABASE_URL is not set", result.stderr)

    def test_debug_defaults_off_and_sqlite_is_opt_in(self):
        result = self.load_settings(
            SECRET_KEY="throwaway-test-value-not-a-secret", USE_SQLITE="True"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(), ["False", "django.db.backends.sqlite3"])

    def test_database_url_selects_postgresql(self):
        result = self.load_settings(
            SECRET_KEY="throwaway-test-value-not-a-secret",
            DATABASE_URL="postgresql://user:pw@localhost:5432/db",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.split(), ["False", "django.db.backends.postgresql"]
        )
