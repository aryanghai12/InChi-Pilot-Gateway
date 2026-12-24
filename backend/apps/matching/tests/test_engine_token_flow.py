"""
TD-13 end to end: a run whose engine call is refused for its token becomes a Failed run (D-26).

POST /api/v1/matching/runs/ goes through the real Django client code (AIEngineClient.match)
with the real engine app in-process; only the transport is swapped for FastAPI's TestClient,
so the X-Engine-Token header can be set per case. All tokens and records are synthetic.
"""

import os
import unittest
from unittest import mock

from rest_framework import status

from apps.matching.integrations.ai_engine_client import AIEngineClient
from apps.matching.models import MatchRun
from apps.matching.services.matching_service import SAFE_FAILURE_MESSAGE
from apps.matching.tests.test_api import MatchRunApiBase

try:
    from fastapi.testclient import TestClient

    from ai_matching.core.constants import ENGINE_TOKEN_ENV, ENGINE_TOKEN_HEADER
    from ai_matching.main import app as engine_app

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False

REQUIRE_ENGINE_TESTS = os.environ.get("REQUIRE_ENGINE_TESTS") == "1"
# Synthetic values; "dummy" and "test-token" keep them on the gitleaks allowlist.
CONFIGURED = "dummy-configured-test-token"
WRONG = "dummy-wrong-test-token"


class _InProcessEngineClient(AIEngineClient):
    """AIEngineClient whose HTTP transport is the real engine app, sending the given token."""

    def __init__(self, token):
        super().__init__("http://engine.invalid", timeout_seconds=5)
        self.token = token

    def _request(self, method, path, body, correlation_id):
        headers = {ENGINE_TOKEN_HEADER: self.token} if self.token is not None else {}
        with TestClient(engine_app, raise_server_exceptions=False) as client:
            response = client.request(method, path, json=body, headers=headers)
        return response.status_code, response.json()


@unittest.skipUnless(
    ENGINE_AVAILABLE or REQUIRE_ENGINE_TESTS,
    "FastAPI engine dependencies not installed; set REQUIRE_ENGINE_TESTS=1 to fail instead.",
)
class EngineTokenRunTests(MatchRunApiBase):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {ENGINE_TOKEN_ENV: CONFIGURED})
        env.start()
        self.addCleanup(env.stop)

    def test_the_configured_token_completes_the_run(self):
        self.engine = _InProcessEngineClient(CONFIGURED)

        response = self.start()

        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        self.assertEqual(response.json()["status"], MatchRun.Status.COMPLETED)

    def test_a_refused_token_gives_a_failed_run_with_no_results(self):
        for token in (None, WRONG):
            with self.subTest(token="missing" if token is None else "wrong"):
                self.engine = _InProcessEngineClient(token)

                response = self.start()

                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                body = response.json()
                run = MatchRun.objects.get(pk=body["id"])
                self.assertEqual(run.status, MatchRun.Status.FAILED)
                self.assertFalse(run.results.exists())
                self.assertRegex(run.error_reference, r"^MER-[0-9A-F]{20}$")
                self.assertEqual(run.error_message, SAFE_FAILURE_MESSAGE)
                self.assertTrue(
                    self.run_events()
                    .filter(object_id=str(run.pk), outcome="failure")
                    .exists()
                )
                self.assertNotIn(CONFIGURED, response.content.decode())
                self.assertNotIn(WRONG, response.content.decode())
