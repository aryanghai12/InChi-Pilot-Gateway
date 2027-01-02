"""
M7 dispositions API (DEP-04): /api/v1/matching/dispositions/ and MatchResult.current_disposition.

Covers M7-AC1 (Reviewer only), M7-AC2 (actor, time, outcome, reason, run and result IDs saved
and audited), M7-AC4 (never set automatically), M7-AC5 (Accept only for ELIGIBLE), D-26 (no
disposition on a failed run), append-only history (v2.2 AC-21: new versions supersede, PUT /
PATCH / DELETE give 405), atomic audit (ISSUE-006), filters, ordering and query counts.
Policy "disposition" is Reviewer-only (APR-03); outcome codes are decided (D-06).

All users and records are synthetic.
"""

import itertools
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.db import IntegrityError, connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework import status

from apps.accounts.models import Role
from apps.audit.models import AuditEvent
from apps.matching.models import MatchDisposition, MatchResult, MatchRun
from apps.matching.schemas.matching_request import CONTRACT_VERSION, RULES_VERSION
from apps.matching.tests.test_api import RUNS, MatchRunApiBase
from apps.readiness.models import (
    AssessmentEvidence,
    ReadinessAssessment,
    ReadinessOutcome,
    WorkflowState,
)
from apps.registry.models import EvidenceItem, ProductStatus

DISPOSITIONS = "/api/v1/matching/dispositions/"
ELIGIBLE = MatchResult.EligibilityResult.ELIGIBLE
INFORMATION_REQUIRED = MatchResult.EligibilityResult.INFORMATION_REQUIRED
NOT_ELIGIBLE = MatchResult.EligibilityResult.NOT_ELIGIBLE
ACCEPT = MatchDisposition.Outcome.ACCEPT_FOR_FOLLOW_UP
HOLD = MatchDisposition.Outcome.HOLD_FOR_INFORMATION
REJECT = MatchDisposition.Outcome.REJECT


class DispositionApiBase(MatchRunApiBase):
    def setUp(self):
        super().setUp()
        self.reviewer = self.users[Role.REVIEWER]
        run_id = self.start().json()["id"]
        self.run = MatchRun.objects.get(pk=run_id)
        self.eligible = self.run.results.get()
        self.assertEqual(self.eligible.eligibility_result, ELIGIBLE)

    def add_result(self, eligibility, run=None):
        return MatchResult.objects.create(
            run=run or self.run,
            candidate_id=str(uuid.uuid4()),
            supplier_id=str(uuid.uuid4()),
            eligibility_result=eligibility,
        )

    def failed_run(self):
        now = timezone.now()
        return MatchRun.objects.create(
            requirement=self.requirement,
            requirement_version=self.requirement.version,
            status=MatchRun.Status.FAILED,
            engine="rules",
            rules_version="v2.2-rules-r2",
            evaluation_date=now.date(),
            started_at=now,
            finished_at=now,
            error_reference="ERR-SYNTHETIC",
        )

    def decide(
        self,
        result=None,
        outcome=ACCEPT,
        reason="Synthetic decision reason.",
        user=None,
    ):
        payload = {
            "match_result": str((result or self.eligible).pk),
            "outcome": outcome,
            "reason": reason,
        }
        return self.client_as(user or self.reviewer).post(
            DISPOSITIONS, payload, format="json"
        )


