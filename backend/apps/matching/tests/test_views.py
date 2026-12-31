"""
Integration Tests: matching service orchestration, requirement adapter, result
records and weekly summaries (Component A).

Named test_views.py per the ARCHITECTURE.md §4.1 layout; there are no matching
DRF views yet (they belong to Abhishek, C5), so these tests exercise the
service layer that those views will call. The engine is replaced by a fake
client — no network.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
"""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from django.test import TestCase

from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.matching.exceptions.matching_exceptions import (
    InvalidMatchingPayloadError,
    MatchingEngineResponseError,
    MatchingEngineTimeoutError,
)
from apps.matching.schemas.matching_request import RULES_VERSION
from apps.matching.schemas.matching_response import MatchingResponsePayload
from apps.matching.services import result_handler, weekly_summary
from apps.matching.services.matching_service import (
    SAFE_FAILURE_MESSAGE,
    category_is_active,
    run_matching,
)
from apps.matching.services.request_builder import requirement_payload_from_model
from apps.matching.services.supplier_selector import (
    ASSESSMENT_NOT_READY_FOR_MATCHING,
    NO_REVIEW_COMPLETE_ASSESSMENT,
    PRODUCT_ARCHIVED,
    SUPPLIER_NOT_ACTIVE,
    SUPPLIER_STATUS_MAPPING_VERSION,
    CandidateAssessment,
    latest_review_complete_assessment,
)
from apps.matching.tests.helpers import (
    EVALUATION_DATE,
    eligible_result,
    engine_success_response,
)
from apps.readiness.models import ReadinessAssessment
from apps.registry.models import Product, ProductStatus, Supplier, SupplierStatus


class _FakeClient:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.requests = response, error, []

    def match(self, payload):
        self.requests.append(payload)
        if self.error:
            raise self.error
        return self.response


class _FakePersister:
    def __init__(self):
        self.saved = []

    def save_run(self, record):
        self.saved.append(record)
        return SimpleNamespace(id=uuid.uuid4())


def _ready_requirement(**overrides) -> BuyerRequirement:
    fields = {
        "buyer_organisation_name": "Synthetic Buyer Ltd",
        "requirement_title": "Synthetic circuit boards",
        "target_market": "CN",
        "product_category": "Agriculture and Food",
        "product_specifications": "Synthetic two-layer boards.",
        "quantity_value": Decimal(500),
        "quantity_unit": "PIECES",
        "delivery_location": "Synthetic Port",
        "requirement_status": RequirementStatus.READY_FOR_MATCHING,
        "mandatory_criteria": [
            {
                "criterion_key": "moq",
                "operator": "lte",
                "value": {"value": 500, "unit": "PIECE"},
            },
            {"id": "m-1", "name": "Synthetic ISO certificate", "type": "mandatory"},
        ],
        "preferred_criteria": [
            {"id": "p-1", "name": "Fast delivery", "type": "preferred"}
        ],
        "required_evidence": [
            {
                "id": "e-1",
                "document_name": "QUALITY_CERTIFICATE",
                "is_mandatory": True,
                "verification": "presence",
            }
        ],
    }
    fields.update(overrides)
    return BuyerRequirement.objects.create(**fields)


