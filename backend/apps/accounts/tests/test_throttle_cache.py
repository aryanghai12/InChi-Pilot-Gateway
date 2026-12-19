"""
NEW-06 / TD-04 §3.4: the login throttle uses a shared DatabaseCache, so every Gunicorn worker
counts the same failed attempts (one 5/minute limit instead of 5 per worker).

A Django test runs in one process, so "another worker" is simulated with a brand-new cache
connection, and the attempt history is checked in the database table itself.

All users are synthetic.
"""

from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache, caches
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.throttling import FailedLoginRateThrottle

LOGIN = "/api/v1/auth/login/"
CACHE_TABLE = "django_cache"


class DatabaseCacheConfigTests(TestCase):
    def test_default_cache_is_the_shared_database_cache(self):
        default = settings.CACHES["default"]
        self.assertEqual(
            default["BACKEND"], "django.core.cache.backends.db.DatabaseCache"
        )
        self.assertEqual(default["LOCATION"], CACHE_TABLE)

    def test_cache_table_exists_and_createcachetable_is_idempotent(self):
        self.assertIn(CACHE_TABLE, connection.introspection.table_names())
        call_command("createcachetable", verbosity=0)  # already there: must not fail
        self.assertIn(CACHE_TABLE, connection.introspection.table_names())


class SharedLoginThrottleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email="throttle-analyst@example.test",
            password="Synthetic-Pass-9!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.bad = {
            "email": "throttle-analyst@example.test",
            "password": "Wrong-Password!",
        }

    def fail_login(self):
        return APIClient().post(LOGIN, self.bad, format="json")

    def cache_rows(self):
        with connection.cursor() as cursor:
            # A fixed literal query (no string building), so Bandit B608 does not apply.
            cursor.execute("SELECT cache_key FROM django_cache")
            return [row[0] for row in cursor.fetchall()]

    def test_failed_attempts_are_stored_in_the_database_table(self):
        with patch.object(FailedLoginRateThrottle, "timer", return_value=5000.0):
            self.assertEqual(self.fail_login().status_code, status.HTTP_400_BAD_REQUEST)
        rows = [key for key in self.cache_rows() if "throttle_login" in key]
        self.assertEqual(len(rows), 1, self.cache_rows())
        # The attempted email is hashed in the key, never stored raw (TD-04).
        self.assertNotIn("throttle-analyst@example.test", rows[0])

    def test_a_second_worker_sees_the_same_count_and_blocks_the_sixth_attempt(self):
        with patch.object(FailedLoginRateThrottle, "timer", return_value=6000.0):
            for attempt in range(5):
                self.assertEqual(
                    self.fail_login().status_code,
                    status.HTTP_400_BAD_REQUEST,
                    attempt + 1,
                )

            # "Another worker": a fresh cache connection with no in-process state of its own.
            other_worker_cache = caches.create_connection("default")
            [key] = [k for k in self.cache_rows() if "throttle_login" in k]
            history = other_worker_cache.get(key.split(":", 2)[-1])
            self.assertEqual(len(history), 5)

            with patch.object(FailedLoginRateThrottle, "cache", other_worker_cache):
                blocked = self.fail_login()
            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(blocked.json()["code"], "throttled")