class DispositionAccessTests(DispositionApiBase):
    """M7-AC1 and the read matrix (policy "disposition", APR-03)."""

    def test_anonymous_gets_401(self):
        disposition_id = self.decide().json()["id"]
        anonymous = self.client_as(None)
        self.assertEqual(
            anonymous.get(DISPOSITIONS).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(
            anonymous.get(f"{DISPOSITIONS}{disposition_id}/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        response = anonymous.post(
            DISPOSITIONS,
            {"match_result": str(self.eligible.pk), "outcome": HOLD, "reason": "x"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(MatchDisposition.objects.count(), 1)

    def test_only_the_reviewer_records_a_disposition(self):
        for role in (Role.COMMERCIAL_ANALYST, Role.PLATFORM_ADMIN):
            with self.subTest(role=role):
                response = self.decide(user=self.users[role])
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
                self.assertEqual(response.json()["code"], "permission_denied")
        self.assertFalse(MatchDisposition.objects.exists())
        self.assertEqual(self.decide().status_code, status.HTTP_201_CREATED)

    def test_every_role_reads_list_and_detail(self):
        disposition_id = self.decide().json()["id"]
        for role, user in self.users.items():
            with self.subTest(role=role):
                client = self.client_as(user)
                listed = client.get(DISPOSITIONS)
                self.assertEqual(listed.status_code, status.HTTP_200_OK)
                self.assertEqual(listed.json()["count"], 1)
                detail = client.get(f"{DISPOSITIONS}{disposition_id}/")
                self.assertEqual(detail.status_code, status.HTTP_200_OK)
                self.assertEqual(detail.json()["id"], disposition_id)

    def test_history_is_append_only_put_patch_delete_405(self):
        disposition_id = self.decide().json()["id"]
        url = f"{DISPOSITIONS}{disposition_id}/"
        for role, user in self.users.items():
            client = self.client_as(user)
            for method in ("put", "patch", "delete"):
                with self.subTest(role=role, method=method):
                    response = getattr(client, method)(
                        url, {"outcome": REJECT, "reason": "Overwrite"}, format="json"
                    )
                    self.assertEqual(
                        response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
                    )
        stored = MatchDisposition.objects.get()
        self.assertEqual(stored.outcome, ACCEPT)
        self.assertEqual(stored.reason, "Synthetic decision reason.")

    def test_dispositions_are_not_mounted_outside_matching(self):
        response = self.client_as(self.reviewer).get("/api/v1/dispositions/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(response["Content-Type"].startswith("application/json"))


class DispositionCreateTests(DispositionApiBase):
    def test_accept_eligible_candidate_is_saved_with_every_field_and_audited(self):
        response = self.decide(reason="  Meets every mandatory rule.  ")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.json())
        body = response.json()
        self.assertEqual(body["match_result"], str(self.eligible.pk))
        self.assertEqual(body["match_run_id"], str(self.run.pk))
        self.assertEqual(body["candidate_id"], self.eligible.candidate_id)
        self.assertEqual(body["requirement_id"], str(self.requirement.pk))
        self.assertEqual(body["outcome"], ACCEPT)
        self.assertEqual(body["outcome_label"], "Accept for Follow-up")
        self.assertEqual(body["reason"], "Meets every mandatory rule.")
        self.assertEqual(body["actor"], str(self.reviewer.pk))
        self.assertEqual(body["actor_email"], self.reviewer.email)
        self.assertEqual(body["version"], 1)
        self.assertIsNone(body["supersedes"])
        self.assertTrue(body["created_at"])

        stored = MatchDisposition.objects.get(pk=body["id"])
        self.assertEqual(stored.actor, self.reviewer)
        event = AuditEvent.objects.get(
            object_type="matchdisposition", object_id=str(stored.pk)
        )
        self.assertEqual(event.action, "create")
        self.assertEqual(event.outcome, "success")
        self.assertEqual(event.actor, self.reviewer)
        self.assertEqual(event.reason, "Meets every mandatory rule.")
        self.assertEqual(event.changes["outcome"], {"before": None, "after": ACCEPT})
        self.assertEqual(
            event.changes["match_result_id"]["after"], str(self.eligible.pk)
        )
        self.assertEqual(event.changes["match_run_id"]["after"], str(self.run.pk))
        self.assertEqual(
            event.changes["candidate_id"]["after"], self.eligible.candidate_id
        )

    def test_accept_only_for_eligible_hold_and_reject_for_any_result(self):
        """M7-AC5."""
        for eligibility in (INFORMATION_REQUIRED, NOT_ELIGIBLE):
            result = self.add_result(eligibility)
            with self.subTest(eligibility=eligibility, outcome=ACCEPT):
                response = self.decide(result, ACCEPT)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn("outcome", response.json()["field_errors"])
                self.assertFalse(result.dispositions.exists())
            for outcome in (HOLD, REJECT):
                with self.subTest(eligibility=eligibility, outcome=outcome):
                    self.assertEqual(
                        self.decide(result, outcome).status_code,
                        status.HTTP_201_CREATED,
                    )
        for outcome in (ACCEPT, HOLD, REJECT):
            with self.subTest(eligibility=ELIGIBLE, outcome=outcome):
                self.assertEqual(
                    self.decide(self.eligible, outcome).status_code,
                    status.HTTP_201_CREATED,
                )

    def test_result_of_a_failed_run_cannot_have_a_disposition(self):
        """D-26: a failed run decides nothing."""
        result = self.add_result(ELIGIBLE, run=self.failed_run())
        for outcome in (ACCEPT, HOLD, REJECT):
            with self.subTest(outcome=outcome):
                response = self.decide(result, outcome)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("match_result", response.json()["field_errors"])
        self.assertFalse(MatchDisposition.objects.exists())

    def test_invalid_input_is_400_and_stores_nothing(self):
        cases = {
            "blank reason": ({"reason": ""}, "reason"),
            "whitespace reason": ({"reason": "   \n\t "}, "reason"),
            "missing reason": ({"reason": None}, "reason"),
            "unknown outcome": ({"outcome": "APPROVED"}, "outcome"),
            "old label": ({"outcome": "Accepted"}, "outcome"),
            "unknown result": ({"match_result": str(uuid.uuid4())}, "match_result"),
            "not a uuid": ({"match_result": "result-1"}, "match_result"),
        }
        client = self.client_as(self.reviewer)
        for label, (override, field) in cases.items():
            payload = {
                "match_result": str(self.eligible.pk),
                "outcome": HOLD,
                "reason": "Synthetic reason.",
                **override,
            }
            payload = {k: v for k, v in payload.items() if v is not None}
            with self.subTest(label):
                response = client.post(DISPOSITIONS, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.json()["field_errors"])
        self.assertFalse(MatchDisposition.objects.exists())
        self.assertFalse(
            AuditEvent.objects.filter(object_type="matchdisposition").exists()
        )

    def test_a_change_is_a_new_version_that_supersedes_the_previous_one(self):
        first = self.decide(outcome=HOLD, reason="Need the latest certificate.").json()
        second = self.decide(outcome=ACCEPT, reason="Certificate received.").json()
        third = self.decide(outcome=REJECT, reason="Buyer withdrew interest.").json()

        self.assertEqual(
            [first["version"], second["version"], third["version"]], [1, 2, 3]
        )
        self.assertIsNone(first["supersedes"])
        self.assertEqual(second["supersedes"], first["id"])
        self.assertEqual(third["supersedes"], second["id"])
        # Earlier versions are never overwritten.
        self.assertEqual(MatchDisposition.objects.get(pk=first["id"]).outcome, HOLD)
        self.assertEqual(MatchDisposition.objects.get(pk=second["id"]).outcome, ACCEPT)
        event = AuditEvent.objects.get(object_id=third["id"])
        self.assertEqual(event.changes["outcome"], {"before": ACCEPT, "after": REJECT})
        self.assertEqual(event.changes["version"], {"before": 2, "after": 3})

        other = self.add_result(NOT_ELIGIBLE)
        self.assertEqual(self.decide(other, REJECT).json()["version"], 1)

    def test_audit_failure_rolls_back_the_disposition(self):
        """ISSUE-006: no disposition without its audit event."""
        with patch(
            "apps.matching.views.record_event", side_effect=RuntimeError("audit down")
        ):
            response = self.decide()
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.json()["code"], "internal_error")
        self.assertNotIn("audit down", response.content.decode())
        self.assertFalse(MatchDisposition.objects.exists())
        self.assertFalse(
            AuditEvent.objects.filter(object_type="matchdisposition").exists()
        )

    def test_concurrent_version_clash_is_409_conflict(self):
        with patch(
            "apps.matching.views.MatchDisposition.objects.create",
            side_effect=IntegrityError("matching_disposition_result_version_unique"),
        ):
            response = self.decide()
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.json()["code"], "conflict")
        self.assertFalse(
            AuditEvent.objects.filter(object_type="matchdisposition").exists()
        )


class DispositionListTests(DispositionApiBase):
    def setUp(self):
        super().setUp()
        self.other_requirement = self.make_requirement(
            requirement_title="Synthetic black pepper"
        )
        other_run = MatchRun.objects.get(
            pk=self.start(self.other_requirement).json()["id"]
        )
        self.other_result = other_run.results.get()
        # Strictly increasing clock: three quick creations could otherwise share one
        # created_at tick (coarse on Windows), and the -version tie-breaker would then put
        # "second" (v2) before "third" (v1 on another result).
        start, ticks = timezone.now(), itertools.count(1)
        with patch(
            "django.utils.timezone.now",
            side_effect=lambda: start + timedelta(seconds=next(ticks)),
        ):
            self.first = self.decide(outcome=HOLD, reason="First").json()
            self.second = self.decide(outcome=ACCEPT, reason="Second").json()
            self.third = self.decide(self.other_result, REJECT, "Third").json()

    def ids(self, query=""):
        response = self.client_as(self.analyst).get(f"{DISPOSITIONS}{query}")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        return [item["id"] for item in response.json()["results"]]

    def test_newest_first_and_paginated(self):
        response = self.client_as(self.analyst).get(DISPOSITIONS).json()
        self.assertEqual(response["count"], 3)
        self.assertIn("next", response)
        self.assertEqual(
            [item["id"] for item in response["results"]],
            [self.third["id"], self.second["id"], self.first["id"]],
        )

    def test_filters(self):
        self.assertEqual(
            self.ids(f"?match_result_id={self.eligible.pk}"),
            [self.second["id"], self.first["id"]],
        )
        self.assertEqual(
            self.ids(f"?match_run_id={self.other_result.run_id}"), [self.third["id"]]
        )
        self.assertEqual(
            self.ids(f"?requirement_id={self.requirement.pk}"),
            [self.second["id"], self.first["id"]],
        )
        self.assertEqual(self.ids("?outcome=hold_for_information"), [self.first["id"]])
        self.assertEqual(
            self.ids(f"?requirement_id={self.requirement.pk}&outcome=REJECT"), []
        )
        self.assertEqual(self.ids(f"?match_result_id={uuid.uuid4()}"), [])

    def test_invalid_filters_are_400(self):
        client = self.client_as(self.analyst)
        for query, field in (
            ("?match_result_id=abc", "match_result_id"),
            ("?match_run_id=123", "match_run_id"),
            ("?requirement_id=not-a-uuid", "requirement_id"),
            ("?outcome=Accepted", "outcome"),
        ):
            with self.subTest(query=query):
                response = client.get(f"{DISPOSITIONS}{query}")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.json()["field_errors"])

    def test_list_has_no_n_plus_one(self):
        client = self.client_as(self.analyst)

        def list_queries():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(
                    client.get(DISPOSITIONS).status_code, status.HTTP_200_OK
                )
            return len(ctx)

        baseline = list_queries()
        for _ in range(3):
            self.decide(self.add_result(NOT_ELIGIBLE), REJECT)
        self.assertEqual(list_queries(), baseline)


class CurrentDispositionOnRunsTests(DispositionApiBase):
    def result_in_run(self, run_id=None):
        body = (
            self.client_as(self.analyst).get(f"{RUNS}{run_id or self.run.pk}/").json()
        )
        return next(r for r in body["results"] if r["id"] == str(self.eligible.pk))

    def test_no_disposition_is_ever_set_automatically(self):
        """M7-AC4: a run (and its retry) creates results, never dispositions."""
        self.retry(self.run.pk)
        self.assertFalse(MatchDisposition.objects.exists())
        result = self.result_in_run()
        self.assertIsNone(result["current_disposition"])
        self.assertEqual(result["disposition_count"], 0)

    def test_current_disposition_is_the_latest_version(self):
        self.decide(outcome=HOLD, reason="Waiting for the certificate.")
        latest = self.decide(outcome=ACCEPT, reason="Certificate received.").json()
        result = self.result_in_run()
        self.assertEqual(result["disposition_count"], 2)
        self.assertEqual(result["current_disposition"]["id"], latest["id"])
        self.assertEqual(result["current_disposition"]["version"], 2)
        self.assertEqual(result["current_disposition"]["outcome"], ACCEPT)
        self.assertEqual(
            result["current_disposition"]["match_run_id"], str(self.run.pk)
        )
        # The M6 fields are unchanged.
        self.assertEqual(result["eligibility_result"], ELIGIBLE)
        self.assertIn("mandatory_findings", result)

    def test_run_list_with_dispositions_has_no_n_plus_one(self):
        client = self.client_as(self.analyst)

        def list_queries():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(client.get(RUNS).status_code, status.HTTP_200_OK)
            return len(ctx)

        self.decide()
        baseline = list_queries()
        for _ in range(3):
            result = self.add_result(INFORMATION_REQUIRED)
            self.decide(result, HOLD)
            self.decide(result, REJECT)
        self.start()
        self.assertEqual(list_queries(), baseline)


class DispositionStalenessTests(DispositionApiBase):
    """APR-20 (A6) / NEW-52: ACCEPT_FOR_FOLLOW_UP needs a current evaluation."""

    def _assert_stale_blocks_accept_only(self, expected_phrase, result=None):
        before = MatchDisposition.objects.count()
        response = self.decide(result=result, outcome=ACCEPT)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        body = response.json()
        self.assertEqual(body["code"], "validation_error")
        message = " ".join(body["field_errors"]["outcome"])
        self.assertIn(expected_phrase, message)
        self.assertIn("Run matching again", message)
        self.assertEqual(MatchDisposition.objects.count(), before)

        for fallback_outcome in (HOLD, REJECT):
            with self.subTest(fallback_outcome=fallback_outcome):
                self.assertEqual(
                    self.decide(result=result, outcome=fallback_outcome).status_code,
                    status.HTTP_201_CREATED,
                )

    def _start_for_product(self, evidence=None, assessment_link=None):
        started = timezone.now() - timedelta(seconds=10)
        with patch(
            "apps.matching.services.matching_service.timezone.now",
            return_value=started,
        ):
            run = MatchRun.objects.get(pk=self.start().json()["id"])
        if evidence is not None:
            EvidenceItem.objects.filter(pk=evidence.pk).update(
                updated_at=started - timedelta(seconds=5)
            )
        if assessment_link is not None:
            AssessmentEvidence.objects.filter(pk=assessment_link.pk).update(
                updated_at=started - timedelta(seconds=5)
            )
        return run, run.results.get(candidate_id=str(self.product.pk))

    def test_accept_refused_after_requirement_edit(self):
        response = self.client_as(self.analyst).patch(
            f"/api/v1/requirements/{self.requirement.pk}/",
            {
                "version": self.requirement.version,
                "product_specifications": "Updated organic cumin seeds",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self._assert_stale_blocks_accept_only("the buyer requirement")

    def test_accept_refused_after_supplier_edit(self):
        supplier = self.product.supplier
        response = self.client_as(self.analyst).patch(
            f"/api/v1/suppliers/{supplier.pk}/",
            {"version": supplier.version, "trade_name": "Updated Synthetic Exports"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self._assert_stale_blocks_accept_only("the supplier")

    def test_accept_refused_after_product_edit_or_archive(self):
        response = self.client_as(self.analyst).patch(
            f"/api/v1/products/{self.product.pk}/",
            {
                "version": self.product.version,
                "product_type_code": "CUMIN_SEEDS",
                "record_status": ProductStatus.ARCHIVED,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self._assert_stale_blocks_accept_only("the product")

    def test_accept_refused_after_newer_readiness_assessment(self):
        newer = ReadinessAssessment.objects.create(
            supplier=self.product.supplier,
            created_by=self.analyst,
            workflow_state=WorkflowState.REVIEW_COMPLETE,
            readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
        )
        newer.linked_products.add(self.product)
        ReadinessAssessment.objects.filter(pk=newer.pk).update(
            created_at=timezone.now() + timedelta(seconds=5)
        )
        self._assert_stale_blocks_accept_only("the readiness assessment")

    def test_accept_refused_after_evidence_verify(self):
        evidence = EvidenceItem.objects.create(
            product=self.product,
            document_type="PHYTOSANITARY_CERTIFICATE",
            evidence_reference="SYNTHETIC-EV-NEW52-VERIFY",
        )
        _, result = self._start_for_product(evidence=evidence)
        verified = self.client_as(self.analyst).post(
            f"/api/v1/evidence/{evidence.pk}/verify/",
            {
                "condition": "official_source_checked",
                "reason": "Checked against official register.",
            },
            format="json",
        )
        self.assertEqual(verified.status_code, status.HTTP_200_OK, verified.json())
        self._assert_stale_blocks_accept_only("the supporting evidence", result=result)

    def test_accept_refused_after_evidence_added_after_run(self):
        _, result = self._start_for_product()
        EvidenceItem.objects.create(
            supplier=self.product.supplier,
            document_type="QUALITY_CERTIFICATE",
            evidence_reference="SYNTHETIC-EV-NEW52-ADD",
        )
        self._assert_stale_blocks_accept_only("the supporting evidence", result=result)

    def test_accept_refused_after_evidence_moved_off_product(self):
        other_product = self.make_candidate("Other Supplier", "Other Cumin")
        evidence = EvidenceItem.objects.create(
            product=self.product,
            document_type="PHYTOSANITARY_CERTIFICATE",
            evidence_reference="SYNTHETIC-EV-NEW52-MOVE",
        )
        _, result = self._start_for_product(evidence=evidence)
        moved = self.client_as(self.analyst).patch(
            f"/api/v1/evidence/{evidence.pk}/",
            {"subject_type": "product", "subject_id": str(other_product.pk)},
            format="json",
        )
        self.assertEqual(moved.status_code, status.HTTP_200_OK, moved.json())
        self._assert_stale_blocks_accept_only("the supporting evidence", result=result)

    def test_accept_refused_after_assessment_evidence_updated(self):
        assessment = ReadinessAssessment.objects.get(pk=self.eligible.assessment_id)
        link = AssessmentEvidence.objects.create(
            assessment=assessment,
            criterion_id="CR-14",
            document_name="Phyto doc",
        )
        _, result = self._start_for_product(assessment_link=link)
        AssessmentEvidence.objects.filter(pk=link.pk).update(
            notes="Updated after match run",
            updated_at=timezone.now() + timedelta(seconds=1),
        )
        self._assert_stale_blocks_accept_only("the supporting evidence", result=result)

    def test_accept_respects_apr43_confirmed_failure_requirement_scope(self):
        evidence = EvidenceItem.objects.create(
            product=self.product,
            document_type="PHYTOSANITARY_CERTIFICATE",
            evidence_reference="SYNTHETIC-EV-NEW52-FAIL",
        )
        other_requirement = self.make_requirement(requirement_title="Other buyer req")
        _, first_result = self._start_for_product(evidence=evidence)

        other_confirm = self.client_as(self.reviewer).post(
            f"/api/v1/evidence/{evidence.pk}/confirm-failure/",
            {
                "requirement_id": str(other_requirement.pk),
                "criterion_id": "BUY-022",
                "reason": "Failed only for the other buyer requirement.",
            },
            format="json",
        )
        self.assertEqual(
            other_confirm.status_code, status.HTTP_201_CREATED, other_confirm.json()
        )
        self.assertEqual(
            self.decide(result=first_result, outcome=ACCEPT).status_code,
            status.HTTP_201_CREATED,
        )

        _, second_result = self._start_for_product(evidence=evidence)
        in_scope_confirm = self.client_as(self.reviewer).post(
            f"/api/v1/evidence/{evidence.pk}/confirm-failure/",
            {
                "requirement_id": str(self.requirement.pk),
                "criterion_id": "BUY-022",
                "reason": "Confirmed failure in scope for this requirement.",
            },
            format="json",
        )
        self.assertEqual(
            in_scope_confirm.status_code,
            status.HTTP_201_CREATED,
            in_scope_confirm.json(),
        )
        self._assert_stale_blocks_accept_only(
            "the supporting evidence", result=second_result
        )

    def test_accept_refused_after_rules_or_contract_version_changes(self):
        supplier = self.product.supplier
        for label, field_override in (
            ("rules_version", {"rules_version": "v2.2-rules-r4"}),
            ("contract_version", {"contract_version": "0.5.0"}),
        ):
            with self.subTest(changed=label):
                now = timezone.now()
                stale_run = MatchRun.objects.create(
                    requirement=self.requirement,
                    requirement_version=self.requirement.version,
                    status=MatchRun.Status.COMPLETED,
                    engine="deterministic_rules",
                    rules_version=field_override.get("rules_version", RULES_VERSION),
                    contract_version=field_override.get(
                        "contract_version", CONTRACT_VERSION
                    ),
                    evaluation_date=now.date(),
                    started_at=now,
                    finished_at=now,
                )
                stale_result = MatchResult.objects.create(
                    run=stale_run,
                    candidate_id=str(self.product.pk),
                    supplier_id=str(supplier.pk),
                    supplier_version=supplier.version,
                    product_version=self.product.version,
                    assessment_id=self.eligible.assessment_id,
                    assessment_version=self.eligible.assessment_version,
                    readiness_outcome=self.eligible.readiness_outcome,
                    eligibility_result=ELIGIBLE,
                )
                self._assert_stale_blocks_accept_only(
                    "the matching rules", result=stale_result
                )

    def test_accept_works_on_new_run_after_input_update(self):
        supplier = self.product.supplier
        edited = self.client_as(self.analyst).patch(
            f"/api/v1/suppliers/{supplier.pk}/",
            {"version": supplier.version, "trade_name": "Renewed Synthetic Exports"},
            format="json",
        )
        self.assertEqual(edited.status_code, status.HTTP_200_OK, edited.json())
        self.assertEqual(
            self.decide(outcome=ACCEPT).status_code, status.HTTP_400_BAD_REQUEST
        )

        new_run = self.start()
        self.assertEqual(new_run.status_code, status.HTTP_201_CREATED, new_run.json())
        new_result = MatchResult.objects.get(pk=new_run.json()["results"][0]["id"])
        accepted = self.decide(result=new_result, outcome=ACCEPT)
        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED, accepted.json())
        self.assertEqual(
            self.decide(outcome=ACCEPT).status_code, status.HTTP_400_BAD_REQUEST
        )