class RequirementAdapterTests(TestCase):
    def test_structured_criteria_pass_through(self):
        first = requirement_payload_from_model(_ready_requirement()).mandatory_criteria[
            0
        ]
        self.assertEqual(
            (first.criterion_key, first.operator, first.value),
            ("moq", "lte", {"value": 500, "unit": "PIECE"}),
        )

    def test_free_text_criterion_becomes_manual_review(self):
        second = requirement_payload_from_model(
            _ready_requirement()
        ).mandatory_criteria[1]
        self.assertEqual(second.operator, "manual_review")
        self.assertEqual(second.value, {"text": "Synthetic ISO certificate"})

    def test_free_text_preference_has_no_operator(self):
        pref = requirement_payload_from_model(_ready_requirement()).preference_criteria[
            0
        ]
        self.assertEqual(pref.value, {"text": "Fast delivery"})

    def test_structured_preference_passes_through(self):
        req = _ready_requirement(
            preferred_criteria=[
                {
                    "preference_key": "lead_time",
                    "value": {"operator": "lte", "value": 20, "unit": "DAYS"},
                },
            ]
        )
        pref = requirement_payload_from_model(req).preference_criteria[0]
        self.assertEqual(
            (pref.preference_key, pref.value["operator"]), ("lead_time", "lte")
        )

    def test_evidence_status_and_core_fields(self):
        payload = requirement_payload_from_model(_ready_requirement())
        self.assertEqual(
            payload.evidence_criteria[0].evidence_type, "QUALITY_CERTIFICATE"
        )
        self.assertEqual(payload.evidence_criteria[0].classification, "mandatory")
        self.assertEqual(payload.requirement_status, "ready_for_matching")
        self.assertEqual(payload.specification_text, "Synthetic two-layer boards.")
        self.assertEqual(payload.quantity_value, Decimal("500.00"))

    def test_oversized_specification_rejected(self):
        with self.assertRaises(InvalidMatchingPayloadError):
            requirement_payload_from_model(
                _ready_requirement(product_specifications="x" * 5001)
            )

    def test_long_free_text_criterion_is_capped(self):
        """ISSUE-034: free-text criteria stay within the engine's value bound."""
        req = _ready_requirement(
            mandatory_criteria=[{"id": "m-1", "name": "y" * 3000, "type": "mandatory"}]
        )
        self.assertEqual(
            len(
                requirement_payload_from_model(req).mandatory_criteria[0].value["text"]
            ),
            500,
        )

    def test_evidence_verification_and_declaration_are_carried(self):
        """CFG-01 and v1.3: an unstated assurance level stays undefined (None, so the finding is Unknown);
        no declaration unless explicitly permitted, never with a source check."""
        req = _ready_requirement(
            required_evidence=[
                {"document_name": "TEST_REPORT", "is_mandatory": True},
                {
                    "document_name": "ISO",
                    "is_mandatory": True,
                    "verification": "Source Check",
                },
                {
                    "document_name": "LABEL",
                    "is_mandatory": True,
                    "declaration_permitted": True,
                },
                {
                    "document_name": "MSDS",
                    "is_mandatory": True,
                    "verification": "source_check",
                    "declaration_permitted": True,
                },
            ]
        )
        got = [
            (e.evidence_type, e.verification, e.declaration_permitted)
            for e in requirement_payload_from_model(req).evidence_criteria
        ]
        self.assertEqual(
            got,
            [
                ("TEST_REPORT", None, False),
                ("ISO", "source_check", False),
                ("LABEL", None, True),
                ("MSDS", "source_check", False),
            ],
        )

    def test_unrecognised_assurance_level_is_undefined_not_presence(self):
        req = _ready_requirement(
            required_evidence=[
                {
                    "document_name": "TEST_REPORT",
                    "is_mandatory": True,
                    "verification": "checked somehow",
                }
            ]
        )
        self.assertIsNone(
            requirement_payload_from_model(req).evidence_criteria[0].verification
        )

    def test_delivery_window_and_price_unit(self):
        """CFG-08 window and CFG-07 price unit are carried to the engine."""
        payload = requirement_payload_from_model(
            _ready_requirement(
                delivery_window_start=date(2026, 12, 1),
                delivery_window_end=date(2026, 12, 31),
                price_unit="METRIC_TONNE",
            )
        )
        self.assertEqual(
            (payload.delivery_window_start, payload.delivery_window_end),
            ("2026-12-01", "2026-12-31"),
        )
        self.assertEqual(payload.price_unit, "METRIC_TONNE")

    def test_product_type_code_is_carried(self):
        """BNCS Q5: the requirement's product type travels as recorded; the engine enforces the gate."""
        self.assertEqual(
            requirement_payload_from_model(
                _ready_requirement(product_type_code="BLACK_PEPPER")
            ).product_type_code,
            "BLACK_PEPPER",
        )
        self.assertEqual(
            requirement_payload_from_model(_ready_requirement()).product_type_code, ""
        )


