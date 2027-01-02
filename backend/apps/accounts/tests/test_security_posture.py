import unittest
from pathlib import Path

from django.core.cache import cache
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.serializers import UserSerializer
from apps.audit.models import AuditEvent
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import Supplier

# Some security checks read repository files outside backend/ (CI config, Compose, frontend
# source, database and AI docs). The backend image copies only backend/ (backend/Dockerfile),
# so inside the container those files do not exist. Such tests run from a repository
# checkout (CI, local) and are skipped inside the backend image (PR #133 review).
REPO_ROOT = Path(__file__).resolve().parents[4]
IN_REPO_CHECKOUT = (REPO_ROOT / "frontend").is_dir() and (
    REPO_ROOT / "docker-compose.yml"
).is_file()
requires_repo_checkout = unittest.skipUnless(
    IN_REPO_CHECKOUT,
    "reads files outside backend/; runs only from a full repository checkout",
)


class SecurityPostureTests(TestCase):
    """
    Automated Negative Security & RBAC Boundary Test Suite.
    Owned by: Ajendra Nath Tripathi (Cybersecurity & DevSecOps) & Harish Pal (QA)
    Authority: AGENTS.md §C2, §C8; docs/security/SECURITY_TEST_SPECIFICATIONS.md
    """

    def setUp(self):
        cache.clear()
        self.client = APIClient()

        # Platform Admin user
        self.admin = User.objects.create_user(
            email="admin@bncs.local",
            password="AdminPassword123!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=True,
        )

        # Commercial Analyst user
        self.analyst = User.objects.create_user(
            email="analyst@bncs.local",
            password="AnalystPassword123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )

        # Reviewer user
        self.reviewer = User.objects.create_user(
            email="reviewer@bncs.local",
            password="ReviewerPassword123!",
            role=Role.REVIEWER,
            is_verified=True,
        )

    def test_sec_01_csrf_cookie_endpoint_bootstraps_token(self):
        """SEC-TEST-01: Bootstrap endpoint sets CSRF cookie for client-side API calls (TD-05)."""
        response = self.client.get("/api/v1/auth/csrf/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("csrftoken", response.cookies)
        self.assertEqual(response.json().get("detail"), "CSRF cookie set.")

    def test_sec_02_unauthenticated_requests_return_401_not_authenticated(self):
        """SEC-TEST-03: Protected endpoints must return 401 with code 'not_authenticated' (TD-06)."""
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        data = response.json()
        self.assertEqual(data.get("code"), "not_authenticated")

    def test_sec_03_login_establishes_session_and_rotates_credentials(self):
        """SEC-TEST-02: Successful authentication logs in user and rotates session (TD-08)."""
        payload = {
            "email": "analyst@bncs.local",
            "password": "AnalystPassword123!",
        }
        response = self.client.post("/api/v1/auth/login/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(data.get("message"), "Login successful.")
        self.assertEqual(data.get("user", {}).get("email"), "analyst@bncs.local")
        self.assertEqual(data.get("user", {}).get("role"), Role.COMMERCIAL_ANALYST)
        self.assertIn("sessionid", response.cookies)

    def test_sec_04_login_invalid_credentials_returns_400(self):
        """Negative test: Invalid password rejected with standard error shape and descriptive message."""
        payload = {
            "email": "analyst@bncs.local",
            "password": "WrongPassword!",
        }
        response = self.client.post("/api/v1/auth/login/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        data = response.json()
        self.assertEqual(data.get("code"), "validation_error")
        self.assertEqual(data.get("message"), "Invalid email or password.")
        self.assertIn("field_errors", data)

    def test_sec_05_analyst_forbidden_from_admin_user_management(self):
        """SEC-TEST-04: Commercial Analyst cannot access user administration endpoints."""
        self.client.force_login(self.analyst)
        response = self.client.get("/api/v1/auth/users/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        data = response.json()
        self.assertEqual(data.get("code"), "permission_denied")

    def test_sec_06_admin_isolated_from_commercial_operations(self):
        """SEC-TEST-05: Platform Admin isolated from creating commercial supplier records."""
        self.client.force_login(self.admin)
        payload = {
            "legal_name": "Unauthorized Commercial Record Ltd",
            "country_of_registration": "SG",
        }
        response = self.client.post("/api/v1/suppliers/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        data = response.json()
        self.assertEqual(data.get("code"), "permission_denied")

    def test_sec_07_platform_admin_cannot_deactivate_self(self):
        """Safety control: Platform Admin cannot deactivate their own active account."""
        self.client.force_login(self.admin)
        url = f"/api/v1/auth/users/{self.admin.id}/deactivate/"
        response = self.client.post(url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        data = response.json()
        self.assertEqual(data.get("code"), "permission_denied")
        self.assertIn(
            "cannot deactivate your own account", data.get("message", "").lower()
        )

    def test_sec_08_logout_terminates_session(self):
        """Session termination: Calling logout terminates active session."""
        self.client.force_login(self.analyst)
        response = self.client.post("/api/v1/auth/logout/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json().get("detail"), "Logged out successfully.")

    def test_sec_09_audit_event_cannot_be_updated_or_deleted(self):
        """SEC-TEST-08 / TD-03: AuditEvent records are append-only and reject updates/deletions."""
        from django.core.exceptions import PermissionDenied

        event = AuditEvent.objects.create(
            actor=self.analyst,
            action="test_action",
            object_type="test_object",
            object_id="123",
            outcome="success",
        )

        # Attempt to update must raise PermissionDenied
        event.action = "tampered_action"
        with self.assertRaises(PermissionDenied):
            event.save()

        # Attempt to delete must raise PermissionDenied
        with self.assertRaises(PermissionDenied):
            event.delete()

    def test_sec_10_unauthenticated_api_endpoints_return_401(self):
        """Baseline v2.2 SEC-01 / AC-22: Unauthenticated calls to write endpoints strictly denied."""
        # Unauthenticated supplier creation
        resp_sup = self.client.post(
            "/api/v1/suppliers/", {"legal_name": "Test"}, format="json"
        )
        self.assertEqual(resp_sup.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(resp_sup.json().get("code"), "not_authenticated")

        # Unauthenticated assessment creation
        resp_asm = self.client.post("/api/v1/assessments/", {}, format="json")
        self.assertEqual(resp_asm.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(resp_asm.json().get("code"), "not_authenticated")

        # Unauthenticated buyer requirement creation
        resp_req = self.client.post("/api/v1/requirements/", {}, format="json")
        self.assertEqual(resp_req.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(resp_req.json().get("code"), "not_authenticated")

    def test_sec_11_reviewer_cannot_approve_own_submitted_assessment(self):
        """Baseline v2.2 AC-06 & SEC-TEST-06: Two-person rule blocks self-review (submitted_by != reviewer)."""
        supplier = Supplier.objects.create(
            legal_name="Self Review Supplier Ltd",
            country_of_registration="IN",
            created_by=self.reviewer,
        )
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.SUBMITTED,
            submitted_by=self.reviewer,
            created_by=self.reviewer,
        )

        self.client.force_login(self.reviewer)
        url = f"/api/v1/assessments/{assessment.id}/complete-review/"
        payload = {
            "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
            "reviewer_notes": "Attempting unauthorized self-approval.",
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        data = response.json()
        self.assertEqual(data.get("code"), "permission_denied")
        self.assertIn(
            "cannot approve an assessment they submitted",
            data.get("message", "").lower(),
        )

    def test_sec_12_analyst_forbidden_from_completing_readiness_review(self):
        """Baseline v2.2 §4.2: Commercial Analyst forbidden from completing readiness reviews."""
        supplier = Supplier.objects.create(
            legal_name="Analyst Barrier Supplier Ltd",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.SUBMITTED,
            submitted_by=self.analyst,
            created_by=self.analyst,
        )

        self.client.force_login(self.analyst)
        url = f"/api/v1/assessments/{assessment.id}/complete-review/"
        payload = {
            "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
            "reviewer_notes": "Analyst attempting review outcome.",
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.json().get("code"), "permission_denied")

    def test_sec_13_platform_admin_isolated_from_buyer_requirements(self):
        """Baseline v2.2 §4: Platform Administrator cannot create buyer requirement records."""
        self.client.force_login(self.admin)
        payload = {
            "buyer_organisation_name": "Unauthorized Admin Demand Co",
            "requirement_title": "Admin Demand Test",
            "product_category": "engineering_components",
        }
        response = self.client.post("/api/v1/requirements/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.json().get("code"), "permission_denied")

    def test_sec_14_user_serializer_does_not_leak_password_or_tokens(self):
        """Baseline v2.2 SEC-05: User profile serializer must never expose password or verification tokens."""
        serializer = UserSerializer(self.admin)
        data = serializer.data
        self.assertNotIn("password", data)
        self.assertNotIn("password_hash", data)
        self.assertNotIn("verification_token", data)

    def test_sec_15_password_hashing_enforced_through_django_admin_flow(self):
        """
        Baseline v2.2 §14.1 & AUD-15: Verify cryptographic PBKDF2 password hashing, superuser denial,
        and audit logging through the actual Django Admin user-creation HTTP flow (not only create_user).
        """
        from django.test import Client
        from django.urls import reverse

        raw_password = "AdminFlowSecretPassword123!"
        admin_client = Client()
        admin_client.force_login(self.admin)

        # Non-admin (non-staff) must be redirected away from the admin add-user page
        analyst_client = Client()
        analyst_client.force_login(self.analyst)
        analyst_get = analyst_client.get(reverse("admin:accounts_user_add"))
        self.assertEqual(analyst_get.status_code, status.HTTP_302_FOUND)
        self.assertIn("login", analyst_get.url)

        # Actual Django Admin add-user POST (attempting to smuggle is_superuser=True)
        response = admin_client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "admin_created_user@bncs.local",
                "role": Role.COMMERCIAL_ANALYST,
                "password1": raw_password,
                "password2": raw_password,
                "is_superuser": "on",
            },
        )
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)

        created = User.objects.get(email="admin_created_user@bncs.local")
        self.assertTrue(created.password.startswith("pbkdf2_sha256$"))
        self.assertNotEqual(created.password, raw_password)
        self.assertTrue(created.check_password(raw_password))
        self.assertFalse(created.check_password("WrongPassword123!"))
        self.assertTrue(created.is_verified)
        self.assertFalse(created.is_superuser)

        # Newly admin-created user must be able to authenticate through the API login endpoint
        login_resp = self.client.post(
            "/api/v1/auth/login/",
            {"email": "admin_created_user@bncs.local", "password": raw_password},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)

        # Creation is audited without exposing password or hash
        audit_event = AuditEvent.objects.get(
            action="admin_create", object_id=str(created.pk)
        )
        self.assertEqual(audit_event.actor, self.admin)
        self.assertNotIn(raw_password, str(audit_event.changes) + audit_event.reason)
        self.assertNotIn("pbkdf2", str(audit_event.changes) + audit_event.reason)

    def test_sec_16_aud01_self_registration_and_privilege_escalation_blocked(self):
        """
        Formal AUD-01 Closure Enforcement (PR #83 / QA-004 / D-12):
        Verifies anonymous onboarding endpoints are removed (strict HTTP 404) and unauthorized
        callers cannot register or provision privileged accounts on /api/v1/auth/users/.
        """
        payload = {
            "email": "infiltrator@test.local",
            "password": "Password123!",
            "first_name": "Security",
            "last_name": "Auditor",
            "role": Role.PLATFORM_ADMIN,
        }
        # 1. Anonymous self-registration / verification routes strictly do not exist (404)
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/register/", payload, format="json"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/auth/verify/", {"token": "synthetic-token"}, format="json"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/auth/verify/status/?email=infiltrator@test.local"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # 2. Unauthenticated user provisioning on /api/v1/auth/users/ denied with 401
        unauth_resp = self.client.post("/api/v1/auth/users/", payload, format="json")
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # 3. Non-admin roles cannot escalate privileges by provisioning platform_admin accounts
        for user in (self.analyst, self.reviewer):
            role_client = APIClient()
            role_client.force_login(user)
            denied_resp = role_client.post(
                "/api/v1/auth/users/", payload, format="json"
            )
            self.assertEqual(denied_resp.status_code, status.HTTP_403_FORBIDDEN)

        self.assertFalse(User.objects.filter(email="infiltrator@test.local").exists())

    def test_sec_17_login_throttling_configuration_and_semantics(self):
        """TD-04 / NEW-06: Verify login throttling configuration and HTTP 429 semantics."""
        from django.conf import settings
        from rest_framework.exceptions import Throttled
        from rest_framework.throttling import ScopedRateThrottle

        from apps.accounts.views import LoginView
        from config.exceptions import custom_exception_handler

        # 1. Verify LoginView configuration
        self.assertTrue(
            any(
                issubclass(cls, ScopedRateThrottle)
                for cls in LoginView.throttle_classes
            )
        )
        self.assertEqual(LoginView.throttle_scope, "login")

        # 2. Verify throttle rate & proxy trust configuration in settings
        self.assertEqual(settings.REST_FRAMEWORK.get("NUM_PROXIES"), 0)
        self.assertNotIn("DEFAULT_THROTTLE_CLASSES", settings.REST_FRAMEWORK)
        throttle_rates = settings.REST_FRAMEWORK.get("DEFAULT_THROTTLE_RATES", {})
        self.assertIn("login", throttle_rates)
        self.assertEqual(throttle_rates["login"], "5/minute")

        # ScopedRateThrottle.get_ident must ignore spoofed X-Forwarded-For headers when NUM_PROXIES=0
        from rest_framework.test import APIRequestFactory

        req = APIRequestFactory().post(
            "/api/v1/auth/login/",
            {},
            HTTP_X_FORWARDED_FOR="203.0.113.99",
            REMOTE_ADDR="127.0.0.1",
        )
        self.assertEqual(ScopedRateThrottle().get_ident(req), "127.0.0.1")

        # 3. Verify uniform error shape on Throttled exception
        exc = Throttled(
            wait=45, detail="Request was throttled. Expected available in 45 seconds."
        )
        context = {"request": None}
        response = custom_exception_handler(exc, context)
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(response.data.get("code"), "throttled")
        self.assertIn("Request was throttled", response.data.get("message"))

    def test_sec_18_match_disposition_requires_reviewer_role(self):
        """Baseline v2.2 §4.2 / DSP-001 / AC-19: Match dispositions strictly restricted to Reviewer."""
        from apps.accounts.policy import is_role_allowed

        # Reviewer is explicitly allowed
        self.assertTrue(is_role_allowed(Role.REVIEWER, "disposition", "create"))

        # Commercial Analyst is denied
        self.assertFalse(
            is_role_allowed(Role.COMMERCIAL_ANALYST, "disposition", "create")
        )

        # Platform Admin is denied (commercial isolation)
        self.assertFalse(is_role_allowed(Role.PLATFORM_ADMIN, "disposition", "create"))

    def test_sec_19_zero_external_llm_dependencies_in_matching_engine(self):
        """D-20 / Baseline v2.2 §14.2, NEW-29: no LLM SDK and no semantic or embedding code in the engine."""
        import re
        from pathlib import Path

        engine_root = (
            Path(__file__).resolve().parent.parent.parent.parent / "ai_matching"
        )

        # No LLM SDK (D-20) and no embedding stack (D-11 closed, NEW-29) in any engine manifest.
        prohibited = [
            "openai",
            "anthropic",
            "google-generativeai",
            "cohere",
            "langchain",
            "litellm",
            "sentence-transformers",
            "sentence_transformers",
            "torch",
            "transformers",
        ]
        manifests = sorted(engine_root.glob("requirements*.txt"))
        self.assertTrue(manifests, "ai_matching requirements files not found")
        for req_file in manifests:
            content = req_file.read_text(encoding="utf-8").lower()
            for package in prohibited:
                self.assertNotRegex(
                    content,
                    rf"(?m)^\s*{re.escape(package)}\b",
                    f"Prohibited dependency '{package}' in {req_file.name}",
                )

        # NEW-29 (BNCS, 8 Dec 2026: semantic similarity is not approved): the semantic module is removed.
        for removed in (
            "requirements-semantic.txt",
            "services/semantic_matcher.py",
            "services/similarity.py",
        ):
            self.assertFalse(
                (engine_root / removed).exists(),
                f"NEW-29: ai_matching/{removed} must be removed",
            )

        # Nothing in the engine may import an embedding provider or model library (NEW-29).
        for source_file in engine_root.rglob("*.py"):
            parts = source_file.relative_to(engine_root).parts
            if "tests" in parts:
                continue
            source = source_file.read_text(encoding="utf-8")
            for forbidden in (
                "ai_matching.providers",
                "sentence_transformers",
                "import torch",
                "trust_remote_code=True",
            ):
                self.assertNotIn(
                    forbidden,
                    source,
                    f"{forbidden} found in ai_matching/{source_file.relative_to(engine_root)}",
                )

        # NEW-29 closed (PR #157, 22 Dec 2026): the providers/ package was deleted and must not
        # come back. A stale __pycache__ folder in an old checkout holds no source, so only .py
        # files count.
        self.assertEqual(
            sorted((engine_root / "providers").glob("*.py")),
            [],
            "NEW-29: ai_matching/providers/ must stay deleted",
        )

    def test_sec_20_login_rate_limit_blocks_repeated_failed_attempts(self):
        """TD-04 / NEW-06: 6th consecutive failed login in 1 minute returns 429 throttled and recovers after window."""
        from unittest.mock import patch

        from apps.accounts.throttling import FailedLoginRateThrottle

        # Valid logins alone do not fill the failure bucket (preserves multi-session E2E suites)
        for _ in range(6):
            ok_resp = self.client.post(
                "/api/v1/auth/login/",
                {"email": "analyst@bncs.local", "password": "AnalystPassword123!"},
                format="json",
            )
            self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)

        # 5 failed login attempts return 400 validation_error and emit 5 failure audits
        bad_payload = {"email": "analyst@bncs.local", "password": "WrongPassword!"}
        with patch.object(FailedLoginRateThrottle, "timer", return_value=1000.0):
            for attempt in range(5):
                fail_resp = self.client.post(
                    "/api/v1/auth/login/", bad_payload, format="json"
                )
                self.assertEqual(
                    fail_resp.status_code,
                    status.HTTP_400_BAD_REQUEST,
                    f"Attempt {attempt + 1} unexpected",
                )

            failed_audit_count = AuditEvent.objects.filter(
                action="login", outcome="failure"
            ).count()
            self.assertEqual(failed_audit_count, 5)

            # 6th consecutive failed attempt is blocked BEFORE LoginSerializer / PBKDF2 hashing
            blocked_resp = self.client.post(
                "/api/v1/auth/login/", bad_payload, format="json"
            )
            self.assertEqual(
                blocked_resp.status_code, status.HTTP_429_TOO_MANY_REQUESTS
            )
            self.assertEqual(blocked_resp.json().get("code"), "throttled")
            self.assertIn("Retry-After", blocked_resp.headers)
            # Even valid password from the throttled IP during cooldown window is blocked with 429
            cooldown_resp = self.client.post(
                "/api/v1/auth/login/",
                {"email": "analyst@bncs.local", "password": "AnalystPassword123!"},
                format="json",
            )
            self.assertEqual(
                cooldown_resp.status_code, status.HTTP_429_TOO_MANY_REQUESTS
            )
            # Throttled attempts do not trigger extra LoginSerializer validation audits
            self.assertEqual(
                AuditEvent.objects.filter(action="login", outcome="failure").count(), 5
            )

        # After the 60s window expires, login requests are permitted again
        with patch.object(FailedLoginRateThrottle, "timer", return_value=1061.0):
            recovered_resp = self.client.post(
                "/api/v1/auth/login/", bad_payload, format="json"
            )
            self.assertEqual(recovered_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sec_20b_login_throttle_resists_xff_rotation_and_isolates_accounts(self):
        """TD-04 / SEC-07: Rotating X-Forwarded-For cannot bypass login throttling or lock out other users."""
        from unittest.mock import patch

        from apps.accounts.throttling import FailedLoginRateThrottle

        with patch.object(FailedLoginRateThrottle, "timer", return_value=2000.0):
            # 5 failures for the same account across rotating X-Forwarded-For headers (with casing noise)
            for idx in range(5):
                resp = self.client.post(
                    "/api/v1/auth/login/",
                    {
                        "email": "  ANALYST@bncs.local  "
                        if idx % 2
                        else "analyst@bncs.local",
                        "password": "Wrong!",
                    },
                    format="json",
                    HTTP_X_FORWARDED_FOR=f"203.0.113.{idx + 1}",
                )
                self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

            # 6th failure with another rotated X-Forwarded-For must be throttled (429)
            blocked = self.client.post(
                "/api/v1/auth/login/",
                {"email": "analyst@bncs.local", "password": "Wrong!"},
                format="json",
                HTTP_X_FORWARDED_FOR="198.51.100.77",
            )
            self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
            self.assertEqual(blocked.json().get("code"), "throttled")

            # Valid password during cooldown with yet another spoofed XFF header is still 429
            blocked_valid = self.client.post(
                "/api/v1/auth/login/",
                {"email": "analyst@bncs.local", "password": "AnalystPassword123!"},
                format="json",
                HTTP_X_FORWARDED_FOR="198.51.100.88",
            )
            self.assertEqual(
                blocked_valid.status_code, status.HTTP_429_TOO_MANY_REQUESTS
            )

            # A different legitimate user behind the same proxy REMOTE_ADDR is NOT locked out,
            # and non-login anonymous routes such as /auth/csrf/ are not globally throttled
            self.assertEqual(
                self.client.get("/api/v1/auth/csrf/").status_code, status.HTTP_200_OK
            )
            other_user_resp = self.client.post(
                "/api/v1/auth/login/",
                {"email": "reviewer@bncs.local", "password": "ReviewerPassword123!"},
                format="json",
                HTTP_X_FORWARDED_FOR="198.51.100.99",
            )
            self.assertEqual(other_user_resp.status_code, status.HTTP_200_OK)

            # Requests missing a valid email string fall back to REMOTE_ADDR (ignoring rotating XFF)
            for idx in range(5):
                no_email_resp = self.client.post(
                    "/api/v1/auth/login/",
                    {"password": "Wrong!"},
                    format="json",
                    HTTP_X_FORWARDED_FOR=f"192.0.2.{idx + 1}",
                )
                self.assertEqual(no_email_resp.status_code, status.HTTP_400_BAD_REQUEST)

            no_email_blocked = self.client.post(
                "/api/v1/auth/login/",
                {"password": "Wrong!"},
                format="json",
                HTTP_X_FORWARDED_FOR="192.0.2.250",
            )
            self.assertEqual(
                no_email_blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS
            )

            # Malformed JSON flood during cooldown is also throttled on REMOTE_ADDR (never 500)
            bad_json_resp = self.client.post(
                "/api/v1/auth/login/",
                data="{not-json",
                content_type="application/json",
            )
            self.assertEqual(
                bad_json_resp.status_code, status.HTTP_429_TOO_MANY_REQUESTS
            )

        # In a fresh window, a single malformed JSON body fails cleanly with 400 (never 500)
        with patch.object(FailedLoginRateThrottle, "timer", return_value=3000.0):
            fresh_bad_json = self.client.post(
                "/api/v1/auth/login/",
                data="{not-json",
                content_type="application/json",
            )
            self.assertEqual(fresh_bad_json.status_code, status.HTTP_400_BAD_REQUEST)

    @requires_repo_checkout
    def test_sec_21_env_example_and_gitignore_configuration_lock(self):
        """Week 6 Configuration Lock (D-21, AUD-07, ISSUE-041): Root .env.example & .gitignore guardrails."""
        from pathlib import Path

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        env_example = (repo_root / ".env.example").read_text(encoding="utf-8")
        gitignore = (repo_root / ".gitignore").read_text(encoding="utf-8")

        # Root .env.example must keep DJANGO_DEBUG=False and must never name an embedding model or
        # turn on a provider (D-11 closed, NEW-29). The EMBEDDING_* lines may be removed entirely.
        self.assertIn("DJANGO_DEBUG=False", env_example)
        self.assertIn("MATCHING_DICTIONARY_ENABLED=false", env_example)
        self.assertNotRegex(env_example, r"(?m)^EMBEDDING_MODEL_NAME=\S")
        self.assertNotRegex(env_example, r"(?m)^EMBEDDING_PROVIDER=(?!none\s*$)")

        # .gitignore must block env files, private keys, and local backup dump files
        for pattern in (
            ".env",
            ".env.*",
            "*.pem",
            "*.key",
            "*.dump",
            "*.sql",
            "backups/",
        ):
            self.assertIn(pattern, gitignore, f"Missing gitignore pattern: {pattern}")

    @requires_repo_checkout
    def test_sec_22_docker_compose_network_and_secret_guardrails(self):
        """Week 6 Compose Reference Review (CIS 5.7, 5.13, TD-09): Internal services & loopback binds."""
        from pathlib import Path

        import yaml

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        compose = yaml.safe_load(
            (repo_root / "docker-compose.yml").read_text(encoding="utf-8")
        )
        services = compose["services"]

        # Only frontend & db expose host ports, both restricted to 127.0.0.1 by default
        db_ports = services["db"].get("ports", [])
        self.assertTrue(any(str(p).startswith("127.0.0.1:") for p in db_ports))
        fe_ports = services["frontend"].get("ports", [])
        self.assertTrue(any("127.0.0.1" in str(p) for p in fe_ports))

        # Backend & matching must only use internal `expose` (never published `ports`)
        self.assertNotIn("ports", services["backend"])
        self.assertNotIn("ports", services["matching"])
        self.assertEqual(services["backend"].get("expose"), ["8000"])
        self.assertEqual(services["matching"].get("expose"), ["8001"])

        # CORS disabled on Compose backend (TD-09 single origin) & required secrets fail fast
        backend_env = services["backend"]["environment"]
        # ISSUE-017: the unused setting may be empty or removed, but never name an origin.
        self.assertIn(backend_env.get("CORS_ALLOWED_ORIGINS"), (None, ""))
        self.assertIn(":?", str(backend_env.get("SECRET_KEY", "")))
        self.assertIn(
            ":?", str(services["db"]["environment"].get("POSTGRES_PASSWORD", ""))
        )

    def test_sec_23_readiness_review_transitions_enforce_rbac_and_two_person_rule(self):
        """Week 6 Regression (1d0bbe8 / AC-06): Analyst denied review transitions; Reviewer cannot self-start review."""
        supplier = Supplier.objects.create(
            legal_name="Week 6 Readiness Lock Supplier",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        submitted_by_reviewer = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.SUBMITTED,
            submitted_by=self.reviewer,
            created_by=self.reviewer,
        )

        # Commercial Analyst cannot start review or request information
        self.client.force_login(self.analyst)
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/{submitted_by_reviewer.id}/start-review/",
                {},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/{submitted_by_reviewer.id}/request-information/",
                {"reviewer_notes": "Analyst bypass attempt"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Reviewer cannot start review on an assessment they submitted themselves
        self.client.force_login(self.reviewer)
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/{submitted_by_reviewer.id}/start-review/",
                {},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_sec_24_assessment_readonly_fields_cannot_be_tampered_via_patch(self):
        """Week 6 Regression (#101 / T-TM-04): Direct PATCH cannot mutate workflow_state or readiness_outcome."""
        supplier = Supplier.objects.create(
            legal_name="Week 6 Assessment Integrity Supplier",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.DRAFT,
            created_by=self.analyst,
        )

        self.client.force_login(self.analyst)
        response = self.client.patch(
            f"/api/v1/assessments/{assessment.id}/",
            {
                "workflow_state": WorkflowState.REVIEW_COMPLETE,
                "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.DRAFT)
        self.assertNotEqual(
            assessment.readiness_outcome, ReadinessOutcome.READY_FOR_MATCHING
        )

    def test_sec_25_comprehensive_rbac_boundaries_across_all_roles(self):
        """RBAC Validation: Verify Platform Admin, Commercial Analyst, and Reviewer boundaries end-to-end."""
        from apps.registry.models import EvidenceItem, Product

        supplier = Supplier.objects.create(
            legal_name="RBAC Boundary Supplier",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        product = Product.objects.create(
            supplier=supplier, product_name="RBAC Part", product_category="Industrial"
        )
        evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="gst",
            document_name="GST",
            review_status="unreviewed",
        )
        verify_payload = {
            "reason": "RBAC boundary check",
            "condition": "official_source_checked",
        }
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.DRAFT,
            created_by=self.analyst,
        )

        # 1. Platform Admin: allowed read-only commercial views + user management; denied all commercial writes
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get("/api/v1/auth/users/").status_code, status.HTTP_200_OK
        )
        self.assertEqual(
            self.client.get("/api/v1/suppliers/").status_code, status.HTTP_200_OK
        )
        self.assertEqual(
            self.client.get("/api/v1/requirements/").status_code, status.HTTP_200_OK
        )
        for method_call in (
            self.client.post(
                "/api/v1/products/",
                {"supplier": str(supplier.id), "product_name": "Admin Part"},
                format="json",
            ),
            self.client.post(
                "/api/v1/evidence/",
                {
                    "supplier": str(supplier.id),
                    "document_type": "x",
                    "evidence_reference": "1",
                },
                format="json",
            ),
            self.client.post(
                "/api/v1/assessments/", {"supplier": str(supplier.id)}, format="json"
            ),
            self.client.post(
                f"/api/v1/suppliers/{supplier.id}/archive/", {}, format="json"
            ),
        ):
            self.assertEqual(method_call.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Commercial Analyst: allowed commercial drafting; denied user management and reviewer gates
        self.client.force_login(self.analyst)
        self.assertEqual(
            self.client.get(f"/api/v1/products/{product.id}/").status_code,
            status.HTTP_200_OK,
        )
        for denied_call in (
            self.client.get("/api/v1/auth/users/"),
            self.client.post(
                "/api/v1/auth/users/",
                {"email": "new@bncs.local", "password": "Password123!"},
                format="json",
            ),
            self.client.post(
                f"/api/v1/assessments/{assessment.id}/start-review/", {}, format="json"
            ),
        ):
            self.assertEqual(denied_call.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Reviewer: denied user management and commercial creation/submission
        self.client.force_login(self.reviewer)
        for denied_call in (
            self.client.get("/api/v1/auth/users/"),
            self.client.post(
                "/api/v1/suppliers/",
                {"legal_name": "Reviewer Supplier", "country_of_registration": "IN"},
                format="json",
            ),
            self.client.post(
                "/api/v1/products/",
                {"supplier": str(supplier.id), "product_name": "Reviewer Part"},
                format="json",
            ),
            self.client.post(
                "/api/v1/requirements/",
                {"buyer_organisation_name": "Buyer", "requirement_title": "Req"},
                format="json",
            ),
            self.client.post(
                f"/api/v1/assessments/{assessment.id}/submit/", {}, format="json"
            ),
            self.client.post(
                f"/api/v1/evidence/{evidence.id}/verify/", verify_payload, format="json"
            ),
        ):
            self.assertEqual(denied_call.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Evidence verify (NEW-27, PR #118; approved as built, APR-02): Commercial Analyst
        #    and Platform Admin are granted; Reviewer is denied above.
        for role_user in (self.analyst, self.admin):
            granted_evidence = EvidenceItem.objects.create(
                supplier=supplier,
                document_type="gst",
                document_name="GST",
                review_status="unreviewed",
            )
            self.client.force_login(role_user)
            response = self.client.post(
                f"/api/v1/evidence/{granted_evidence.id}/verify/",
                verify_payload,
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def test_sec_26_independent_reviewer_allowed_while_self_review_denied(self):
        """AC-06 Two-Person Rule: Independent reviewer completes review, whereas submitter cannot self-review."""
        supplier = Supplier.objects.create(
            legal_name="Two Person Rule Co",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        analyst_submitted = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.SUBMITTED,
            submitted_by=self.analyst,
            created_by=self.analyst,
        )

        # Independent reviewer CAN start-review and complete-review when submitted by analyst
        self.client.force_login(self.reviewer)
        start_resp = self.client.post(
            f"/api/v1/assessments/{analyst_submitted.id}/start-review/",
            {},
            format="json",
        )
        self.assertEqual(start_resp.status_code, status.HTTP_200_OK)
        complete_resp = self.client.post(
            f"/api/v1/assessments/{analyst_submitted.id}/complete-review/",
            {
                "readiness_outcome": ReadinessOutcome.INFORMATION_REQUIRED,
                "reviewer_notes": "Independent check.",
            },
            format="json",
        )
        self.assertEqual(complete_resp.status_code, status.HTTP_200_OK)

        # Same reviewer CANNOT start-review or complete-review on an assessment they submitted themselves
        self_submitted = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.SUBMITTED,
            submitted_by=self.reviewer,
            created_by=self.reviewer,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/{self_submitted.id}/start-review/",
                {},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/assessments/{self_submitted.id}/complete-review/",
                {
                    "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                    "reviewer_notes": "Self-approve attempt.",
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    @requires_repo_checkout
    def test_sec_27_frontend_no_dangerously_set_inner_html(self):
        """AI Proposal T-MCH-06 / XSS Guard: Ensure frontend renders text safely without dangerouslySetInnerHTML."""
        from pathlib import Path

        frontend_src = (
            Path(__file__).resolve().parent.parent.parent.parent.parent
            / "frontend"
            / "src"
        )
        self.assertTrue(frontend_src.is_dir())
        hits = []
        for src_file in frontend_src.rglob("*"):
            if src_file.suffix in (
                ".ts",
                ".tsx",
                ".js",
                ".jsx",
            ) and "dangerouslySetInnerHTML" in src_file.read_text(encoding="utf-8"):
                hits.append(str(src_file))
        self.assertEqual(
            hits, [], f"Prohibited dangerouslySetInnerHTML found in: {hits}"
        )

    def test_sec_28_engine_payload_bounds_and_criteria_path_traversal(self):
        """AI Proposal §4 & §6: Engine payload bounds (1000/4000/depth 4), extra='forbid', no docs/CORS, & path traversal."""
        import importlib.util
        from pathlib import Path

        from ai_matching.core.constants import (
            CONTRACT_VERSION,
            MAX_CANDIDATES_PER_REQUEST,
            MAX_CRITERIA_PER_REQUIREMENT,
            MAX_CRITERION_VALUE_CHARS,
            MAX_CRITERION_VALUE_DEPTH,
            MAX_LONG_TEXT_LENGTH,
            MAX_SHORT_TEXT_LENGTH,
        )

        # Always-verified payload limit invariants (pure stdlib)
        self.assertEqual(MAX_CANDIDATES_PER_REQUEST, 1000)
        self.assertEqual(MAX_CRITERION_VALUE_CHARS, 4000)
        self.assertEqual(MAX_CRITERION_VALUE_DEPTH, 4)
        self.assertEqual(MAX_CRITERIA_PER_REQUIREMENT, 50)
        self.assertEqual(MAX_SHORT_TEXT_LENGTH, 255)
        self.assertEqual(MAX_LONG_TEXT_LENGTH, 5000)

        ai_root = Path(__file__).resolve().parent.parent.parent.parent / "ai_matching"
        common_src = (ai_root / "schemas" / "common.py").read_text(encoding="utf-8")
        self.assertIn('extra="forbid"', common_src)
        # D-21 (PR #116): no file-loaded scoring/weights configuration remains, so there is no
        # criteria-file path to traverse; the rules version is a fixed code constant.
        self.assertFalse((ai_root / "core" / "scoring_config.py").exists())
        self.assertFalse((ai_root / "criteria").exists())
        main_src = (ai_root / "main.py").read_text(encoding="utf-8")
        self.assertIn("docs_url=None, redoc_url=None", main_src)
        self.assertNotIn("CORSMiddleware", main_src)

        if importlib.util.find_spec("pydantic") is not None:
            from pydantic import ValidationError as PydanticValidationError

            from ai_matching.core.constants import RULES_VERSION
            from ai_matching.schemas.matching import MatchRequest

            base_req = {
                "requirement_id": "req-1",
                "requirement_version": 1,
                "requirement_status": "ready_for_matching",
                "title": "Test Requirement",
                "product_category": "Chemicals",
            }
            valid = {
                "contract_version": CONTRACT_VERSION,
                "rules_version": RULES_VERSION,
                "evaluation_date": "2026-12-08",
                "requirement": base_req,
                "candidates": [],
            }
            # Control: the well-formed request validates, so each rejection below is caused
            # only by the tampered field.
            MatchRequest.model_validate(valid)
            tampered_requests = (
                {**valid, "unexpected_injected_key": True},
                {**valid, "rules_version": "../etc/passwd"},
                {
                    **valid,
                    "requirement": {
                        **base_req,
                        "mandatory_criteria": [
                            {
                                "criterion_key": "spec",
                                "operator": "eq",
                                "value": {"a": {"b": {"c": {"d": {"e": 1}}}}},
                            }
                        ],
                    },
                },
                {
                    **valid,
                    "requirement": {
                        **base_req,
                        "mandatory_criteria": [
                            {
                                "criterion_key": "spec",
                                "operator": "eq",
                                "value": {"blob": "x" * 4100},
                            }
                        ],
                    },
                },
                {**valid, "requirement": {**base_req, "weights": {"category": 1.0}}},
            )
            for tampered in tampered_requests:
                with self.assertRaises(PydanticValidationError):
                    MatchRequest.model_validate(tampered)

    def test_sec_29_django_matching_client_security_and_explicit_failure(self):
        """AI Proposal §4 / SEC-TEST-10 / D-26: Client rejects credentials in URL and fails explicitly without partial results."""
        from apps.matching.exceptions.matching_exceptions import (
            MatchingEngineConnectionError,
            MatchingEngineTimeoutError,
        )
        from apps.matching.integrations.ai_engine_client import (
            MAX_RESPONSE_BYTES,
            AIEngineClient,
        )

        # Credentials in FASTAPI_MATCHING_URL strictly rejected
        with self.assertRaises(MatchingEngineConnectionError):
            AIEngineClient("http://user:secret@matching:8001")

        # 10 MB response cap enforced
        self.assertEqual(MAX_RESPONSE_BYTES, 10 * 1024 * 1024)

        # Unreachable engine fails explicitly via health check (no silent fallback)
        client = AIEngineClient("http://127.0.0.1:1", timeout_seconds=0.2)
        with self.assertRaises(
            (MatchingEngineConnectionError, MatchingEngineTimeoutError)
        ):
            client.health(correlation_id="sec-29-test")

    def test_sec_30_matching_explanations_contain_no_percentage_confidence(self):
        """AI Proposal §3.1 & §6 / v2.2 §9.4: Engine explanations contain zero confidence percentages and keep human disclaimer."""
        import importlib.util
        from pathlib import Path

        explain_src = (
            Path(__file__).resolve().parent.parent.parent.parent
            / "ai_matching"
            / "services"
            / "explainability.py"
        ).read_text(encoding="utf-8")
        self.assertIn("DECISION_SUPPORT_NOTE", explain_src)
        self.assertNotRegex(explain_src, r"\d+\s*%")

        if importlib.util.find_spec("pydantic") is not None:
            from ai_matching.services.explainability import DECISION_SUPPORT_NOTE

            # Every explanation ends with this note (explain()); it must keep the human
            # decision explicit and carry no confidence percentage.
            self.assertIn("Reviewer records the disposition", DECISION_SUPPORT_NOTE)
            self.assertIn("not a verification", DECISION_SUPPORT_NOTE)
            self.assertNotRegex(DECISION_SUPPORT_NOTE, r"\d+\s*%")

    def test_sec_31_audit_history_role_scoping_enforced(self):
        """Week 7 Access Review (PR #110 / M10-AC2, M10-AC3, M10-AC4): Non-admins see business events only (404 on auth/denials)."""
        from apps.accounts.policy import AUDIT_FULL_VISIBILITY_ROLES

        self.assertEqual(AUDIT_FULL_VISIBILITY_ROLES, [Role.PLATFORM_ADMIN])

        auth_event = AuditEvent.objects.create(
            actor=None,
            action="login",
            object_type="login",
            object_id="analyst@bncs.local",
            outcome="failure",
            reason="Failed login test",
        )
        supplier_event = AuditEvent.objects.create(
            actor=self.analyst,
            action="create",
            object_type="supplier",
            object_id="sup-123",
            outcome="success",
            reason="Created supplier",
        )

        # Platform Admin reads both auth and business audit events
        self.client.force_login(self.admin)
        admin_list = self.client.get("/api/v1/audit/events/")
        self.assertEqual(admin_list.status_code, status.HTTP_200_OK)
        admin_ids = {item["id"] for item in admin_list.json()["results"]}
        self.assertIn(str(auth_event.id), admin_ids)
        self.assertIn(str(supplier_event.id), admin_ids)
        self.assertEqual(
            self.client.get(f"/api/v1/audit/events/{auth_event.id}/").status_code,
            status.HTTP_200_OK,
        )

        # Commercial Analyst and Reviewer see business records only; login events are absent and return 404 by ID
        for user in (self.analyst, self.reviewer):
            self.client.force_login(user)
            list_resp = self.client.get("/api/v1/audit/events/")
            self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
            returned_ids = {item["id"] for item in list_resp.json()["results"]}
            self.assertIn(str(supplier_event.id), returned_ids)
            self.assertNotIn(str(auth_event.id), returned_ids)
            self.assertEqual(
                self.client.get(f"/api/v1/audit/events/{auth_event.id}/").status_code,
                status.HTTP_404_NOT_FOUND,
            )
            self.assertEqual(
                self.client.get(
                    f"/api/v1/audit/events/{supplier_event.id}/"
                ).status_code,
                status.HTTP_200_OK,
            )

        # Read-only audit endpoint blocks mutating HTTP methods (M10-AC2)
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.post("/api/v1/audit/events/", {}, format="json").status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/audit/events/{supplier_event.id}/", {}, format="json"
            ).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/v1/audit/events/{supplier_event.id}/"
            ).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    @requires_repo_checkout
    def test_sec_32_ci_dependency_manifest_and_secret_hygiene_gates(self):
        """Week 7 Secrets & Dependency Review (ISSUE-019, TD-12, AUD-01): Multi-manifest CI audit, gitleaks, & login page hygiene."""
        from pathlib import Path

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        sec_ci = (repo_root / ".github" / "workflows" / "security.yml").read_text(
            encoding="utf-8"
        )
        for manifest in (
            "backend/requirements.txt",
            "backend/requirements-dev.txt",
            "backend/ai_matching/requirements.txt",
            "backend/ai_matching/requirements-dev.txt",
        ):
            self.assertIn(manifest, sec_ci)
        # TD-14 (amended 25 Dec 2026): database/ is kept as a project record. While its
        # manifest exists it must still be audited; if it is ever removed it may leave the loop.
        if (repo_root / "database" / "requirements.txt").exists():
            self.assertIn("database/requirements.txt", sec_ci)
        # NEW-29: the semantic manifest is gone, so the audit loop no longer lists it.
        self.assertNotIn("requirements-semantic.txt", sec_ci)
        self.assertIn("npm audit --omit=dev --audit-level=high", sec_ci)
        self.assertIn("working-directory: e2e", sec_ci)
        self.assertIn("manage.py check --deploy", sec_ci)
        self.assertIn("gitleaks", sec_ci)
        self.assertIn("bandit", sec_ci)
        self.assertFalse(
            (repo_root / ".github" / "dependabot.yml").exists(),
            "TD-12: dependabot.yml should remain removed",
        )

        gitleaks_cfg = (repo_root / ".gitleaks.toml").read_text(encoding="utf-8")
        self.assertIn("useDefault = true", gitleaks_cfg)

        login_src = (
            repo_root / "frontend" / "src" / "app" / "login" / "page.tsx"
        ).read_text(encoding="utf-8")
        for forbidden_secret in ("AdminPass123!", "AnalystPass123!", "AdminPassword123!", "ReviewerPassword123!"):  # fmt: skip
            self.assertNotIn(forbidden_secret, login_src)

    @requires_repo_checkout
    def test_sec_33_compose_offline_telemetry_and_no_llm_guardrails(self):
        """Week 7 Supply Chain & AI Boundary (D-11, D-20): Compose telemetry suppression and safe model loader defaults."""
        from pathlib import Path

        import yaml

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        compose = yaml.safe_load(
            (repo_root / "docker-compose.yml").read_text(encoding="utf-8")
        )
        matching_env = compose["services"]["matching"]["environment"]
        # The engine loads no model (D-11 closed, NEW-29), so these flags may be removed;
        # if one is kept, it must never switch telemetry or downloads back on.
        for flag in (
            "HF_HUB_DISABLE_TELEMETRY",
            "HF_HUB_OFFLINE",
            "TRANSFORMERS_OFFLINE",
        ):
            if flag in matching_env:
                self.assertEqual(str(matching_env[flag]), "1", flag)
        # No embedding provider or model default (D-11 closed, NEW-29); the keys may be removed entirely.
        self.assertIn(
            matching_env.get("EMBEDDING_PROVIDER"),
            (None, "none", "${EMBEDDING_PROVIDER:-none}"),
        )
        self.assertIn(
            matching_env.get("EMBEDDING_MODEL_NAME"),
            (None, "", "${EMBEDDING_MODEL_NAME:-}"),
        )
        # NEW-54 / APR-14: v0.9.2 dictionary attributes must stay OFF by default in Compose.
        for env in (matching_env, compose["services"]["backend"]["environment"]):
            self.assertEqual(
                env.get("MATCHING_DICTIONARY_ENABLED"),
                "${MATCHING_DICTIONARY_ENABLED:-false}",
            )

        fe_env = compose["services"]["frontend"]["environment"]
        self.assertEqual(str(fe_env.get("NEXT_TELEMETRY_DISABLED")), "1")

    def test_issue_83_anonymous_onboarding_routes_return_404(self):
        """Issue #83 / QA-004 / D-12: Anonymous onboarding routes removed, must return 404."""
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "attacker@evil.com", "role": "platform_admin"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response2 = self.client.post(
            "/api/v1/auth/verify/", {"token": "123"}, format="json"
        )
        self.assertEqual(response2.status_code, status.HTTP_404_NOT_FOUND)

    def test_issue_83_unverified_account_login_rejected(self):
        """Issue #83: Unverified users cannot log in."""
        unverified_user = User.objects.create_user(
            email="unverified@bncs.local",
            password="Password123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=False,
        )
        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": unverified_user.email, "password": "Password123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("verification", response.json().get("message", "").lower())

    def test_issue_84_admin_user_creation_hashes_password_and_superuser_guarded(self):
        """Issue #84: Admin form creation hashes password with pbkdf2 and denies superuser."""
        from apps.accounts.admin import CustomUserCreationForm

        form = CustomUserCreationForm(
            data={
                "email": "newadminuser@bncs.local",
                "role": Role.COMMERCIAL_ANALYST,
                "password1": "SecurePass123!",
                "password2": "SecurePass123!",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        created_user = form.save()
        self.assertTrue(created_user.password.startswith("pbkdf2_"))
        self.assertTrue(created_user.check_password("SecurePass123!"))
        self.assertFalse(created_user.is_superuser)

    def test_issue_85_delete_user_returns_405_and_preserves_row(self):
        """Issue #85: DELETE /api/v1/auth/users/{id}/ returns 405 Method Not Allowed and preserves row."""
        self.client.force_login(self.admin)
        target_user = User.objects.create_user(
            email="victim@bncs.local",
            password="Password123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        url = f"/api/v1/auth/users/{target_user.id}/"
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        # Ensure row remains in database
        self.assertTrue(User.objects.filter(id=target_user.id).exists())

    def test_issue_86_analyst_cannot_mark_evidence_verified_via_patch(self):
        """Issue #86 / AC-06: Commercial Analyst cannot mark evidence verified via plain PATCH."""
        from apps.registry.models import EvidenceItem, Supplier

        supplier = Supplier.objects.create(
            legal_name="Test Supplier", country_of_registration="IN"
        )
        evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="gst_certificate",
            document_name="GSTIN Cert",
            review_status="unreviewed",
        )
        self.client.force_login(self.analyst)
        # Plain PATCH attempt
        response = self.client.patch(
            f"/api/v1/evidence/{evidence.id}/",
            {"review_status": "verified"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        evidence.refresh_from_db()
        # Value must NOT have changed to verified
        self.assertNotEqual(evidence.review_status, "verified")

        # NEW-27 (v2.2 §4.2, §7.1): a Reviewer calling /verify/ is denied with 403;
        # the Analyst records conditions through /verify/ (with a reason), never by PATCH.
        self.client.force_login(self.reviewer)
        verify_response = self.client.post(
            f"/api/v1/evidence/{evidence.id}/verify/",
            {
                "reason": "Reviewer attempting verification",
                "condition": "official_source_checked",
            },
            format="json",
        )
        self.assertEqual(verify_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_issue_86_analyst_can_verify_evidence_with_audit(self):
        """Issue #86, NEW-27 / v2.2 §7.1: the Analyst records the condition with a mandatory reason and audit trail."""
        from apps.registry.models import EvidenceItem, Supplier

        supplier = Supplier.objects.create(
            legal_name="Test Supplier 2", country_of_registration="IN"
        )
        evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="gacc_registration",
            document_name="GACC Decree 248",
            review_status="unreviewed",
        )
        self.client.force_login(self.analyst)

        # Missing reason must fail with 400
        fail_response = self.client.post(
            f"/api/v1/evidence/{evidence.id}/verify/", {}, format="json"
        )
        self.assertEqual(fail_response.status_code, status.HTTP_400_BAD_REQUEST)

        # Valid verification with reason
        response = self.client.post(
            f"/api/v1/evidence/{evidence.id}/verify/",
            {
                "reason": "Official GACC Single Window Checked",
                "condition": "official_source_checked",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        evidence.refresh_from_db()
        self.assertEqual(evidence.review_status, "official_source_checked")
        self.assertTrue(
            AuditEvent.objects.filter(
                action="verify", object_id=str(evidence.id)
            ).exists()
        )

    def test_issue_87_logins_and_diffs_are_audited(self):
        """Issue #87 / AC-23 / §14.1: Login success, login failure, and update diffs are audited."""
        # 1. Successful login
        self.client.post(
            "/api/v1/auth/login/",
            {"email": self.analyst.email, "password": "AnalystPassword123!"},
            format="json",
        )
        self.assertTrue(
            AuditEvent.objects.filter(
                action="login", outcome="success", actor=self.analyst
            ).exists()
        )

        # 2. Failed login (password wrong)
        self.client.post(
            "/api/v1/auth/login/",
            {"email": self.analyst.email, "password": "BadPassword123!"},
            format="json",
        )
        self.assertTrue(
            AuditEvent.objects.filter(action="login", outcome="failure").exists()
        )

        # 3. Denied action
        self.client.force_login(self.analyst)
        denied_resp = self.client.get("/api/v1/auth/users/")
        self.assertEqual(denied_resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="denied", outcome="denied", actor=self.analyst
            ).exists()
        )

        # 4. Supplier update has non-empty before/after diff in changes
        from apps.registry.models import Supplier

        supplier = Supplier.objects.create(
            legal_name="Initial Name", country_of_registration="IN"
        )
        self.client.patch(
            f"/api/v1/suppliers/{supplier.id}/",
            {"legal_name": "Updated Name"},
            format="json",
        )
        update_event = AuditEvent.objects.filter(
            action="update", object_id=str(supplier.id)
        ).first()
        self.assertIsNotNone(update_event)
        self.assertIn("legal_name", update_event.changes)
        self.assertEqual(update_event.changes["legal_name"]["before"], "Initial Name")
        self.assertEqual(update_event.changes["legal_name"]["after"], "Updated Name")


class PR109ReviewFollowUpTests(TestCase):
    """
    PR #109 review follow-ups: M1/M2 audit metadata, CodeRabbit #1-#4, m1-m3, m6, #85 Allow header.
    All accounts are synthetic.
    """

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="pr109-admin@bncs.local",
            password="AdminPassword123!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=True,
        )
        self.analyst = User.objects.create_user(
            email="pr109-analyst@bncs.local",
            password="AnalystPassword123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )

    # --- M1 / CodeRabbit #3-#4: failed-login audit -------------------------------------

    def test_failed_login_audit_keeps_attempted_email(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": "  PR109-Analyst@BNCS.local ", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        event = AuditEvent.objects.get(action="login", outcome="failure")
        self.assertEqual(event.object_type, "login")
        self.assertEqual(event.object_id, "pr109-analyst@bncs.local")
        self.assertEqual(event.changes, {"attempted_email": "pr109-analyst@bncs.local"})
        self.assertEqual(
            event.reason, "Failed login attempt: Invalid email or password."
        )
        self.assertNotIn("WrongPassword", str(event.changes) + event.reason)
        self.assertNotIn("ErrorDetail", event.reason)

    def test_failed_login_with_non_string_email_returns_400_and_is_audited(self):
        payloads = [
            {"email": None, "password": "x"},
            {"email": 123, "password": "x"},
            {"email": ["a@b.c"], "password": "x"},
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                before = AuditEvent.objects.filter(
                    action="login", outcome="failure"
                ).count()
                response = self.client.post(
                    "/api/v1/auth/login/", payload, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                events = AuditEvent.objects.filter(
                    action="login", outcome="failure"
                ).order_by("-timestamp")
                self.assertEqual(events.count(), before + 1)
                event = events.first()
                self.assertEqual(
                    (event.object_type, event.object_id), ("login", "unknown")
                )
                self.assertEqual(event.changes, {"attempted_email": None})
                self.assertTrue(event.reason.startswith("Failed login attempt: email:"))

    def test_failed_login_with_non_object_body_returns_400_and_is_audited(self):
        response = self.client.post(
            "/api/v1/auth/login/", ["not", "an", "object"], format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        event = AuditEvent.objects.get(action="login", outcome="failure")
        self.assertEqual(event.object_id, "unknown")

    # --- M2: 403 denial audit ------------------------------------------------------------

    def test_denied_request_audit_records_access_control_metadata(self):
        self.client.force_login(self.analyst)
        response = self.client.get("/api/v1/auth/users/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        event = AuditEvent.objects.get(action="denied", actor=self.analyst)
        self.assertEqual(event.object_type, "access_control")
        self.assertEqual(event.object_id, "/api/v1/auth/users/")
        self.assertEqual(
            event.changes, {"method": "GET", "path": "/api/v1/auth/users/"}
        )
        self.assertEqual(event.outcome, "denied")

    # --- CodeRabbit #2: Django admin login applies the verification rule --------------

    def test_unverified_staff_admin_cannot_log_in_to_admin_site(self):
        from django.test import Client
        from django.urls import reverse

        User.objects.create_user(
            email="pr109-unverified-admin@bncs.local",
            password="AdminPassword123!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=False,
        )
        client = Client()
        response = client.post(
            reverse("admin:login"),
            {
                "username": "pr109-unverified-admin@bncs.local",
                "password": "AdminPassword123!",
            },
        )
        self.assertEqual(response.status_code, 200)  # form re-rendered with the error
        self.assertContains(response, "Account verification required")
        self.assertNotIn("_auth_user_id", client.session)

        ok = Client().post(
            reverse("admin:login"),
            {"username": self.admin.email, "password": "AdminPassword123!"},
        )
        self.assertEqual(ok.status_code, 302)

    # --- m6 / CodeRabbit #1: admin password change is audited -----------------------

    def test_admin_password_change_creates_audit_event_without_secrets(self):
        from django.test import Client
        from django.urls import reverse

        client = Client()
        client.force_login(self.admin)
        new_password = "Brand-New-Synthetic-Pass-9!"
        response = client.post(
            reverse("admin:auth_user_password_change", args=[self.analyst.pk]),
            {
                "usable_password": "true",
                "password1": new_password,
                "password2": new_password,
            },
        )
        self.assertEqual(
            response.status_code,
            302,
            getattr(response, "context", None) and response.context.get("form").errors,
        )
        self.analyst.refresh_from_db()
        self.assertTrue(self.analyst.check_password(new_password))

        event = AuditEvent.objects.get(
            action="admin_password_change", object_id=str(self.analyst.pk)
        )
        self.assertEqual(event.actor, self.admin)
        serialized = str(event.changes) + event.reason
        self.assertNotIn(new_password, serialized)
        self.assertNotIn(self.analyst.password, serialized)
        self.assertNotIn("pbkdf2", serialized)

    def test_failed_admin_password_change_is_not_audited(self):
        from django.test import Client
        from django.urls import reverse

        client = Client()
        client.force_login(self.admin)
        response = client.post(
            reverse("admin:auth_user_password_change", args=[self.analyst.pk]),
            {
                "usable_password": "true",
                "password1": "Mismatch-One-1!",
                "password2": "Mismatch-Two-2!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            AuditEvent.objects.filter(action="admin_password_change").exists()
        )

    # --- m3 + guards: UserAdmin.save_model called directly ---------------------------

    def _save_model(self, obj, changed_data, change=True, actor=None):
        from types import SimpleNamespace

        from django.contrib import admin
        from django.test import RequestFactory

        from apps.accounts.admin import UserAdmin

        request = RequestFactory().post("/admin/")
        request.user = actor or self.admin
        form = SimpleNamespace(
            changed_data=changed_data,
            initial={name: "old" for name in changed_data},
            cleaned_data={name: getattr(obj, name, None) for name in changed_data},
        )
        UserAdmin(User, admin.site).save_model(request, obj, form, change)

    def test_save_model_preserves_existing_superuser(self):
        superuser = User.objects.create_superuser(
            email="pr109-root@bncs.local", password="RootPassword123!"
        )
        superuser.first_name = "Root"
        self._save_model(superuser, ["first_name"], actor=superuser)
        superuser.refresh_from_db()
        self.assertTrue(superuser.is_superuser)
        self.assertEqual(superuser.first_name, "Root")

    def test_save_model_never_grants_superuser(self):
        self.analyst.is_superuser = True  # e.g. a tampered form value
        self._save_model(self.analyst, ["first_name"])
        self.analyst.refresh_from_db()
        self.assertFalse(self.analyst.is_superuser)

        new_user = User(
            email="pr109-new@bncs.local",
            role=Role.COMMERCIAL_ANALYST,
            is_superuser=True,
        )
        self._save_model(new_user, ["email", "role"], change=False)
        self.assertFalse(User.objects.get(email="pr109-new@bncs.local").is_superuser)

    def test_save_model_blocks_self_role_change_and_self_deactivation(self):
        from django.core.exceptions import PermissionDenied as DjangoPermissionDenied

        self.admin.role = Role.REVIEWER
        with self.assertRaises(DjangoPermissionDenied):
            self._save_model(self.admin, ["role"])
        self.admin.refresh_from_db()
        self.admin.is_active = False
        with self.assertRaises(DjangoPermissionDenied):
            self._save_model(self.admin, ["is_active"])
        self.admin.refresh_from_db()
        self.assertEqual(
            (self.admin.role, self.admin.is_active), (Role.PLATFORM_ADMIN, True)
        )

    def test_save_model_records_audit_event(self):
        self.analyst.first_name = "Renamed"
        self._save_model(self.analyst, ["first_name", "password"])
        event = AuditEvent.objects.get(
            action="admin_update", object_id=str(self.analyst.pk)
        )
        self.assertEqual(event.actor, self.admin)
        self.assertIn("first_name", event.changes)
        self.assertNotIn("password", event.changes)

    # --- m1: POST /api/v1/auth/users/ ---------------------------------------------

    def test_admin_can_create_user_via_api_with_audit(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            "/api/v1/auth/users/",
            {
                "email": "New.Reviewer@BNCS.local",
                "password": "Synthetic-Pass-77!",
                "role": Role.REVIEWER,
            },
            format="json",
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        created = User.objects.get(email="new.reviewer@bncs.local")
        self.assertTrue(created.check_password("Synthetic-Pass-77!"))
        event = AuditEvent.objects.get(action="create", object_id=str(created.pk))
        self.assertEqual(event.actor, self.admin)

    def test_non_admin_cannot_create_user_via_api(self):
        self.client.force_login(self.analyst)
        response = self.client.post(
            "/api/v1/auth/users/",
            {"email": "x@bncs.local", "password": "Synthetic-Pass-77!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(User.objects.filter(email="x@bncs.local").exists())

    def test_duplicate_email_differing_only_in_case_returns_400(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            "/api/v1/auth/users/",
            {"email": "PR109-Analyst@BNCS.local", "password": "Synthetic-Pass-77!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.json()["field_errors"])
        self.assertEqual(
            User.objects.filter(email__iexact="pr109-analyst@bncs.local").count(), 1
        )

    # --- m2: API self-edit guards -----------------------------------------------------

    def test_admin_cannot_change_own_role_or_deactivate_self_via_patch(self):
        self.client.force_login(self.admin)
        url = f"/api/v1/auth/users/{self.admin.pk}/"
        for payload in ({"role": Role.REVIEWER}, {"is_active": False}):
            with self.subTest(payload=payload):
                response = self.client.patch(url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.admin.refresh_from_db()
        self.assertEqual(
            (self.admin.role, self.admin.is_active), (Role.PLATFORM_ADMIN, True)
        )

        # Editing one's own name is still allowed; editing another user's role is allowed.
        self.assertEqual(
            self.client.patch(url, {"first_name": "Ada"}, format="json").status_code,
            status.HTTP_200_OK,
        )
        other = self.client.patch(
            f"/api/v1/auth/users/{self.analyst.pk}/",
            {"role": Role.REVIEWER},
            format="json",
        )
        self.assertEqual(other.status_code, status.HTTP_200_OK)
        event = AuditEvent.objects.get(action="update", object_id=str(self.analyst.pk))
        self.assertEqual(
            event.changes["role"],
            {"before": Role.COMMERCIAL_ANALYST, "after": Role.REVIEWER},
        )

    # --- #85 nit: DELETE is not advertised -------------------------------------------

    def test_delete_user_returns_405_with_allow_header_without_delete(self):
        self.client.force_login(self.admin)
        response = self.client.delete(f"/api/v1/auth/users/{self.analyst.pk}/")
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(response.json()["code"], "method_not_allowed")
        self.assertNotIn("DELETE", response["Allow"])
        self.assertTrue(User.objects.filter(pk=self.analyst.pk).exists())


class Week7RetestAndHardeningTests(TestCase):
    """
    Week 7 formal retests for merged PRs #110, #113, #116, #118, #123, #126, #132.
    All fixtures are synthetic. Uses setUpTestData to limit PBKDF2 hashing overhead.
    """

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            email="w7-admin@bncs.local",
            password="AdminPassword123!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=True,
        )
        cls.analyst = User.objects.create_user(
            email="w7-analyst@bncs.local",
            password="AnalystPassword123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        cls.reviewer = User.objects.create_user(
            email="w7-reviewer@bncs.local",
            password="ReviewerPassword123!",
            role=Role.REVIEWER,
            is_verified=True,
        )

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_sec_34_new25_assessment_evidence_condition_audit_and_no_delete(self):
        """SEC-TEST-33 (NEW-25, #118): Edits need change_reason; DELETE -> 405."""
        from apps.readiness.models import AssessmentEvidence, EvidenceCondition

        supplier = Supplier.objects.create(
            legal_name="NEW-25 Synthetic Supplier",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.DRAFT,
            created_by=self.analyst,
        )
        evidence = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-06",
            document_name="Export License",
            evidence_condition=EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
        )

        self.client.force_login(self.analyst)
        url = f"/api/v1/assessment-evidence/{evidence.id}/"

        # Changing condition without change_reason must be rejected with 400
        missing_reason = self.client.patch(
            url,
            {"evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED},
            format="json",
        )
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("change_reason", missing_reason.json().get("field_errors", {}))
        evidence.refresh_from_db()
        self.assertEqual(
            evidence.evidence_condition,
            EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
        )

        # Changing condition with change_reason writes an atomic AuditEvent diff
        ok_resp = self.client.patch(
            url,
            {
                "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "change_reason": "Checked against DGFT portal during Week 7 retest.",
            },
            format="json",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK, ok_resp.content)
        evidence.refresh_from_db()
        self.assertEqual(
            evidence.evidence_condition,
            EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
        )

        event = AuditEvent.objects.filter(
            action="update",
            object_type="assessmentevidence",
            object_id=str(evidence.id),
        ).first()
        self.assertIsNotNone(event)
        self.assertEqual(event.actor, self.analyst)
        self.assertIn("Week 7 retest", event.reason)
        self.assertEqual(
            event.changes.get("evidence_condition"),
            {
                "before": EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
                "after": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
            },
        )

        # Evidence history must never be deleted (v2.2 §4.2)
        del_resp = self.client.delete(url)
        self.assertEqual(del_resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertTrue(AssessmentEvidence.objects.filter(id=evidence.id).exists())

    @requires_repo_checkout
    def test_sec_35_pr126_frontend_auth_headers_and_ui_closures(self):
        """SEC-TEST-34 (PR #113, #126, #132): CSP, demo removal, redirect, NEW-02/07."""
        from pathlib import Path

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        fe_root = repo_root / "frontend"

        # NEW-07: middleware.ts remains absent (TD-10)
        self.assertFalse((fe_root / "src" / "middleware.ts").exists())

        # ISSUE-022/023: layout removes demo bypass and redirects to login
        layout_path = fe_root / "src" / "app" / "(workspace)" / "layout.tsx"
        layout_src = layout_path.read_text(encoding="utf-8")
        for forbidden in (
            "FALLBACK_DEMO_USER",
            "demo-session",
            "NEXT_PUBLIC_DEMO_MODE",
        ):
            self.assertNotIn(forbidden, layout_src)
        self.assertIn("/login?next=", layout_src)

        # ISSUE-024: login page uses sanitizeNextUrl rejecting external/backslash URLs
        redirect_path = fe_root / "src" / "lib" / "auth" / "redirect.ts"
        login_path = fe_root / "src" / "app" / "login" / "page.tsx"
        redirect_src = redirect_path.read_text(encoding="utf-8")
        login_src = login_path.read_text(encoding="utf-8")
        self.assertIn("export function sanitizeNextUrl", redirect_src)
        self.assertIn("INTERNAL_BASE", redirect_src)
        self.assertIn("sanitizeNextUrl", login_src)

        # ISSUE-028: next.config.ts serves CSP, COOP, X-DNS-Prefetch-Control
        next_cfg = (fe_root / "next.config.ts").read_text(encoding="utf-8")
        prod_eval_guard = (
            'process.env.NODE_ENV === "production" ? "" : " \'unsafe-eval\'"'
        )
        for directive in (
            "Content-Security-Policy",
            "default-src 'self'",
            "connect-src 'self'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            prod_eval_guard,
            "Cross-Origin-Opener-Policy",
            "X-DNS-Prefetch-Control",
            "X-Frame-Options",
            "X-Content-Type-Options",
        ):
            self.assertIn(directive, next_cfg)

        # NEW-02: prohibited Verified badges and readiness percentage shortcuts absent
        for rel_path, forbidden_text in (
            (
                ("src", "app", "(workspace)", "dashboard", "page.tsx"),
                "average_readiness",
            ),
            (
                ("src", "app", "(workspace)", "products", "page.tsx"),
                "Mandarin Translation Verified",
            ),
            (
                ("src", "app", "(workspace)", "matching", "page.tsx"),
                "Verified Manufacturer",
            ),
        ):
            src = (fe_root.joinpath(*rel_path)).read_text(encoding="utf-8")
            self.assertNotIn(forbidden_text, src)

    @requires_repo_checkout
    def test_sec_36_database_restore_and_trigger_evidence_present(self):
        """SEC-TEST-35 (ISSUE-032, ISSUE-042, R10): application DB restore and trigger proof.

        Points at the application database evidence (PR #176), not the standalone
        database/ project, so retiring database/ does not remove this check.
        """
        from pathlib import Path

        repo_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        data_docs = repo_root / "docs" / "data"
        script = (data_docs / "check-backup-restore.sh").read_text(encoding="utf-8")
        evidence_doc = (data_docs / "application-restore-evidence.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("umask 077", script)
        self.assertIn("pg_restore --exit-on-error", script)
        for protected_table in ("audit_auditevent", "demand_buyerrequirementversion"):
            self.assertIn(protected_table, script)
            self.assertIn(protected_table, evidence_doc)
        self.assertIn("Refused by the trigger", evidence_doc)
        self.assertIn("TRUNCATE", evidence_doc)

    def test_sec_37_audit_policy_and_matching_engine_boundaries(self):
        """SEC-TEST-36 (PR #110): Audit history role scoping (AUDIT_FULL_VISIBILITY_ROLES)."""
        from apps.accounts.policy import (
            AUDIT_FULL_VISIBILITY_ROLES,
            sees_all_audit_events,
        )

        self.assertEqual(AUDIT_FULL_VISIBILITY_ROLES, [Role.PLATFORM_ADMIN])
        self.assertTrue(sees_all_audit_events(Role.PLATFORM_ADMIN))
        self.assertFalse(sees_all_audit_events(Role.COMMERCIAL_ANALYST))
        self.assertFalse(sees_all_audit_events(Role.REVIEWER))

        user_event = AuditEvent.objects.create(
            actor=self.admin,
            action="create",
            object_type="user",
            object_id=str(self.analyst.pk),
            outcome="success",
            reason="Provisioned analyst",
        )
        denial_event = AuditEvent.objects.create(
            actor=self.analyst,
            action="denied",
            object_type="access_control",
            object_id="/api/v1/auth/users/",
            outcome="denied",
            reason="Denied access test",
        )

        # Non-admins cannot discover user or access_control events in list or retrieve
        for non_admin in (self.analyst, self.reviewer):
            self.client.force_login(non_admin)
            listed = self.client.get("/api/v1/audit/events/")
            self.assertEqual(listed.status_code, status.HTTP_200_OK)
            listed_ids = {item["id"] for item in listed.json()["results"]}
            self.assertNotIn(str(user_event.id), listed_ids)
            self.assertNotIn(str(denial_event.id), listed_ids)
            user_detail = self.client.get(f"/api/v1/audit/events/{user_event.id}/")
            denial_detail = self.client.get(f"/api/v1/audit/events/{denial_event.id}/")
            self.assertEqual(user_detail.status_code, status.HTTP_404_NOT_FOUND)
            self.assertEqual(denial_detail.status_code, status.HTTP_404_NOT_FOUND)

        # Platform Admin can inspect all security audit categories
        self.client.force_login(self.admin)
        admin_events = self.client.get("/api/v1/audit/events/").json()["results"]
        admin_ids = {item["id"] for item in admin_events}
        self.assertIn(str(user_event.id), admin_ids)
        self.assertIn(str(denial_event.id), admin_ids)

    @requires_repo_checkout
    def test_sec_37b_matching_contract_tracks_engine_service_auth(self):
        """SEC-TEST-36 (ISSUE-048): MATCHING_CONTRACT.md tracks O-3 engine service auth transparently."""
        contract = (REPO_ROOT / "docs" / "ai" / "MATCHING_CONTRACT.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("O-3", contract)
        self.assertIn("X-Engine-Token", contract)


class ClosureVerificationSecurityTests(TestCase):
    """
    Close-out security retests for NEW-44, NEW-46, NEW-49, NEW-50, NEW-52, NEW-54,
    and NEW-40 / APR-43 lot/test-date controls on main. All fixtures are synthetic.
    """

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            email="closure-admin@bncs.local",
            password="AdminPassword123!",
            role=Role.PLATFORM_ADMIN,
            is_staff=True,
            is_verified=True,
        )
        cls.analyst = User.objects.create_user(
            email="closure-analyst@bncs.local",
            password="AnalystPassword123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        cls.reviewer = User.objects.create_user(
            email="closure-reviewer@bncs.local",
            password="ReviewerPassword123!",
            role=Role.REVIEWER,
            is_verified=True,
        )

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_sec_38_new44_new49_readiness_complete_review_controls(self):
        """SEC-TEST-37 (NEW-44, NEW-49, APR-47): complete-review blocks CR-05 blank or CR-14 defects."""
        from apps.readiness.models import AssessmentEvidence, EvidenceCondition
        from apps.registry.models import Product

        supplier = Supplier.objects.create(
            legal_name="APR-47 Security Supplier",
            country_of_registration="IN",
            supplier_type="manufacturer",
            created_by=self.analyst,
        )
        product = Product.objects.create(
            supplier=supplier,
            product_name="Organic Cumin Lot A",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            created_by=self.analyst,
        )
        cr06_ev_assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.DRAFT,
            created_by=self.analyst,
        )
        other_criterion_ev = AssessmentEvidence.objects.create(
            assessment=cr06_ev_assessment,
            criterion_id="CR-06",
            document_name="Unrelated CR-06 Doc",
            evidence_condition=EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
        )

        # Case 1 (NEW-44): Blank CR-05 alone blocks ready_for_matching with field_errors["CR-05"]
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.UNDER_REVIEW,
            submitted_by=self.analyst,
            reviewer=self.reviewer,
            created_by=self.analyst,
            answers={
                "CR-05": {"response": ""},
                "CR-14": {"response": "No"},
            },
        )
        assessment.linked_products.add(product)
        complete_url = f"/api/v1/assessments/{assessment.id}/complete-review/"

        # Analyst cannot approve readiness
        self.client.force_login(self.analyst)
        self.assertEqual(
            self.client.post(
                complete_url,
                {
                    "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                    "reviewer_notes": "Analyst attempt",
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_login(self.reviewer)
        blocked_cr05 = self.client.post(
            complete_url,
            {
                "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                "reviewer_notes": "Attempt with blank CR-05 only",
            },
            format="json",
        )
        self.assertEqual(blocked_cr05.status_code, status.HTTP_400_BAD_REQUEST)
        cr05_errors = blocked_cr05.json()["field_errors"]
        self.assertIn("CR-05", cr05_errors)
        self.assertNotIn("CR-14", cr05_errors)
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.UNDER_REVIEW)

        # Case 2 (NEW-49): CR-05 valid; wrong-criterion CR-14 ref alone blocks with field_errors["CR-14"]
        assessment.answers = {
            "CR-05": {"response": "None"},
            "CR-14": {
                "response": "Yes",
                "assessment_evidence_id": str(other_criterion_ev.id),
            },
        }
        assessment.save(update_fields=["answers"])

        blocked_cr14_ref = self.client.post(
            complete_url,
            {
                "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                "reviewer_notes": "Attempt with unrelated CR-06 evidence reference",
            },
            format="json",
        )
        self.assertEqual(blocked_cr14_ref.status_code, status.HTTP_400_BAD_REQUEST)
        cr14_ref_errors = blocked_cr14_ref.json()["field_errors"]
        self.assertIn("CR-14", cr14_ref_errors)
        self.assertNotIn("CR-05", cr14_ref_errors)

        # Case 3 (NEW-49): Own CR-14 evidence with unresolved DISCREPANCY blocks with field_errors["CR-14"]
        cr14_ev = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            document_name="Lab Report CR-14",
            evidence_condition=EvidenceCondition.DISCREPANCY,
        )
        assessment.answers = {
            "CR-05": {"response": "None"},
            "CR-14": {
                "response": "Yes",
                "assessment_evidence_id": str(cr14_ev.id),
            },
        }
        assessment.save(update_fields=["answers"])

        blocked_cr14_disc = self.client.post(
            complete_url,
            {
                "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                "reviewer_notes": "Attempt with unresolved CR-14 discrepancy",
            },
            format="json",
        )
        self.assertEqual(blocked_cr14_disc.status_code, status.HTTP_400_BAD_REQUEST)
        cr14_disc_errors = blocked_cr14_disc.json()["field_errors"]
        self.assertIn("CR-14", cr14_disc_errors)
        self.assertNotIn("CR-05", cr14_disc_errors)

        # Resolve CR-14 discrepancy with mandatory audited reason (Analyst edits evidence)
        self.client.force_login(self.analyst)
        resolved = self.client.patch(
            f"/api/v1/assessment-evidence/{cr14_ev.id}/",
            {
                "evidence_condition": EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
                "change_reason": "Clarified certificate scope during APR-47 security test.",
            },
            format="json",
        )
        self.assertEqual(resolved.status_code, status.HTTP_200_OK)

        # Now independent Reviewer can mark Ready for Matching
        self.client.force_login(self.reviewer)
        ok_resp = self.client.post(
            complete_url,
            {
                "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                "reviewer_notes": "CR-05 and CR-14 verified.",
            },
            format="json",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK, ok_resp.content)
        assessment.refresh_from_db()
        self.assertEqual(
            assessment.readiness_outcome, ReadinessOutcome.READY_FOR_MATCHING
        )

    def test_sec_39_new46_gate_breaking_ready_edit_returns_to_draft_and_audits(self):
        """SEC-TEST-38 (NEW-46): gate-breaking Ready edit saves as Draft, bumps version, audits, blocks match."""
        from apps.demand.models import (
            BuyerRequirement,
            BuyerRequirementVersion,
            RequirementStatus,
        )

        req = BuyerRequirement.objects.create(
            buyer_organisation_name="BNCS Closure Buyer",
            requirement_title="Cumin Requirement NEW-46",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            quantity_value=10,
            quantity_unit="METRIC_TONNE",
            target_market="CN",
            delivery_location="Shanghai Port",
            product_specifications="Whole dried cumin seeds.",
            requirement_status=RequirementStatus.READY_FOR_MATCHING,
            created_by=self.analyst,
            owner=self.analyst,
        )
        BuyerRequirementVersion.record(req)
        req_url = f"/api/v1/requirements/{req.id}/"

        # Non-analysts cannot mutate requirement
        self.client.force_login(self.reviewer)
        self.assertEqual(
            self.client.patch(
                req_url, {"delivery_location": ""}, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Direct PATCH status injection still rejected
        self.client.force_login(self.analyst)
        inject_resp = self.client.patch(
            req_url,
            {"requirement_status": RequirementStatus.CLOSED, "version": req.version},
            format="json",
        )
        self.assertEqual(inject_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Gate-breaking material edit saves and demotes to Draft atomically
        patch_resp = self.client.patch(
            req_url,
            {"delivery_location": "", "version": req.version},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK, patch_resp.content)
        req.refresh_from_db()
        self.assertEqual(req.requirement_status, RequirementStatus.DRAFT)
        self.assertEqual(req.delivery_location, "")
        self.assertEqual(req.version, 2)
        self.assertTrue(
            BuyerRequirementVersion.objects.filter(requirement=req, version=2).exists()
        )
        event = AuditEvent.objects.filter(
            object_type="buyerrequirement",
            object_id=str(req.id),
            action="update",
        ).first()
        self.assertIsNotNone(event)
        self.assertEqual(
            event.changes.get("requirement_status"),
            {
                "before": RequirementStatus.READY_FOR_MATCHING,
                "after": RequirementStatus.DRAFT,
            },
        )

        # Demoted Draft requirement is blocked from starting a match run
        match_resp = self.client.post(
            "/api/v1/matching/runs/",
            {"requirement_id": str(req.id)},
            format="json",
        )
        self.assertEqual(match_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sec_40_new50_registry_version_tables_immutability_and_audit_policy(self):
        """SEC-TEST-39 (NEW-50, APR-46): SupplierVersion/ProductVersion append-only; auth audit isolation intact."""
        from django.core.exceptions import ValidationError as DjangoValidationError
        from django.db import DatabaseError, connection, transaction

        from apps.accounts.policy import BUSINESS_AUDIT_OBJECT_TYPES
        from apps.registry.models import ProductVersion, SupplierVersion

        self.client.force_login(self.analyst)
        sup_resp = self.client.post(
            "/api/v1/suppliers/",
            {
                "legal_name": "Versioned Security Supplier",
                "country_of_registration": "IN",
                "supplier_type": "manufacturer",
            },
            format="json",
        )
        self.assertEqual(
            sup_resp.status_code, status.HTTP_201_CREATED, sup_resp.content
        )
        sup_id = sup_resp.json()["id"]

        prod_resp = self.client.post(
            "/api/v1/products/",
            {
                "supplier": sup_id,
                "product_name": "Versioned Pepper",
                "product_category": "AGRICULTURE_FOOD",
                "product_type_code": "BLACK_PEPPER",
            },
            format="json",
        )
        self.assertEqual(
            prod_resp.status_code, status.HTTP_201_CREATED, prod_resp.content
        )
        prod_id = prod_resp.json()["id"]

        sup_v1 = SupplierVersion.objects.get(supplier_id=sup_id, version=1)
        prod_v1 = ProductVersion.objects.get(product_id=prod_id, version=1)

        with self.assertRaises(DjangoValidationError):
            sup_v1.content = {"tampered": True}
            sup_v1.save()
        with self.assertRaises(DjangoValidationError):
            sup_v1.delete()
        with self.assertRaises(DjangoValidationError):
            prod_v1.content = {"tampered": True}
            prod_v1.save()
        with self.assertRaises(DjangoValidationError):
            prod_v1.delete()

        # On PostgreSQL (CI / Compose), verify migration 0007 triggers block direct SQL mutations
        if connection.vendor == "postgresql":
            statements = (
                (
                    "UPDATE registry_supplierversion SET version = 99 WHERE id = %s",
                    sup_v1.pk,
                ),
                (
                    "DELETE FROM registry_supplierversion WHERE id = %s",
                    sup_v1.pk,
                ),
                (
                    "UPDATE registry_productversion SET version = 99 WHERE id = %s",
                    prod_v1.pk,
                ),
                (
                    "DELETE FROM registry_productversion WHERE id = %s",
                    prod_v1.pk,
                ),
            )
            for sql, row_id in statements:
                with (
                    self.assertRaises(DatabaseError),
                    transaction.atomic(),
                    connection.cursor() as cursor,
                ):
                    cursor.execute(sql, [row_id])

        # Verify allowlist includes version models but never exposes security events
        self.assertIn("supplierversion", BUSINESS_AUDIT_OBJECT_TYPES)
        self.assertIn("productversion", BUSINESS_AUDIT_OBJECT_TYPES)
        for hidden in ("user", "login", "access_control"):
            self.assertNotIn(hidden, BUSINESS_AUDIT_OBJECT_TYPES)

    def test_sec_41_new52_new54_stale_accept_blocked_and_dictionary_disabled(self):
        """SEC-TEST-40 (NEW-52, NEW-54, APR-14): stale ACCEPT rejected; dictionary v0.9.2 stays disabled by default."""
        import os
        from unittest.mock import patch

        from django.utils import timezone

        from ai_matching.core.config import dictionary_attributes_enabled
        from apps.demand.models import BuyerRequirement, RequirementStatus
        from apps.matching.models import MatchDisposition, MatchResult, MatchRun
        from apps.matching.schemas.matching_request import (
            CONTRACT_VERSION,
            RULES_VERSION,
        )
        from apps.matching.services.supplier_selector import (
            SUPPLIER_STATUS_MAPPING_VERSION,
        )
        from apps.registry.models import (
            Product,
            ProductVersion,
            SupplierStatus,
            SupplierVersion,
        )

        # NEW-54 / APR-14: dictionary attributes stay OFF by default until BNCS activates
        with patch.dict("os.environ", {}, clear=False):
            os.environ.pop("MATCHING_DICTIONARY_ENABLED", None)
            self.assertFalse(dictionary_attributes_enabled())

        supplier = Supplier.objects.create(
            legal_name="Stale Check Supplier",
            country_of_registration="IN",
            supplier_type="manufacturer",
            record_status=SupplierStatus.COMPLETE,
            created_by=self.analyst,
        )
        SupplierVersion.record(supplier)
        product = Product.objects.create(
            supplier=supplier,
            product_name="Stale Check Cumin",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            created_by=self.analyst,
        )
        ProductVersion.record(product)
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=WorkflowState.REVIEW_COMPLETE,
            readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
            submitted_by=self.analyst,
            reviewer=self.reviewer,
            created_by=self.analyst,
        )
        assessment.linked_products.add(product)
        req = BuyerRequirement.objects.create(
            buyer_organisation_name="Stale Check Buyer",
            requirement_title="Stale Check Requirement",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            quantity_value=5,
            quantity_unit="METRIC_TONNE",
            target_market="CN",
            delivery_location="Ningbo",
            product_specifications="Cleaned seeds",
            requirement_status=RequirementStatus.READY_FOR_MATCHING,
            created_by=self.analyst,
        )
        now = timezone.now()
        run = MatchRun.objects.create(
            requirement=req,
            requirement_version=req.version,
            status=MatchRun.Status.COMPLETED,
            engine="deterministic_rules",
            rules_version=RULES_VERSION,
            contract_version=CONTRACT_VERSION,
            supplier_status_mapping_version=SUPPLIER_STATUS_MAPPING_VERSION,
            evaluation_date=now.date(),
            started_at=now,
            finished_at=now,
        )
        result = MatchResult.objects.create(
            run=run,
            candidate_id=str(product.pk),
            supplier_id=str(supplier.pk),
            supplier_version=supplier.version,
            supplier_snapshot=SupplierVersion.objects.get(
                supplier=supplier, version=supplier.version
            ),
            product_version=product.version,
            product_snapshot=ProductVersion.objects.get(
                product=product, version=product.version
            ),
            assessment_id=str(assessment.pk),
            assessment_version=assessment.version,
            readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
            eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
        )

        # Mutate product after the run so snapshot is stale
        product.version += 1
        product.save(update_fields=["version"])

        self.client.force_login(self.reviewer)
        stale_accept = self.client.post(
            "/api/v1/matching/dispositions/",
            {
                "match_result": str(result.pk),
                "outcome": MatchDisposition.Outcome.ACCEPT_FOR_FOLLOW_UP,
                "reason": "Accept stale run",
            },
            format="json",
        )
        self.assertEqual(stale_accept.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(MatchDisposition.objects.exists())

        hold_resp = self.client.post(
            "/api/v1/matching/dispositions/",
            {
                "match_result": str(result.pk),
                "outcome": MatchDisposition.Outcome.HOLD_FOR_INFORMATION,
                "reason": "Holding stale evaluation for rerun.",
            },
            format="json",
        )
        self.assertEqual(hold_resp.status_code, status.HTTP_201_CREATED)

    def test_sec_42_new40_apr43_future_test_date_and_confirmed_lot_immutable(self):
        """SEC-TEST-41 (NEW-40, APR-43): future test_date refused; lot_number locked once failure confirmed."""
        from datetime import timedelta

        from django.utils import timezone

        from apps.demand.models import BuyerRequirement

        supplier = Supplier.objects.create(
            legal_name="Lab Security Supplier",
            country_of_registration="IN",
            created_by=self.analyst,
        )
        req = BuyerRequirement.objects.create(
            buyer_organisation_name="Lab Security Buyer",
            requirement_title="Lab Check",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            required_evidence=[
                {
                    "document_type": "LAB_REPORT",
                    "classification": "mandatory",
                    "verification": "source_check",
                    "declaration_permitted": False,
                }
            ],
            created_by=self.analyst,
        )
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()

        self.client.force_login(self.analyst)
        future_ev = self.client.post(
            "/api/v1/evidence/",
            {
                "subject_type": "supplier",
                "subject_id": str(supplier.pk),
                "document_type": "LAB_REPORT",
                "evidence_reference": "LAB-FUT-001",
                "test_date": tomorrow,
                "lot_number": "LOT-SEC-01",
            },
            format="json",
        )
        self.assertEqual(future_ev.status_code, status.HTTP_400_BAD_REQUEST)

        valid_resp = self.client.post(
            "/api/v1/evidence/",
            {
                "subject_type": "supplier",
                "subject_id": str(supplier.pk),
                "document_type": "LAB_REPORT",
                "evidence_reference": "LAB-OK-001",
                "test_date": timezone.localdate().isoformat(),
                "lot_number": "LOT-SEC-01",
            },
            format="json",
        )
        self.assertEqual(valid_resp.status_code, status.HTTP_201_CREATED)
        ev_id = valid_resp.json()["id"]

        confirm_url = f"/api/v1/evidence/{ev_id}/confirm-failure/"
        # Analyst denied on confirm-failure (Reviewer-only)
        self.assertEqual(
            self.client.post(
                confirm_url,
                {
                    "requirement_id": str(req.pk),
                    "criterion_id": "evidence:LAB_REPORT",
                    "reason": "Analyst forbidden",
                },
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Reviewer confirms failure on LOT-SEC-01
        self.client.force_login(self.reviewer)
        confirm_ok = self.client.post(
            confirm_url,
            {
                "requirement_id": str(req.pk),
                "criterion_id": "evidence:LAB_REPORT",
                "lot_number": "LOT-SEC-01",
                "reason": "Lab failed moisture verification for tested lot.",
            },
            format="json",
        )
        self.assertEqual(confirm_ok.status_code, status.HTTP_201_CREATED)

        # Changing lot_number after a confirmed failure is blocked (400)
        self.client.force_login(self.analyst)
        lot_tamper = self.client.patch(
            f"/api/v1/evidence/{ev_id}/",
            {"lot_number": "LOT-SEC-02"},
            format="json",
        )
        self.assertEqual(lot_tamper.status_code, status.HTTP_400_BAD_REQUEST)
