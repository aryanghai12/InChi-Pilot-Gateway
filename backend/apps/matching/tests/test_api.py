"""
M6 match-run API (IF-08): POST/GET /api/v1/matching/runs/ and POST .../{id}/retry/.

Covers per-role access (policy "match_run", UNAPPROVED D-09), completed and failed runs (D-26),
blocked preconditions (v2.2 AC-12, v1.3-C4), version conflicts, the CFG-05 / v1.3-C1 prefilter
report (NEW-31), retry independence and immutability (AC-21), filters and query counts.
The rules engine is replaced by a stub that answers each request it receives.

All users and records are synthetic.
"""

import uuid
from decimal import Decimal
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.matching.exceptions.matching_exceptions import MatchingEngineConnectionError
from apps.matching.models import MatchRun
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services.matching_service import SAFE_FAILURE_MESSAGE
from apps.matching.tests.helpers import eligible_result, engine_success_response
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import Product, Supplier, SupplierStatus

RUNS = "/api/v1/matching/runs/"
ENGINE_FACTORY = (
    "apps.matching.services.matching_service.AIEngineClient.from_environment"
)
ENGINE_SECRET_TEXT = (
    "connect to http://matching:8001 refused (synthetic internal detail)"
)


class _RulesEngineStub:
    """Answers every candidate ELIGIBLE, echoing the request's IDs and versions; or raises."""

    def __init__(self, error=None):
        self.error, self.requests = error, []

    def match(self, request):
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        results = [
            eligible_result(
                candidate_id=c.candidate_id,
                supplier_id=c.supplier_id,
                supplier_version=c.supplier_version,
                product_version=c.product_version,
                assessment_id=c.assessment_id,
                assessment_version=c.assessment_version,
                readiness_outcome=c.readiness_outcome,
            )
            for c in request.candidates
        ]
        body = engine_success_response(
            requirement_id=request.requirement.requirement_id,
            requirement_version=request.requirement.requirement_version,
            evaluation_date=request.evaluation_date,
            results=results,
            metrics={
                "candidates_received": len(results),
                "eligible": len(results),
                "information_required": 0,
                "not_eligible": 0,
            },
        )
        return MatchingResponsePayload.from_dict(body)


