"""
Engine service token (TD-13; ISSUE-048, O-3).

POST /match is allowed only when the X-Engine-Token header equals MATCHING_INTERNAL_TOKEN,
compared in constant time. A missing or wrong header, or an engine with no token configured,
gets 401 with the standard error envelope and an error reference (D-26), and never a result.
GET /health stays open. Neither the expected nor the supplied token is ever returned or logged.

All tokens here are synthetic.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import os
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from ai_matching.api import dependencies
from ai_matching.core.config import configured_engine_token
from ai_matching.core.constants import ENGINE_TOKEN_ENV, ENGINE_TOKEN_HEADER
from ai_matching.main import app
from ai_matching.tests.factories import (
    TEST_ENGINE_TOKEN,
    engine_auth_headers,
    match_request_payload,
)

ENVELOPE_KEYS = {"code", "message", "field_errors", "correlation_id", "error_reference"}
# Synthetic values; "dummy" and "test-token" keep them on the gitleaks allowlist.
CONFIGURED = "dummy-configured-test-token"
WRONG = "dummy-wrong-test-token"


class EngineTokenTests(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, {ENGINE_TOKEN_ENV: CONFIGURED})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app, raise_server_exceptions=False)

    def post(self, headers=None, json=None):
        return self.client.post(
            "/match",
            json=match_request_payload() if json is None else json,
            headers=headers or {},
        )

    def assert_refused(self, response):
        self.assertEqual(response.status_code, 401, response.text)
        body = response.json()
        self.assertEqual(set(body), ENVELOPE_KEYS)
        self.assertEqual(body["code"], "engine_token_rejected")
        self.assertRegex(body["error_reference"], r"^MER-[0-9A-F]{20}$")
        self.assertNotIn("results", body)
        self.assertNotIn(CONFIGURED, response.text)
        self.assertNotIn(WRONG, response.text)

    def test_the_configured_token_is_accepted(self):
        response = self.post({ENGINE_TOKEN_HEADER: CONFIGURED})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["engine"], "deterministic_rules")

    def test_a_missing_token_is_refused(self):
        self.assert_refused(self.post())

    def test_a_wrong_token_is_refused(self):
        self.assert_refused(self.post({ENGINE_TOKEN_HEADER: WRONG}))

    def test_a_blank_token_is_refused(self):
        self.assert_refused(self.post({ENGINE_TOKEN_HEADER: ""}))

    def test_a_token_that_only_differs_in_case_is_refused(self):
        self.assert_refused(self.post({ENGINE_TOKEN_HEADER: CONFIGURED.upper()}))

    def test_an_engine_without_a_configured_token_refuses_every_call(self):
        """No default: an unset or blank MATCHING_INTERNAL_TOKEN never means 'accept anyone'."""
        for value in (None, "", "   "):
            with self.subTest(configured=value), mock.patch.dict(os.environ):
                os.environ.pop(ENGINE_TOKEN_ENV, None)
                if value is not None:
                    os.environ[ENGINE_TOKEN_ENV] = value
                self.assert_refused(self.post({ENGINE_TOKEN_HEADER: CONFIGURED}))
                self.assert_refused(self.post())

    def test_the_token_is_checked_before_the_body(self):
        """An unauthenticated caller learns nothing from validation errors."""
        self.assert_refused(self.post(json={"unexpected": "field"}))

    def test_an_authenticated_invalid_body_still_gets_the_validation_envelope(self):
        response = self.post(
            {ENGINE_TOKEN_HEADER: CONFIGURED}, json={"unexpected": "field"}
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["code"], "validation_error")

    def test_health_stays_open_without_a_token(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_the_comparison_is_constant_time(self):
        with mock.patch.object(
            dependencies.hmac, "compare_digest", wraps=dependencies.hmac.compare_digest
        ) as compare:
            self.post({ENGINE_TOKEN_HEADER: WRONG})
        compare.assert_called_once_with(
            WRONG.encode("utf-8"), CONFIGURED.encode("utf-8")
        )

    def test_refusals_log_a_reason_category_and_never_a_token(self):
        cases = (
            ({}, "reason=missing"),
            ({ENGINE_TOKEN_HEADER: WRONG}, "reason=invalid"),
        )
        for headers, expected in cases:
            with (
                self.subTest(expected=expected),
                self.assertLogs("ai_matching", level="WARNING") as logs,
            ):
                self.post(headers)
            text = "\n".join(logs.output)
            self.assertIn(expected, text)
            self.assertNotIn(CONFIGURED, text)
            self.assertNotIn(WRONG, text)

    def test_the_configured_token_is_read_on_every_call(self):
        """Not cached: changing the environment changes the token in force."""
        self.assertEqual(configured_engine_token(), CONFIGURED)
        with mock.patch.dict(
            os.environ, {ENGINE_TOKEN_ENV: "  dummy-other-test-token  "}
        ):
            self.assertEqual(configured_engine_token(), "dummy-other-test-token")
        self.assertEqual(configured_engine_token({}), "")


class TestHelperTests(unittest.TestCase):
    """The helper other test suites use to call POST /match in-process."""

    def test_uses_an_existing_token_and_otherwise_sets_a_synthetic_one(self):
        with mock.patch.dict(os.environ, {ENGINE_TOKEN_ENV: CONFIGURED}):
            self.assertEqual(engine_auth_headers(), {ENGINE_TOKEN_HEADER: CONFIGURED})
        with mock.patch.dict(os.environ):
            os.environ[ENGINE_TOKEN_ENV] = " "
            headers = engine_auth_headers()
            self.assertEqual(headers, {ENGINE_TOKEN_HEADER: TEST_ENGINE_TOKEN})
            self.assertEqual(os.environ[ENGINE_TOKEN_ENV], TEST_ENGINE_TOKEN)