def _ready_assessment(**overrides) -> CandidateAssessment:
    fields = {
        "assessment_id": "44444444-4444-4444-8444-000000000001",
        "assessment_version": 2,
        "readiness_outcome": "ready_for_matching",
        "workflow_state": "review_complete",
    }
    fields.update(overrides)
    return CandidateAssessment(**fields)


class MatchingServiceTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Supplier",
            country_of_registration="IN",
            supplier_type="manufacturer",
            record_status=SupplierStatus.COMPLETE,
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic Board",
            product_category="Agriculture and Food",
            origin="IN",
        )
        self.requirement = _ready_requirement()
        self.assessment = _ready_assessment()

    def _run(self, client, assessment="default", **kw):
        assessment = self.assessment if assessment == "default" else assessment
        assessments = (
            {str(self.product.id): assessment} if assessment is not None else {}
        )
        return run_matching(
            self.requirement,
            [self.product],
            evaluation_date=EVALUATION_DATE,
            client=client,
            assessments_by_product=assessments,
            **kw,
        )

    def _body(self, **result_overrides) -> dict:
        """An engine body that answers this run: its requirement and its one candidate."""
        result = eligible_result(
            candidate_id=str(self.product.id),
            supplier_id=str(self.product.supplier_id),
            supplier_version=self.product.supplier.version,
            product_version=self.product.version,
            assessment_id=self.assessment.assessment_id,
            assessment_version=self.assessment.assessment_version,
            readiness_outcome=self.assessment.readiness_outcome,
        )
        result.update(result_overrides)
        return engine_success_response(
            requirement_id=str(self.requirement.id),
            requirement_version=self.requirement.version,
            results=[result],
        )

    def _response(self, **result_overrides) -> MatchingResponsePayload:
        return MatchingResponsePayload.from_dict(self._body(**result_overrides))

    def test_completed_run(self):
        client = _FakeClient(self._response())
        outcome = self._run(client, correlation_id="corr-9")
        self.assertTrue(outcome.succeeded)
        self.assertEqual(
            (outcome.candidates_submitted, outcome.rules_version), (1, RULES_VERSION)
        )
        sent = client.requests[0]
        self.assertEqual(
            (sent.rules_version, sent.evaluation_date), (RULES_VERSION, "2026-12-01")
        )
        self.assertEqual(sent.requirement.requirement_id, str(self.requirement.id))

    def test_engine_error_becomes_failed_outcome_with_engine_reference_and_no_results(
        self,
    ):
        """D-26: failed, no results, input and rules versions preserved, error reference, safe message."""
        error = MatchingEngineResponseError(
            500, "rule_evaluation_failed", "failed", error_reference="MER-ENGINE-REF"
        )
        outcome = self._run(_FakeClient(error=error))
        self.assertEqual(outcome.status, "failed")
        self.assertIsNone(outcome.response)
        self.assertEqual(
            (outcome.engine_error_code, outcome.error_reference),
            ("rule_evaluation_failed", "MER-ENGINE-REF"),
        )
        self.assertEqual(outcome.rules_version, RULES_VERSION)
        self.assertEqual(outcome.requirement_version, self.requirement.version)
        self.assertEqual(
            [v.candidate_id for v in outcome.input_versions], [str(self.product.id)]
        )
        self.assertEqual(outcome.error_message, SAFE_FAILURE_MESSAGE)

    def test_timeout_gets_a_local_error_reference(self):
        outcome = self._run(_FakeClient(error=MatchingEngineTimeoutError()))
        self.assertEqual(outcome.error_code, "matching_engine_timeout")
        self.assertRegex(outcome.error_reference, r"^MRD-[0-9A-F]{20}$")

    def test_contract_violating_response_becomes_failed_outcome(self):
        client = _FakeClient(error=InvalidMatchingPayloadError("bad body"))
        self.assertEqual(self._run(client).status, "failed")

    def test_missing_engine_url_becomes_failed_outcome(self):
        saved = os.environ.pop("FASTAPI_MATCHING_URL", None)
        try:
            outcome = run_matching(
                self.requirement, [self.product], evaluation_date=EVALUATION_DATE
            )
        finally:
            if saved is not None:
                os.environ["FASTAPI_MATCHING_URL"] = saved
        self.assertEqual(outcome.error_code, "matching_engine_unavailable")

    def test_not_ready_requirement_creates_no_run(self):
        """v2.2 AC-12."""
        draft = _ready_requirement(requirement_status=RequirementStatus.DRAFT)
        client, persister = _FakeClient(), _FakePersister()
        with self.assertRaises(InvalidMatchingPayloadError):
            run_matching(draft, [self.product], client=client, persister=persister)
        self.assertEqual((client.requests, persister.saved), ([], []))
        self.assertFalse(AuditEvent.objects.filter(action="match_run").exists())

    def test_requirement_with_blockers_rejected(self):
        blocked = _ready_requirement(quantity_value=None)
        with self.assertRaises(InvalidMatchingPayloadError):
            run_matching(blocked, [self.product], client=_FakeClient())

    def test_persister_receives_record_and_audit_event_written(self):
        persister = _FakePersister()
        client = _FakeClient(self._response())
        self._run(client, persister=persister)
        self.assertEqual(persister.saved[0].status, "completed")
        self.assertEqual(
            (persister.saved[0].requirement_id, persister.saved[0].requirement_version),
            (str(self.requirement.id), self.requirement.version),
        )
        event = AuditEvent.objects.get(action="match_run")
        self.assertEqual(
            (event.outcome, event.changes["rules_version"]), ("success", RULES_VERSION)
        )

    def test_failed_run_persisted_with_no_results_and_audit_with_error_reference(self):
        persister = _FakePersister()
        error = MatchingEngineResponseError(
            500, "rule_evaluation_failed", "failed", error_reference="MER-REF-1"
        )
        self._run(_FakeClient(error=error), persister=persister)
        record = persister.saved[0]
        self.assertEqual(
            (record.status, record.results, record.error_reference),
            ("failed", (), "MER-REF-1"),
        )
        self.assertEqual(record.input_versions[0]["candidate_id"], str(self.product.id))
        event = AuditEvent.objects.get(action="match_run")
        self.assertEqual(event.outcome, "failure")
        self.assertEqual(event.changes["error_reference"], "MER-REF-1")
        self.assertIn("MER-REF-1", event.reason)

    def test_audit_failure_is_not_silent(self):
        """The run and its audit event are stored together or not at all (raise_on_error)."""
        client = _FakeClient(self._response())
        with (
            mock.patch.object(
                AuditEvent.objects, "create", side_effect=RuntimeError("synthetic")
            ),
            self.assertRaises(RuntimeError),
        ):
            self._run(client, persister=_FakePersister())

    def test_retry_after_failure_is_a_new_independent_run(self):
        persister = _FakePersister()
        self._run(_FakeClient(error=MatchingEngineTimeoutError()), persister=persister)
        self._run(_FakeClient(self._response()), persister=persister)
        self.assertEqual([r.status for r in persister.saved], ["failed", "completed"])

    # ISSUE #119: the run record must not trust the engine's copy of the IDs.
    def _assert_rejected_as_failed_run(self, body):
        persister = _FakePersister()
        outcome = self._run(
            _FakeClient(MatchingResponsePayload.from_dict(body)), persister=persister
        )
        self.assertEqual(
            (outcome.status, outcome.error_code), ("failed", "invalid_matching_payload")
        )
        self.assertIsNone(outcome.response)
        self.assertRegex(outcome.error_reference, r"^MRD-[0-9A-F]{20}$")
        self.assertEqual(
            (persister.saved[0].status, persister.saved[0].results), ("failed", ())
        )
        self.assertEqual(persister.saved[0].requirement_id, str(self.requirement.id))

    def test_response_for_another_requirement_fails_the_run(self):
        self._assert_rejected_as_failed_run(
            {**self._body(), "requirement_id": str(uuid.uuid4())}
        )

    def test_response_with_another_requirement_version_fails_the_run(self):
        self._assert_rejected_as_failed_run(
            {**self._body(), "requirement_version": self.requirement.version + 1}
        )

    def test_response_with_another_evaluation_date_fails_the_run(self):
        self._assert_rejected_as_failed_run(
            {**self._body(), "evaluation_date": "2026-12-02"}
        )

    def test_response_with_unknown_candidate_fails_the_run(self):
        self._assert_rejected_as_failed_run(self._body(candidate_id=str(uuid.uuid4())))

    def test_response_missing_a_candidate_fails_the_run(self):
        self._assert_rejected_as_failed_run({**self._body(), "results": []})

    def test_response_with_extra_candidate_fails_the_run(self):
        body = self._body()
        body["results"].append(eligible_result(candidate_id=str(uuid.uuid4())))
        self._assert_rejected_as_failed_run(body)

    def test_response_changing_supplier_id_fails_the_run(self):
        self._assert_rejected_as_failed_run(self._body(supplier_id=str(uuid.uuid4())))

    def test_response_changing_input_versions_fails_the_run(self):
        self._assert_rejected_as_failed_run(
            self._body(product_version=self.product.version + 1)
        )
        self._assert_rejected_as_failed_run(
            self._body(assessment_id="00000000-0000-4000-8000-0000000000aa")
        )

    # BNCS CFG-05: only Active suppliers with a latest Review Complete READY_FOR_MATCHING
    # assessment enter the run; the rest are reported as not included and never evaluated.
    def _assert_not_included(self, reason_code, **run_kw):
        client, persister = (
            _FakeClient(
                MatchingResponsePayload.from_dict(
                    engine_success_response(
                        requirement_id=str(self.requirement.id),
                        requirement_version=self.requirement.version,
                        results=[],
                    )
                )
            ),
            _FakePersister(),
        )
        outcome = self._run(client, persister=persister, **run_kw)
        self.assertEqual(client.requests[0].candidates, ())  # never sent to the engine
        self.assertEqual(outcome.candidates_submitted, 0)
        self.assertEqual(
            [(e.candidate_id, e.reason_code) for e in outcome.excluded_candidates],
            [(str(self.product.id), reason_code)],
        )
        record = persister.saved[0]
        self.assertEqual((record.status, record.results), ("completed", ()))
        self.assertEqual(record.excluded_candidates[0]["reason_code"], reason_code)
        event = AuditEvent.objects.get(action="match_run")
        self.assertEqual(
            (
                event.changes["candidates_not_included"],
                event.changes["not_included_reasons"],
            ),
            (1, {reason_code: 1}),
        )

    def test_draft_supplier_is_not_included(self):
        self.supplier.record_status = SupplierStatus.DRAFT
        self.supplier.save()
        self.product.supplier.refresh_from_db()
        self._assert_not_included(SUPPLIER_NOT_ACTIVE)

    def test_archived_supplier_is_not_included(self):
        self.supplier.record_status = SupplierStatus.ARCHIVED
        self.supplier.save()
        self.product.supplier.refresh_from_db()
        self._assert_not_included(SUPPLIER_NOT_ACTIVE)

    def test_archived_product_is_not_included(self):
        """CFG-05: archived products are excluded before evaluation."""
        self.product.record_status = ProductStatus.ARCHIVED
        self.product.save()
        self._assert_not_included(PRODUCT_ARCHIVED)

    def test_supplier_without_review_complete_assessment_is_not_included(self):
        self._assert_not_included(NO_REVIEW_COMPLETE_ASSESSMENT, assessment=None)

    def test_assessment_not_yet_review_complete_is_not_included(self):
        self._assert_not_included(
            NO_REVIEW_COMPLETE_ASSESSMENT,
            assessment=_ready_assessment(workflow_state="under_review"),
        )

    def test_review_complete_but_not_ready_is_not_included(self):
        self._assert_not_included(
            ASSESSMENT_NOT_READY_FOR_MATCHING,
            assessment=_ready_assessment(readiness_outcome="information_required"),
        )

    def test_ready_candidate_is_sent_with_its_assessment_versions(self):
        client = _FakeClient(self._response())
        outcome = self._run(client)
        sent = client.requests[0].candidates[0]
        self.assertEqual(
            (sent.assessment_id, sent.assessment_version, sent.readiness_outcome),
            (self.assessment.assessment_id, 2, "ready_for_matching"),
        )
        self.assertEqual(outcome.excluded_candidates, ())

    # Configuration v1.3 conditions.
    def test_assessment_cited_for_another_product_does_not_count(self):
        """v1.3: readiness is per exact product, not the supplier's latest assessment."""
        other = Product.objects.create(
            supplier=self.supplier, product_name="Other", product_category="Textiles"
        )
        client = _FakeClient(
            MatchingResponsePayload.from_dict(
                engine_success_response(
                    requirement_id=str(self.requirement.id),
                    requirement_version=self.requirement.version,
                    results=[],
                )
            )
        )
        outcome = run_matching(
            self.requirement,
            [self.product],
            evaluation_date=EVALUATION_DATE,
            client=client,
            assessments_by_product={str(other.id): self.assessment},
        )
        self.assertEqual(
            [e.reason_code for e in outcome.excluded_candidates],
            [NO_REVIEW_COMPLETE_ASSESSMENT],
        )

    def test_requirement_in_phase2_category_creates_no_run(self):
        """v1.3: blocked before a run is created, never a Category Fail."""
        for category in ("Textiles", "Marine Products", "Electronic Goods"):
            with self.subTest(category=category):
                requirement = _ready_requirement(product_category=category)
                client, persister = _FakeClient(), _FakePersister()
                with self.assertRaises(InvalidMatchingPayloadError):
                    run_matching(
                        requirement, [self.product], client=client, persister=persister
                    )
                self.assertEqual((client.requests, persister.saved), ([], []))
        self.assertFalse(AuditEvent.objects.filter(action="match_run").exists())

    def test_active_category_spellings_are_accepted(self):
        for category in (
            "Agriculture and Food",
            "Agriculture & Food",
            "AGRICULTURE_FOOD",
        ):
            with self.subTest(category=category):
                self.assertTrue(category_is_active(category))
        self.assertFalse(category_is_active(""))

    def test_engine_not_included_candidate_is_recorded_without_a_result(self):
        """v1.3: a Phase 2 category candidate is excluded with a reason, never given a Category Fail."""
        body = engine_success_response(
            requirement_id=str(self.requirement.id),
            requirement_version=self.requirement.version,
            results=[],
            not_included=[
                {
                    "candidate_id": str(self.product.id),
                    "supplier_id": str(self.product.supplier_id),
                    "reason_code": "category_not_active",
                    "detail": "Phase 2 category.",
                }
            ],
        )
        persister = _FakePersister()
        outcome = self._run(
            _FakeClient(MatchingResponsePayload.from_dict(body)), persister=persister
        )
        self.assertEqual(outcome.status, "completed")
        record = persister.saved[0]
        self.assertEqual(record.results, ())
        self.assertEqual(
            [e["reason_code"] for e in record.excluded_candidates],
            ["category_not_active"],
        )
        event = AuditEvent.objects.get(action="match_run")
        self.assertEqual(
            event.changes["not_included_reasons"], {"category_not_active": 1}
        )

    def test_supplier_status_mapping_version_is_recorded(self):
        """v1.3: Complete = Active for the MVP only, as an explicit versioned mapping."""
        persister = _FakePersister()
        self._run(_FakeClient(self._response()), persister=persister)
        self.assertEqual(
            persister.saved[0].supplier_status_mapping_version,
            SUPPLIER_STATUS_MAPPING_VERSION,
        )
        event = AuditEvent.objects.get(action="match_run")
        self.assertEqual(
            event.changes["supplier_status_mapping_version"],
            SUPPLIER_STATUS_MAPPING_VERSION,
        )