class MatchRunApiBase(TestCase):
    def setUp(self):
        self.users = {
            role: User.objects.create_user(
                email=f"mr-{role}@example.test",
                password="Synthetic-Pass-6!",
                role=role,
                is_verified=True,
            )
            for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        }
        self.analyst = self.users[Role.COMMERCIAL_ANALYST]
        self.product = self.make_candidate("Synthetic Cumin Exports", "Cumin seeds")
        self.requirement = self.make_requirement()
        self.engine = _RulesEngineStub()
        engine_patch = patch(ENGINE_FACTORY, side_effect=lambda: self.engine)
        engine_patch.start()
        self.addCleanup(engine_patch.stop)

    def make_candidate(self, supplier_name, product_name, *, ready=True, link=True):
        supplier = Supplier.objects.create(
            legal_name=supplier_name,
            country_of_registration="IN",
            supplier_type="manufacturer",
            record_status=SupplierStatus.COMPLETE,
        )
        product = Product.objects.create(
            supplier=supplier,
            product_name=product_name,
            product_category="Agriculture and Food",
            product_type_code="CUMIN_SEEDS",
            origin="IN",
        )
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            created_by=self.analyst,
            workflow_state=WorkflowState.REVIEW_COMPLETE,
            readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING
            if ready
            else ReadinessOutcome.INFORMATION_REQUIRED,
        )
        if link:
            assessment.linked_products.add(product)
        return product

    def make_requirement(self, **overrides):
        values = {
            "buyer_organisation_name": "Synthetic China Buyer",
            "requirement_title": "Synthetic cumin seeds",
            "target_market": "CN",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "Cumin seeds; whole; machine cleaned",
            "quantity_value": Decimal(20),
            "quantity_unit": "MT",
            "delivery_location": "Shanghai, China",
            "requirement_status": RequirementStatus.READY_FOR_MATCHING,
            "required_evidence": [
                {
                    "document_name": "PHYTOSANITARY_CERTIFICATE",
                    "is_mandatory": True,
                    "verification": "presence",
                    "declaration_permitted": False,
                }
            ],
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        return BuyerRequirement.objects.create(**values)

    def client_as(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_login(user)
        return client

    def start(self, requirement=None, user=None, **extra):
        payload = {"requirement_id": str((requirement or self.requirement).pk), **extra}
        return self.client_as(user or self.analyst).post(RUNS, payload, format="json")

    def retry(self, run_id, user=None, **payload):
        return self.client_as(user or self.analyst).post(
            f"{RUNS}{run_id}/retry/", payload, format="json"
        )

    def run_events(self):
        return AuditEvent.objects.filter(action="match_run")


class MatchRunAccessTests(MatchRunApiBase):
    """Per-role allow / deny on every endpoint (policy "match_run", UNAPPROVED D-09)."""

    def test_anonymous_gets_401_everywhere(self):
        run_id = self.start().json()["id"]
        anonymous = self.client_as(None)
        for method, url in (
            ("get", RUNS),
            ("get", f"{RUNS}{run_id}/"),
            ("post", RUNS),
            ("post", f"{RUNS}{run_id}/retry/"),
        ):
            with self.subTest(method=method, url=url):
                response = getattr(anonymous, method)(
                    url, {"requirement_id": str(self.requirement.pk)}, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_every_role_reads_analyst_and_reviewer_run_and_retry(self):
        run_id = self.start().json()["id"]
        for role, user in self.users.items():
            may_run = role in (Role.COMMERCIAL_ANALYST, Role.REVIEWER)
            with self.subTest(role=role):
                client = self.client_as(user)
                self.assertEqual(client.get(RUNS).status_code, status.HTTP_200_OK)
                self.assertEqual(
                    client.get(f"{RUNS}{run_id}/").status_code, status.HTTP_200_OK
                )
                expected = (
                    status.HTTP_201_CREATED if may_run else status.HTTP_403_FORBIDDEN
                )
                self.assertEqual(self.start(user=user).status_code, expected)
                self.assertEqual(self.retry(run_id, user=user).status_code, expected)

    def test_admin_denial_creates_no_run(self):
        before = MatchRun.objects.count()
        self.assertEqual(
            self.start(user=self.users[Role.PLATFORM_ADMIN]).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(MatchRun.objects.count(), before)


class MatchRunCreateTests(MatchRunApiBase):
    """M6-AC1..AC4, AC-18: a completed run is stored with its versions, results and audit event."""

    def test_completed_run_is_stored_and_returned(self):
        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(
            (body["run_id"], body["requirement_id"]),
            (body["id"], str(self.requirement.pk)),
        )
        self.assertEqual(
            (body["requirement_version"], body["requirement_title"]),
            (1, "Synthetic cumin seeds"),
        )
        self.assertEqual(body["actor"], str(self.analyst.pk))
        self.assertEqual(
            (body["candidates_submitted"], body["candidates_eligible"]), (1, 1)
        )
        self.assertEqual(body["error_reference"], "")
        self.assertTrue(body["rules_version"])
        [result] = body["results"]
        self.assertEqual(result["eligibility_result"], "ELIGIBLE")
        self.assertEqual(result["candidate_id"], str(self.product.pk))
        self.assertTrue(result["mandatory_findings"])
        # AC-18: the exact candidate inputs, including the product-linked assessment (v1.3-C1).
        [versions] = body["input_versions"]
        assessment = ReadinessAssessment.objects.get(linked_products=self.product)
        self.assertEqual(
            (versions["candidate_id"], versions["assessment_id"]),
            (str(self.product.pk), str(assessment.pk)),
        )
        run = MatchRun.objects.get(pk=body["id"])
        self.assertEqual(
            (run.status, run.results.count(), run.actor), ("completed", 1, self.analyst)
        )
        event = self.run_events().get(object_id=body["id"])
        self.assertEqual(event.outcome, "success")

    def test_edited_requirement_cannot_be_matched_until_ready_again(self):
        # ISSUE-008: a material edit returns the requirement to Draft.
        url = f"/api/v1/requirements/{self.requirement.pk}/"
        client = self.client_as(self.analyst)
        edited = client.patch(url, {"quantity_value": "25.00"}, format="json")
        self.assertEqual(edited.json()["requirement_status"], "draft", edited.content)

        blocked = self.start()
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(MatchRun.objects.exists())
        self.assertEqual(self.engine.requests, [])

        ready = client.post(f"{url}mark-ready/")
        self.assertEqual(ready.status_code, status.HTTP_200_OK, ready.content)
        run = self.start()
        self.assertEqual(run.status_code, status.HTTP_201_CREATED, run.content)
        self.assertEqual(run.json()["requirement_version"], 3)

    def test_engine_failure_is_a_stored_failed_run_with_a_safe_message(self):
        self.engine = _RulesEngineStub(
            error=MatchingEngineConnectionError(ENGINE_SECRET_TEXT)
        )
        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        body = response.json()
        self.assertEqual(body["status"], "failed")
        self.assertEqual(body["results"], [])
        self.assertEqual(body["error_message"], SAFE_FAILURE_MESSAGE)
        self.assertEqual(body["error_code"], "matching_engine_unavailable")
        self.assertTrue(body["error_reference"])
        self.assertNotIn("matching:8001", response.content.decode())
        self.assertNotIn("Traceback", response.content.decode())
        # D-26: versions kept, audited with the error reference, no eligibility result.
        self.assertEqual(body["requirement_version"], 1)
        self.assertEqual(len(body["input_versions"]), 1)
        self.assertEqual(body["candidates_eligible"], 0)
        event = self.run_events().get(object_id=body["id"])
        self.assertEqual(event.outcome, "failure")
        self.assertIn(body["error_reference"], event.reason)

    def test_blocked_preconditions_return_400_and_create_nothing(self):
        cases = {
            "draft": self.make_requirement(requirement_status=RequirementStatus.DRAFT),
            "closed": self.make_requirement(
                requirement_status=RequirementStatus.CLOSED
            ),
            "readiness blockers": self.make_requirement(delivery_location=""),
            "inactive category (v1.3-C4)": self.make_requirement(
                product_category="Textiles"
            ),
        }
        for case, requirement in cases.items():
            with self.subTest(case=case):
                response = self.start(requirement)
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST, response.content
                )
                body = response.json()
                self.assertEqual(body["code"], "validation_error")
                self.assertIn("requirement_id", body["field_errors"])
        self.assertFalse(MatchRun.objects.exists())
        self.assertFalse(self.run_events().exists())
        self.assertEqual(self.engine.requests, [])

    def test_input_errors(self):
        cases = (
            ({}, status.HTTP_400_BAD_REQUEST, "validation_error"),
            (
                {"requirement_id": "not-a-uuid"},
                status.HTTP_400_BAD_REQUEST,
                "validation_error",
            ),
            (
                {"requirement_id": str(uuid.uuid4())},
                status.HTTP_404_NOT_FOUND,
                "not_found",
            ),
            (
                {"requirement_id": str(self.requirement.pk), "version": 0},
                status.HTTP_400_BAD_REQUEST,
                "validation_error",
            ),
        )
        for payload, expected_status, code in cases:
            with self.subTest(payload=payload):
                response = self.client_as(self.analyst).post(
                    RUNS, payload, format="json"
                )
                self.assertEqual(
                    response.status_code, expected_status, response.content
                )
                self.assertEqual(response.json()["code"], code)
        self.assertFalse(MatchRun.objects.exists())

    def test_version_check(self):
        stale = self.start(version=2)
        self.assertEqual(stale.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(stale.json()["code"], "conflict")
        self.assertFalse(MatchRun.objects.exists())
        self.assertEqual(self.start(version=1).status_code, status.HTTP_201_CREATED)

    def test_prefilter_report_lists_excluded_candidates(self):
        # NEW-31 / CFG-05 / v1.3-C1: no assessment linked to this exact product, and one not ready.
        unlinked = self.make_candidate(
            "Synthetic Pepper Co", "Black pepper", link=False
        )
        not_ready = self.make_candidate(
            "Synthetic Spice Traders", "Cumin seeds", ready=False
        )
        body = self.start().json()
        excluded = {
            item["candidate_id"]: item["reason_code"]
            for item in body["excluded_candidates"]
        }
        self.assertEqual(
            excluded,
            {
                str(unlinked.pk): "no_review_complete_assessment",
                str(not_ready.pk): "assessment_not_ready_for_matching",
            },
        )
        self.assertEqual(body["candidates_not_included"], 2)
        self.assertEqual(
            [r["candidate_id"] for r in body["results"]], [str(self.product.pk)]
        )

    def test_candidate_loading_has_no_n_plus_one(self):
        def queries_for_one_run():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.start().status_code, status.HTTP_201_CREATED)
            return len(ctx)

        one_candidate = queries_for_one_run()
        for index in range(3):
            self.make_candidate(f"Synthetic Supplier {index}", f"Cumin seeds {index}")
        self.assertEqual(queries_for_one_run(), one_candidate)


class MatchRunRetryTests(MatchRunApiBase):
    """D-26 authorised retry: a new, independent run; the original is never changed (AC-21)."""

    def test_retry_after_failure_is_a_new_independent_run(self):
        self.engine = _RulesEngineStub(
            error=MatchingEngineConnectionError(ENGINE_SECRET_TEXT)
        )
        failed = self.start().json()
        self.engine = _RulesEngineStub()
        response = self.retry(failed["id"], user=self.users[Role.REVIEWER])
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        retried = response.json()
        self.assertNotEqual(retried["id"], failed["id"])
        self.assertEqual(
            (retried["status"], retried["requirement_id"]),
            ("completed", failed["requirement_id"]),
        )
        self.assertEqual(retried["actor"], str(self.users[Role.REVIEWER].pk))
        original = MatchRun.objects.get(pk=failed["id"])
        self.assertEqual(
            (original.status, original.error_reference, original.results.count()),
            ("failed", failed["error_reference"], 0),
        )
        self.assertEqual(MatchRun.objects.count(), 2)
        self.assertEqual(self.run_events().count(), 2)

    def test_retry_errors(self):
        run_id = self.start().json()["id"]
        self.assertEqual(
            self.retry(uuid.uuid4()).status_code, status.HTTP_404_NOT_FOUND
        )
        stale = self.retry(run_id, version=5)
        self.assertEqual(
            (stale.status_code, stale.json()["code"]),
            (status.HTTP_409_CONFLICT, "conflict"),
        )
        # The requirement was closed after the first run: the retry is blocked and stores nothing.
        BuyerRequirement.objects.filter(pk=self.requirement.pk).update(
            requirement_status=RequirementStatus.CLOSED
        )
        blocked = self.retry(run_id)
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(MatchRun.objects.count(), 1)


class MatchRunReadTests(MatchRunApiBase):
    """Read-only snapshots (AC-21), newest first, filters, and constant queries on list."""

    def test_runs_are_immutable(self):
        run_id = self.start().json()["id"]
        client = self.client_as(self.analyst)
        for method, url in (
            ("put", f"{RUNS}{run_id}/"),
            ("patch", f"{RUNS}{run_id}/"),
            ("delete", f"{RUNS}{run_id}/"),
            ("delete", RUNS),
        ):
            with self.subTest(method=method, url=url):
                response = getattr(client, method)(
                    url, {"status": "failed"}, format="json"
                )
                self.assertEqual(
                    response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
                )
        self.assertEqual(MatchRun.objects.get(pk=run_id).status, "completed")

    def test_list_is_newest_first_and_filterable(self):
        other = self.make_requirement(requirement_title="Synthetic second requirement")
        first = self.start().json()["id"]
        self.engine = _RulesEngineStub(
            error=MatchingEngineConnectionError(ENGINE_SECRET_TEXT)
        )
        failed = self.start(other).json()["id"]
        client = self.client_as(self.users[Role.REVIEWER])

        listed = client.get(RUNS).json()
        self.assertEqual(listed["count"], 2)
        self.assertEqual([r["id"] for r in listed["results"]], [failed, first])
        by_requirement = client.get(
            RUNS, {"requirement_id": str(self.requirement.pk)}
        ).json()
        self.assertEqual([r["id"] for r in by_requirement["results"]], [first])
        by_status = client.get(RUNS, {"status": "FAILED"}).json()
        self.assertEqual([r["id"] for r in by_status["results"]], [failed])

    def test_invalid_filters_return_400(self):
        client = self.client_as(self.analyst)
        for params, field in (
            ({"requirement_id": "abc"}, "requirement_id"),
            ({"status": "running"}, "status"),
        ):
            with self.subTest(params=params):
                response = client.get(RUNS, params)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.json()["field_errors"])

    def test_list_queries_do_not_grow_with_runs(self):
        client = self.client_as(self.analyst)

        def list_queries():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(client.get(RUNS).status_code, status.HTTP_200_OK)
            return len(ctx)

        self.start()
        one_run = list_queries()
        self.start()
        self.start()
        self.assertEqual(list_queries(), one_run)
