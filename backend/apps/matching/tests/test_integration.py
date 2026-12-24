"""
Integration Tests: Django -> FastAPI engine communication (mock engine over HTTP).

A local HTTP stub server stands in for the engine so the real urllib client is
exercised end to end: success parsing, error envelopes with their error
reference (D-26), invalid JSON, timeouts, unreachable engine and correlation-ID
propagation. Every failure is explicit and typed; none yields results.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
"""

from __future__ import annotations

import json
import logging
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from django.test import SimpleTestCase

from apps.matching.exceptions.matching_exceptions import (
    InvalidMatchingPayloadError,
    MatchingEngineConnectionError,
    MatchingEngineResponseError,
    MatchingEngineTimeoutError,
)
from apps.matching.integrations.ai_engine_client import AIEngineClient
from apps.matching.schemas.matching_request import RULES_VERSION
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services.request_builder import build_matching_request
from apps.matching.tests.helpers import (
    EVALUATION_DATE,
    candidate,
    engine_success_response,
    requirement,
)


class _StubEngine(BaseHTTPRequestHandler):
    """Responds with whatever the test configured on the server object."""

    def _respond(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.server.received_body = (
            json.loads(self.rfile.read(length)) if length else None
        )
        self.server.received_correlation_id = self.headers.get("X-Correlation-ID")
        self.server.received_engine_token = self.headers.get("X-Engine-Token")
        if self.server.delay:
            time.sleep(self.server.delay)
        status, raw = self.server.reply
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = _respond
    do_POST = _respond

    def log_message(self, *args):  # keep test output clean
        pass


class AIEngineClientTests(SimpleTestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _StubEngine)
        self.server.delay = 0
        self.server.reply = (200, b"{}")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = AIEngineClient(
            f"http://127.0.0.1:{self.server.server_port}", timeout_seconds=2
        )
        self.payload = build_matching_request(
            requirement(), [candidate(1)], EVALUATION_DATE, "corr-123"
        )

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def _reply(self, status: int, body):
        self.server.reply = (
            status,
            body if isinstance(body, bytes) else json.dumps(body).encode(),
        )

    def test_success_response_is_validated_and_parsed(self):
        self._reply(200, engine_success_response())
        result = self.client.match(self.payload)
        self.assertIsInstance(result, MatchingResponsePayload)
        self.assertEqual(result.results[0].eligibility_result, "ELIGIBLE")
        self.assertEqual(self.server.received_body["rules_version"], RULES_VERSION)
        self.assertEqual(self.server.received_body["evaluation_date"], "2026-12-01")

    def test_correlation_id_is_forwarded(self):
        self._reply(200, engine_success_response())
        self.client.match(self.payload)
        self.assertEqual(self.server.received_correlation_id, "corr-123")

    def test_engine_error_envelope_raises_typed_error_with_reference(self):
        self._reply(
            500,
            {
                "code": "rule_evaluation_failed",
                "message": "failed",
                "field_errors": {},
                "correlation_id": "x",
                "error_reference": "MER-0123456789ABCDEF0123",
            },
        )
        with self.assertRaises(MatchingEngineResponseError) as ctx:
            self.client.match(self.payload)
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertEqual(ctx.exception.engine_code, "rule_evaluation_failed")
        self.assertEqual(ctx.exception.error_reference, "MER-0123456789ABCDEF0123")

    def test_non_json_error_still_raises_response_error(self):
        self._reply(500, b"<html>gateway error</html>")
        with self.assertRaises(MatchingEngineResponseError) as ctx:
            self.client.match(self.payload)
        self.assertEqual(ctx.exception.engine_code, "matching_engine_error")

    def test_invalid_json_success_body_is_rejected(self):
        self._reply(200, b"not json")
        with self.assertRaises(InvalidMatchingPayloadError):
            self.client.match(self.payload)

    def test_contract_violating_success_body_is_rejected(self):
        self._reply(200, engine_success_response(contract_version="9.9.9"))
        with self.assertRaises(InvalidMatchingPayloadError):
            self.client.match(self.payload)

    def test_timeout_raises_timeout_error(self):
        self.server.delay = 1.0
        self._reply(200, engine_success_response())
        fast_client = AIEngineClient(
            f"http://127.0.0.1:{self.server.server_port}", timeout_seconds=0.2
        )
        with self.assertRaises(MatchingEngineTimeoutError):
            fast_client.match(self.payload)

    def test_health(self):
        self._reply(200, {"status": "ok"})
        self.assertEqual(self.client.health()["status"], "ok")


class AIEngineClientConfigurationTests(SimpleTestCase):
    def test_unreachable_engine_fails_explicitly(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            free_port = sock.getsockname()[1]
        client = AIEngineClient(f"http://127.0.0.1:{free_port}", timeout_seconds=1)
        # Linux refuses immediately (connection error); Windows retries the SYN until
        # the timeout. Either way the failure is explicit and typed.
        with self.assertRaises(
            (MatchingEngineConnectionError, MatchingEngineTimeoutError)
        ):
            client.health()

    def test_missing_url_rejected(self):
        with self.assertRaises(MatchingEngineConnectionError):
            AIEngineClient.from_environment({})

    def test_non_http_scheme_rejected(self):
        with self.assertRaises(MatchingEngineConnectionError):
            AIEngineClient("file:///etc/passwd")

    def test_credentials_in_url_rejected(self):
        with self.assertRaises(MatchingEngineConnectionError):
            AIEngineClient("http://user:secret@backend:8001")

    def test_environment_configuration(self):
        client = AIEngineClient.from_environment(
            {
                "FASTAPI_MATCHING_URL": "http://matching:8001/",
                "MATCHING_ENGINE_TIMEOUT_SECONDS": "5",
            }
        )
        self.assertEqual(client.base_url, "http://matching:8001")
        self.assertEqual(client.timeout_seconds, 5.0)

    def test_invalid_timeout_rejected(self):
        with self.assertRaises(MatchingEngineConnectionError):
            AIEngineClient.from_environment(
                {
                    "FASTAPI_MATCHING_URL": "http://backend:8001",
                    "MATCHING_ENGINE_TIMEOUT_SECONDS": "x",
                }
            )


SYNTHETIC_TOKEN = "synthetic-td13-placeholder-for-tests-only"


class EngineTokenTests(SimpleTestCase):
    """TD-13 / ISSUE-048: the shared secret travels as X-Engine-Token and is never leaked."""

    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _StubEngine)
        self.server.delay = 0
        self.server.reply = (200, json.dumps(engine_success_response()).encode())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.payload = build_matching_request(
            requirement(), [candidate(1)], EVALUATION_DATE, "corr-td13"
        )

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_from_environment_reads_and_trims_the_token(self):
        client = AIEngineClient.from_environment(
            {
                "FASTAPI_MATCHING_URL": self.url,
                "MATCHING_INTERNAL_TOKEN": f"  {SYNTHETIC_TOKEN}\t ",
            }
        )
        self.assertEqual(client.internal_token, SYNTHETIC_TOKEN)

    def test_token_is_empty_when_not_configured(self):
        for env in (
            {"FASTAPI_MATCHING_URL": self.url},
            {"FASTAPI_MATCHING_URL": self.url, "MATCHING_INTERNAL_TOKEN": "   "},
        ):
            with self.subTest(env=env):
                self.assertEqual(
                    AIEngineClient.from_environment(env).internal_token, ""
                )
        self.assertEqual(AIEngineClient(self.url).internal_token, "")

    def test_configured_token_is_sent_as_x_engine_token(self):
        client = AIEngineClient(
            self.url, timeout_seconds=2, internal_token=SYNTHETIC_TOKEN
        )
        client.match(self.payload)
        self.assertEqual(self.server.received_engine_token, SYNTHETIC_TOKEN)
        self.server.reply = (200, b'{"status": "ok"}')
        client.health()
        self.assertEqual(self.server.received_engine_token, SYNTHETIC_TOKEN)

    def test_no_header_is_sent_without_a_token(self):
        AIEngineClient(self.url, timeout_seconds=2).match(self.payload)
        self.assertIsNone(self.server.received_engine_token)

    def test_rejected_token_is_a_typed_error_that_never_contains_the_token(self):
        for body in (
            json.dumps(
                {
                    "code": "unauthorised",
                    "message": "Missing or invalid X-Engine-Token.",
                    "field_errors": {},
                    "correlation_id": "corr-td13",
                    "error_reference": "MER-TD13",
                }
            ).encode(),
            b'{"detail": "Not authenticated"}',
        ):
            with self.subTest(body=body):
                self.server.reply = (401, body)
                client = AIEngineClient(
                    self.url, timeout_seconds=2, internal_token=SYNTHETIC_TOKEN
                )
                with (
                    self.assertLogs(
                        "apps.matching.integrations.ai_engine_client", level="DEBUG"
                    ) as logs,
                    self.assertRaises(MatchingEngineResponseError) as ctx,
                ):
                    # assertLogs needs at least one record; emit a marker first.
                    logging.getLogger(
                        "apps.matching.integrations.ai_engine_client"
                    ).debug("td13-marker")
                    client.match(self.payload)
                self.assertEqual(ctx.exception.status_code, 401)
                exposed = " ".join(
                    [str(ctx.exception), repr(ctx.exception), *logs.output]
                )
                self.assertNotIn(SYNTHETIC_TOKEN, exposed)