class LatestAssessmentTests(TestCase):
    """CFG-05 and v1.3: the latest Review Complete assessment linked to the exact product decides."""

    def _a(self, id_, state, outcome, day, version=1, products=("p1",)):
        return SimpleNamespace(
            id=id_,
            workflow_state=state,
            readiness_outcome=outcome,
            version=version,
            created_at=datetime(2026, 12, day, tzinfo=UTC),
            linked_product_ids=list(products),
        )

    def test_latest_review_complete_is_chosen_and_newer_drafts_are_ignored(self):
        chosen = latest_review_complete_assessment(
            [
                self._a("old", "review_complete", "ready_for_matching", 1),
                self._a("new", "review_complete", "information_required", 5),
                self._a("draft", "draft", "", 9),
            ],
            "p1",
        )
        self.assertEqual(
            (chosen.assessment_id, chosen.readiness_outcome),
            ("new", "information_required"),
        )

    def test_only_assessments_linked_to_the_product_count(self):
        """A newer assessment of the same supplier for another product is ignored."""
        chosen = latest_review_complete_assessment(
            [
                self._a(
                    "mine",
                    "review_complete",
                    "ready_for_matching",
                    1,
                    products=("p1", "p2"),
                ),
                self._a(
                    "other-product",
                    "review_complete",
                    "not_currently_eligible",
                    9,
                    products=("p3",),
                ),
            ],
            "p1",
        )
        self.assertEqual(chosen.assessment_id, "mine")
        self.assertIsNone(
            latest_review_complete_assessment(
                [self._a("x", "review_complete", "", 1)], "p9"
            )
        )

    def test_none_when_no_assessment_is_review_complete(self):
        self.assertIsNone(
            latest_review_complete_assessment([self._a("d", "submitted", "", 1)], "p1")
        )
        self.assertIsNone(latest_review_complete_assessment([], "p1"))

    def test_reads_linked_products_from_the_real_model(self):
        supplier = Supplier.objects.create(
            legal_name="S", record_status=SupplierStatus.COMPLETE
        )
        product = Product.objects.create(
            supplier=supplier,
            product_name="Cumin",
            product_category="Agriculture and Food",
        )
        other = Product.objects.create(
            supplier=supplier,
            product_name="Pepper",
            product_category="Agriculture and Food",
        )
        linked = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state="review_complete",
            readiness_outcome="ready_for_matching",
        )
        linked.linked_products.add(product)
        unlinked = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state="review_complete",
            readiness_outcome="ready_for_matching",
        )
        unlinked.linked_products.add(other)
        assessments = ReadinessAssessment.objects.filter(
            supplier=supplier
        ).prefetch_related("linked_products")
        self.assertEqual(
            latest_review_complete_assessment(assessments, product.id).assessment_id,
            str(linked.id),
        )


class ResultRecordTests(TestCase):
    def _run_outcome(self, response):
        return SimpleNamespace(
            response=response,
            requirement_id="r",
            requirement_version=1,
            rules_version=RULES_VERSION,
            evaluation_date=EVALUATION_DATE,
            actor_id=None,
            correlation_id="c",
            started_at=datetime(2026, 12, 1, tzinfo=UTC),
            finished_at=datetime(2026, 12, 1, tzinfo=UTC),
            candidates_submitted=1,
            input_versions=(),
            error_code="",
            error_message="",
            error_reference="",
        )

    def test_completed_record_carries_versions_findings_and_counts(self):
        record = result_handler.build_run_record(
            self._run_outcome(
                MatchingResponsePayload.from_dict(engine_success_response())
            )
        )
        self.assertEqual(
            (record.status, record.engine, record.rules_version),
            ("completed", "deterministic_rules", RULES_VERSION),
        )
        self.assertEqual(
            (
                record.candidates_eligible,
                record.candidates_information_required,
                record.candidates_not_eligible,
            ),
            (1, 0, 0),
        )
        result = record.results[0]
        self.assertEqual(
            (
                result.eligibility_result,
                result.supplier_version,
                result.product_version,
            ),
            ("ELIGIBLE", 1, 1),
        )
        self.assertEqual(result.mandatory_findings[0]["outcome"], "PASS")
        self.assertIsNone(result.mandatory_findings[0]["reason_code"])
        self.assertEqual((result.preferences_met, result.preferences_total), (0, 1))


def _record(day: date, status="completed", error_code="", eligible=1):
    return SimpleNamespace(
        started_at=datetime(day.year, day.month, day.day, 10, tzinfo=UTC),
        status=status,
        requirement_id=f"req-{day.isoformat()}",
        candidates_submitted=3,
        candidates_eligible=eligible,
        candidates_information_required=1,
        candidates_not_eligible=1,
        error_code=error_code,
    )


class WeeklySummaryTests(TestCase):
    def test_programme_week_numbers(self):
        self.assertEqual(weekly_summary.programme_week(date(2026, 10, 26)), 1)
        self.assertEqual(weekly_summary.programme_week(date(2026, 11, 1)), 1)
        self.assertEqual(weekly_summary.programme_week(date(2026, 11, 19)), 4)

    def test_aggregates_runs_by_week_not_by_day(self):
        records = [
            _record(date(2026, 11, 16)),
            _record(
                date(2026, 11, 18),
                status="failed",
                error_code="matching_engine_timeout",
            ),
            _record(date(2026, 11, 20)),
            _record(date(2026, 11, 24)),
        ]
        weeks = weekly_summary.summarise_weekly(records)
        self.assertEqual([w.week_number for w in weeks], [4, 5])
        week4 = weeks[0]
        self.assertEqual(
            (week4.runs_total, week4.runs_completed, week4.runs_failed), (3, 2, 1)
        )
        self.assertEqual(week4.failure_codes["matching_engine_timeout"], 1)
        self.assertEqual(
            week4.candidates_eligible, 2
        )  # failed runs contribute no results
        self.assertEqual(week4.week_start, date(2026, 11, 16))
        self.assertEqual(week4.week_end, date(2026, 11, 22))

    def test_report_lines(self):
        lines = weekly_summary.summarise_weekly(
            [
                _record(date(2026, 11, 18)),
                _record(
                    date(2026, 11, 18),
                    status="failed",
                    error_code="rule_evaluation_failed",
                ),
            ]
        )[0].to_report_lines()
        self.assertIn("2 match run(s) — 1 completed, 1 failed", lines[0])
        self.assertIn("1 eligible, 1 information required, 1 not eligible", lines[1])
        self.assertIn("rule_evaluation_failed ×1", lines[2])
        self.assertNotIn("score", " ".join(lines).lower())

    def test_configurable_programme_start(self):
        weeks = weekly_summary.summarise_weekly(
            [_record(date(2026, 11, 18))], programme_start=date(2026, 10, 19)
        )
        self.assertEqual(weeks[0].week_number, 5)

    def test_week_boundary_uses_reporting_timezone(self):
        """ISSUE-035: 20:00 UTC Sunday 22 Nov is already Monday 23 Nov (week 5) in IST."""
        from zoneinfo import ZoneInfo

        record = _record(date(2026, 11, 22))
        record.started_at = datetime(2026, 11, 22, 20, 0, tzinfo=UTC)
        self.assertEqual(
            weekly_summary.summarise_weekly([record], tz=ZoneInfo("Asia/Kolkata"))[
                0
            ].week_number,
            5,
        )
        self.assertEqual(
            weekly_summary.summarise_weekly([record], tz=UTC)[0].week_number, 4
        )

    def test_naive_timestamps_used_as_is(self):
        record = _record(date(2026, 11, 23))
        record.started_at = datetime(2026, 11, 23, 1, 0)
        self.assertEqual(weekly_summary.summarise_weekly([record])[0].week_number, 5)

    def test_empty(self):
        self.assertEqual(weekly_summary.summarise_weekly([]), [])
