"""
Unit Tests: v2.2 mandatory rules (services/eligibility.py) and preferences (services/preferences.py).

Rule-by-rule checks of category fit, attribute comparison, quantity/capacity,
MOQ, lead time, required evidence (conditions and expiry), commercial fit and
configured-criterion validation. Unknown is never a pass; nothing is converted.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import unittest
from datetime import date, timedelta

from ai_matching.core.constants import (
    CriterionOutcome,
    EvidenceVerification,
    MatchingRule,
    PreferenceOutcome,
)
from ai_matching.core.exceptions import InvalidRequestError
from ai_matching.schemas.buyer import BuyerRequirementInput, PreferenceCriteriaInput
from ai_matching.schemas.supplier import SupplierCandidateInput
from ai_matching.services.eligibility import (
    assess_evidence,
    build_rule_plan,
    evaluate_candidate,
    evaluate_criterion,
    parse_criterion,
    window_shorter_than_a_month,
)
from ai_matching.services.preferences import evaluate_preferences, parse_preferences
from ai_matching.services.preprocessing import (
    EvidenceRequirement,
    prepare_candidate,
    prepare_requirement,
)
from ai_matching.tests.factories import candidate_payload, requirement_payload

TODAY = date(2026, 12, 1)


def _values(**overrides) -> dict:
    return prepare_candidate(
        SupplierCandidateInput(**candidate_payload(**overrides))
    ).values


def _findings(requirement: dict | None = None, **candidate_overrides):
    req = BuyerRequirementInput(**(requirement or requirement_payload()))
    plan = build_rule_plan(prepare_requirement(req), req.mandatory_criteria)
    return evaluate_candidate(plan, _values(**candidate_overrides), TODAY)


def _outcome(
    rule: MatchingRule, requirement: dict | None = None, **candidate_overrides
) -> CriterionOutcome:
    found = [
        f.outcome
        for f in _findings(requirement, **candidate_overrides).findings
        if f.rule == rule
    ]
    assert len(found) == 1, found
    return found[0]


class CategoryFitTests(unittest.TestCase):
    """Rule 2 logic. Which categories may enter a run at all is decided earlier (pipeline, v1.3)."""

    def test_same_code_passes(self):
        self.assertEqual(
            _outcome(MatchingRule.CATEGORY_FIT, product_category="AGRICULTURE_FOOD"),
            CriterionOutcome.PASS,
        )

    def test_display_name_alias_passes(self):
        self.assertEqual(
            _outcome(
                MatchingRule.CATEGORY_FIT, product_category="Agriculture and Food"
            ),
            CriterionOutcome.PASS,
        )

    def test_different_code_in_same_list_fails(self):
        self.assertEqual(
            _outcome(MatchingRule.CATEGORY_FIT, product_category="TEXTILES"),
            CriterionOutcome.FAIL,
        )

    def test_code_from_another_reference_list_is_unknown_not_mapped(self):
        """D-23: a v2.2 code is never mapped onto a v1.4 code."""
        self.assertEqual(
            _outcome(MatchingRule.CATEGORY_FIT, product_category="SHELF_STABLE_FOOD"),
            CriterionOutcome.UNKNOWN,
        )

    def test_missing_or_unrecognised_category_is_unknown(self):
        for raw in ("", "Spaceships"):
            with self.subTest(raw=raw):
                self.assertEqual(
                    _outcome(MatchingRule.CATEGORY_FIT, product_category=raw),
                    CriterionOutcome.UNKNOWN,
                )


class QuantityAndMoqTests(unittest.TestCase):
    def test_capacity_meeting_quantity_passes_and_below_fails(self):
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity="8000"),
            CriterionOutcome.PASS,
        )
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity="7999"),
            CriterionOutcome.FAIL,
        )

    def test_missing_capacity_or_unit_is_unknown(self):
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity=None),
            CriterionOutcome.UNKNOWN,
        )
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_unit=""),
            CriterionOutcome.UNKNOWN,
        )

    def test_v22_unit_spelling_matches_registry_code(self):
        """CFG-03: PIECE (canonical) and PIECES (registry spelling) are the same unit, not a conversion."""
        self.assertEqual(
            _outcome(MatchingRule.MOQ, moq_unit="PIECE"), CriterionOutcome.PASS
        )

    def test_box_is_not_assumed_to_be_carton(self):
        requirement = requirement_payload(quantity_unit="CARTON")
        self.assertEqual(
            _outcome(MatchingRule.MOQ, requirement, moq_unit="BOXES"),
            CriterionOutcome.UNKNOWN,
        )

    def test_kilogram_and_tonne_are_not_converted(self):
        """CFG-03: no unit or quantity conversion (8 MT is not compared with 8000 KG)."""
        requirement = requirement_payload(
            quantity_value="8", quantity_unit="METRIC_TONNE"
        )
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, requirement, capacity_unit="KG"),
            CriterionOutcome.UNKNOWN,
        )


class MonthlyCapacityTests(unittest.TestCase):
    """CFG-08: monthly capacity vs a one-month quantity; no period conversion."""

    def test_monthly_capacity_is_compared(self):
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_period="MONTH"),
            CriterionOutcome.PASS,
        )

    def test_other_or_missing_period_is_unknown_not_converted(self):
        for period in ("YEAR", "QUARTER", "WEEK", ""):
            with self.subTest(period=period):
                self.assertEqual(
                    _outcome(MatchingRule.QUANTITY_CAPACITY, capacity_period=period),
                    CriterionOutcome.UNKNOWN,
                )

    def test_yearly_capacity_far_above_quantity_is_still_unknown(self):
        """A yearly figure is never divided into months."""
        self.assertEqual(
            _outcome(
                MatchingRule.QUANTITY_CAPACITY,
                capacity_quantity="999999",
                capacity_period="YEAR",
            ),
            CriterionOutcome.UNKNOWN,
        )

    def test_fulfilment_window_shorter_than_a_month_is_unknown(self):
        requirement = requirement_payload(
            delivery_window_start="2026-12-01", delivery_window_end="2026-12-20"
        )
        finding = next(
            f
            for f in _findings(requirement).findings
            if f.rule == MatchingRule.QUANTITY_CAPACITY
        )
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("shorter than one month", finding.detail)

    def test_full_month_window_is_compared(self):
        requirement = requirement_payload(
            delivery_window_start="2026-12-01", delivery_window_end="2026-12-31"
        )
        self.assertEqual(
            _outcome(MatchingRule.QUANTITY_CAPACITY, requirement), CriterionOutcome.PASS
        )

    def test_window_boundaries(self):
        self.assertFalse(window_shorter_than_a_month(None))
        self.assertFalse(
            window_shorter_than_a_month((date(2026, 1, 31), date(2027, 2, 27)))
        )
        self.assertFalse(
            window_shorter_than_a_month((date(2026, 1, 31), date(2026, 2, 27)))
        )  # clamped to 28 Feb
        self.assertTrue(
            window_shorter_than_a_month((date(2026, 1, 31), date(2026, 2, 26)))
        )
        self.assertTrue(
            window_shorter_than_a_month((date(2026, 12, 1), date(2026, 12, 30)))
        )

    def test_moq_equal_to_quantity_passes(self):
        self.assertEqual(
            _outcome(MatchingRule.MOQ, moq_value="8000"), CriterionOutcome.PASS
        )
        self.assertEqual(
            _outcome(MatchingRule.MOQ, moq_value="8001"), CriterionOutcome.FAIL
        )
        self.assertEqual(
            _outcome(MatchingRule.MOQ, moq_value=None), CriterionOutcome.UNKNOWN
        )


class LeadTimeTests(unittest.TestCase):
    def test_within_and_beyond_maximum(self):
        self.assertEqual(
            _outcome(MatchingRule.LEAD_TIME_DELIVERY, lead_time_value=45),
            CriterionOutcome.PASS,
        )
        self.assertEqual(
            _outcome(MatchingRule.LEAD_TIME_DELIVERY, lead_time_value=46),
            CriterionOutcome.FAIL,
        )

    def test_different_unit_is_unknown_not_converted(self):
        self.assertEqual(
            _outcome(
                MatchingRule.LEAD_TIME_DELIVERY,
                lead_time_value=4,
                lead_time_unit="WEEKS",
            ),
            CriterionOutcome.UNKNOWN,
        )

    def test_weeks_or_months_on_both_sides_are_unknown_not_compared(self):
        """CFG-09: only whole calendar days are compared; the user corrects weeks or months."""
        requirement = requirement_payload(
            required_lead_time_value=6, required_lead_time_unit="WEEKS"
        )
        finding = next(
            f
            for f in _findings(
                requirement, lead_time_value=4, lead_time_unit="WEEKS"
            ).findings
            if f.rule == MatchingRule.LEAD_TIME_DELIVERY
        )
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("whole calendar days", finding.detail)
        self.assertEqual(
            _outcome(
                MatchingRule.LEAD_TIME_DELIVERY,
                lead_time_value=1,
                lead_time_unit="MONTHS",
            ),
            CriterionOutcome.UNKNOWN,
        )


def _evidence_outcome(condition: str, **criterion) -> CriterionOutcome:
    criterion.setdefault("verification", "presence")
    requirement = requirement_payload(
        evidence_criteria=[
            {"evidence_type": "TEST_REPORT", "classification": "mandatory", **criterion}
        ]
    )
    return _outcome(
        MatchingRule.REQUIRED_EVIDENCE,
        requirement,
        evidence=[{"evidence_type": "TEST_REPORT", "condition": condition}],
    )


class RequiredEvidenceTests(unittest.TestCase):
    def test_presence_criterion_accepts_received_and_source_checked_documents(self):
        """CFG-01: an unverified document may satisfy a presence-only requirement; the condition is shown."""
        for condition in (
            "DOCUMENT_RECEIVED_UNVERIFIED",
            "OFFICIAL_SOURCE_CHECKED",
            "third_party_report_received_unverified",
            "THIRD_PARTY_REPORT_SOURCE_CHECKED",
        ):
            with self.subTest(condition=condition):
                result = _findings(
                    evidence=[{"evidence_type": "TEST_REPORT", "condition": condition}]
                )
                finding = next(
                    f
                    for f in result.findings
                    if f.rule == MatchingRule.REQUIRED_EVIDENCE
                )
                self.assertEqual(finding.outcome, CriterionOutcome.PASS)
                self.assertIn(condition.upper(), finding.detail)

    def test_source_check_criterion_rejects_unverified_documents(self):
        """CFG-01: an unverified document cannot satisfy a source-check requirement."""
        for condition in (
            "DOCUMENT_RECEIVED_UNVERIFIED",
            "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED",
        ):
            with self.subTest(condition=condition):
                self.assertEqual(
                    _evidence_outcome(condition, verification="source_check"),
                    CriterionOutcome.UNKNOWN,
                )
        for condition in (
            "OFFICIAL_SOURCE_CHECKED",
            "THIRD_PARTY_REPORT_SOURCE_CHECKED",
        ):
            with self.subTest(condition=condition):
                self.assertEqual(
                    _evidence_outcome(condition, verification="source_check"),
                    CriterionOutcome.PASS,
                )

    def test_a_declaration_permission_never_sets_the_assurance_level(self):
        """APR-15 (rules v2.2-rules-r5): with no verification, a declaration permission leaves the
        criterion incomplete, for required and preferred evidence alike."""
        requirement = requirement_payload(
            evidence_criteria=[
                {
                    "evidence_type": "TEST_REPORT",
                    "classification": "mandatory",
                    "declaration_permitted": True,
                }
            ]
        )
        prepared = prepare_requirement(BuyerRequirementInput(**requirement))
        self.assertEqual(
            prepared.values["mandatory_evidence"],
            (EvidenceRequirement("TEST_REPORT", None, True),),
        )
        for condition in ("SELF_DECLARED", "OFFICIAL_SOURCE_CHECKED"):
            with self.subTest(condition=condition):
                self.assertEqual(
                    _outcome(
                        MatchingRule.REQUIRED_EVIDENCE,
                        requirement,
                        evidence=[
                            {"evidence_type": "TEST_REPORT", "condition": condition}
                        ],
                    ),
                    CriterionOutcome.UNKNOWN,
                )
        [preferred] = evaluate_preferences(
            parse_preferences([], (EvidenceRequirement("TEST_REPORT", None, True),)),
            _values(
                evidence=[
                    {"evidence_type": "TEST_REPORT", "condition": "SELF_DECLARED"}
                ]
            ),
            TODAY,
        )
        self.assertEqual(preferred.outcome, PreferenceOutcome.UNKNOWN)

    def test_presence_without_a_declaration_permission_rejects_a_self_declaration(self):
        """APR-15: declaration_permitted false is an explicit No."""
        self.assertEqual(
            _evidence_outcome("SELF_DECLARED", declaration_permitted=False),
            CriterionOutcome.UNKNOWN,
        )

    def test_self_declaration_passes_only_where_explicitly_permitted(self):
        """CFG-01: Self-Declared evidence may pass only where the buyer criterion permits a declaration."""
        self.assertEqual(_evidence_outcome("SELF_DECLARED"), CriterionOutcome.UNKNOWN)
        self.assertEqual(
            _evidence_outcome("SELF_DECLARED", declaration_permitted=True),
            CriterionOutcome.PASS,
        )

    def test_reviewer_confirmed_failure_is_the_only_evidence_fail(self):
        """CFG-01: missing/expired/discrepant stays Unknown unless a Reviewer recorded a confirmed failure."""
        confirmed = {
            "reason": "Certificate number not on the issuer register",
            "audit_event_id": "evt-42",
        }
        for condition in ("NOT_PROVIDED", "EXPIRED", "DISCREPANCY"):
            with self.subTest(condition=condition):
                item = {
                    "evidence_type": "TEST_REPORT",
                    "condition": condition,
                    "reviewer_confirmed_failure": confirmed,
                }
                finding = next(
                    f
                    for f in _findings(evidence=[item]).findings
                    if f.rule == MatchingRule.REQUIRED_EVIDENCE
                )
                self.assertEqual(finding.outcome, CriterionOutcome.FAIL)
                self.assertIn("evt-42", finding.detail)

    def test_satisfying_item_outweighs_a_confirmed_failure_on_another_item(self):
        failed = {
            "evidence_type": "TEST_REPORT",
            "condition": "EXPIRED",
            "reviewer_confirmed_failure": {
                "reason": "Old certificate",
                "audit_event_id": "evt-1",
            },
        }
        current = {
            "evidence_type": "TEST_REPORT",
            "condition": "OFFICIAL_SOURCE_CHECKED",
        }
        self.assertEqual(
            _outcome(MatchingRule.REQUIRED_EVIDENCE, evidence=[failed, current]),
            CriterionOutcome.PASS,
        )

    def test_unusable_conditions_are_unknown_never_pass(self):
        for condition in (
            "NOT_PROVIDED",
            "EXPIRED",
            "DISCREPANCY",
            "NOT_APPLICABLE",
            "unreviewed",
            "",
        ):
            with self.subTest(condition=condition):
                self.assertEqual(
                    _outcome(
                        MatchingRule.REQUIRED_EVIDENCE,
                        evidence=[
                            {"evidence_type": "TEST_REPORT", "condition": condition}
                        ],
                    ),
                    CriterionOutcome.UNKNOWN,
                )

    def test_document_past_its_expiry_date_is_expired_whatever_its_condition(self):
        """v2.2 §7 EXPIRED, §9.2 rule 7: an expired document cannot satisfy a current requirement."""
        expired = {
            "evidence_type": "TEST_REPORT",
            "condition": "OFFICIAL_SOURCE_CHECKED",
            "expiry_date": "2026-11-30",
        }
        result = _findings(evidence=[expired])
        finding = next(
            f for f in result.findings if f.rule == MatchingRule.REQUIRED_EVIDENCE
        )
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("expired", finding.detail)
        self.assertEqual([n.condition for n in result.evidence_notes], ["EXPIRED"])

    def test_document_valid_on_the_evaluation_date_passes(self):
        current = {
            "evidence_type": "TEST_REPORT",
            "condition": "OFFICIAL_SOURCE_CHECKED",
            "expiry_date": "2026-12-01",
        }
        self.assertEqual(
            _outcome(MatchingRule.REQUIRED_EVIDENCE, evidence=[current]),
            CriterionOutcome.PASS,
        )

    def test_one_usable_item_among_unusable_ones_passes(self):
        items = [
            {"evidence_type": "TEST_REPORT", "condition": "EXPIRED"},
            {
                "evidence_type": "TEST_REPORT",
                "condition": "DOCUMENT_RECEIVED_UNVERIFIED",
            },
        ]
        self.assertEqual(
            _outcome(MatchingRule.REQUIRED_EVIDENCE, evidence=items),
            CriterionOutcome.PASS,
        )

    def test_missing_evidence_is_unknown_not_proof_of_absence(self):
        finding = next(
            f
            for f in _findings(evidence=[]).findings
            if f.rule == MatchingRule.REQUIRED_EVIDENCE
        )
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("not proof of absence", finding.detail)

    def test_engine_never_invents_a_confirmed_failure(self):
        """CFG-02: no input other than a Reviewer-confirmed failure can make evidence FAIL."""
        for requirement in (
            EvidenceRequirement("TEST_REPORT"),
            EvidenceRequirement("TEST_REPORT", EvidenceVerification.SOURCE_CHECK),
        ):
            with self.subTest(requirement=requirement):
                self.assertEqual(
                    assess_evidence(requirement, (), TODAY).outcome,
                    CriterionOutcome.UNKNOWN,
                )


def _evidence_finding(items: list[dict], verification: str = "source_check"):
    requirement = requirement_payload(
        evidence_criteria=[
            {
                "evidence_type": "TEST_REPORT",
                "classification": "mandatory",
                "verification": verification,
            }
        ]
    )
    [finding] = [
        f
        for f in _findings(requirement, evidence=items).findings
        if f.rule == MatchingRule.REQUIRED_EVIDENCE
    ]
    return finding


def _report(condition: str, audit_event_id: str | None = None) -> dict:
    item = {"evidence_type": "TEST_REPORT", "condition": condition}
    if audit_event_id is not None:
        item["reviewer_confirmed_failure"] = {
            "reason": f"Synthetic reason {audit_event_id}",
            "audit_event_id": audit_event_id,
        }
    return item


class ConfirmedFailureAmongSeveralDocumentsTests(unittest.TestCase):
    """APR-43 clarification 1 (BNCS, 25 Dec 2026), rules v2.2-rules-r4."""

    def test_a_document_with_a_confirmed_failure_never_satisfies_the_criterion(self):
        """Even a source-checked document cannot satisfy it once a Reviewer confirmed a failure."""
        for verification, condition in (
            ("source_check", "OFFICIAL_SOURCE_CHECKED"),
            ("source_check", "THIRD_PARTY_REPORT_SOURCE_CHECKED"),
            ("presence", "DOCUMENT_RECEIVED_UNVERIFIED"),
        ):
            with self.subTest(condition=condition):
                finding = _evidence_finding([_report(condition, "evt-1")], verification)
                self.assertEqual(finding.outcome, CriterionOutcome.FAIL)
                self.assertIn("evt-1", finding.detail)
                self.assertIn("Synthetic reason evt-1", finding.detail)

    def test_another_satisfying_document_still_passes(self):
        finding = _evidence_finding(
            [
                _report("OFFICIAL_SOURCE_CHECKED", "evt-1"),
                _report("THIRD_PARTY_REPORT_SOURCE_CHECKED"),
            ]
        )
        self.assertEqual(finding.outcome, CriterionOutcome.PASS)
        self.assertIn("THIRD_PARTY_REPORT_SOURCE_CHECKED", finding.detail)

    def test_an_open_document_without_a_confirmed_failure_keeps_it_unknown(self):
        """One failed and one unverified, expired, discrepant or missing document: UNKNOWN, not FAIL."""
        for open_condition in (
            "DOCUMENT_RECEIVED_UNVERIFIED",
            "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED",
            "EXPIRED",
            "DISCREPANCY",
            "NOT_PROVIDED",
        ):
            with self.subTest(open_condition=open_condition):
                finding = _evidence_finding(
                    [_report("EXPIRED", "evt-1"), _report(open_condition)]
                )
                self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
                self.assertIn("1 of 2 documents", finding.detail)
                self.assertIn("evt-1", finding.detail)

    def test_the_order_of_the_documents_does_not_change_the_result(self):
        failed = _report("OFFICIAL_SOURCE_CHECKED", "evt-1")
        unverified = _report("DOCUMENT_RECEIVED_UNVERIFIED")
        for items in ([failed, unverified], [unverified, failed]):
            with self.subTest(first=items[0]["condition"]):
                self.assertEqual(
                    _evidence_finding(items).outcome, CriterionOutcome.UNKNOWN
                )

    def test_fail_only_when_every_document_of_the_type_has_a_confirmed_failure(self):
        finding = _evidence_finding(
            [
                _report("EXPIRED", "evt-1"),
                _report("OFFICIAL_SOURCE_CHECKED", "evt-2"),
            ]
        )
        self.assertEqual(finding.outcome, CriterionOutcome.FAIL)
        self.assertIn("every document", finding.detail)
        self.assertIn("evt-1", finding.detail)
        self.assertIn("evt-2", finding.detail)

    def test_documents_of_another_type_are_not_counted(self):
        """Only documents of the criterion's own evidence type decide its result."""
        other_type = {
            "evidence_type": "PHYTOSANITARY_CERTIFICATE",
            "condition": "DOCUMENT_RECEIVED_UNVERIFIED",
        }
        finding = _evidence_finding([_report("EXPIRED", "evt-1"), other_type])
        self.assertEqual(finding.outcome, CriterionOutcome.FAIL)

    def test_a_missing_assurance_level_stays_unknown_even_with_a_confirmed_failure(
        self,
    ):
        """Configuration v1.3: an incomplete criterion is Unknown whatever evidence is recorded."""
        item = _values(evidence=[_report("EXPIRED", "evt-1")])["evidence"]
        assessment = assess_evidence(EvidenceRequirement("TEST_REPORT"), item, TODAY)
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)

    def test_lab_report_day_0_to_90_is_current_and_day_91_is_expired(self):
        """NEW-40 / APR-48: day 0 and day 90 pass; day 91 gives UNKNOWN + EVIDENCE_EXPIRED."""
        for age_days, expected_outcome, expected_code in (
            (0, CriterionOutcome.PASS, None),
            (90, CriterionOutcome.PASS, None),
            (91, CriterionOutcome.UNKNOWN, "EVIDENCE_EXPIRED"),
        ):
            test_date = TODAY - timedelta(days=age_days)
            with self.subTest(age_days=age_days):
                items = _values(
                    evidence=[
                        {
                            "evidence_type": "LAB_REPORT",
                            "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                            "test_date": test_date.isoformat(),
                            "lot_number": "LOT-A1",
                        }
                    ]
                )["evidence"]
                assessment = assess_evidence(
                    EvidenceRequirement(
                        "LAB_REPORT",
                        EvidenceVerification.SOURCE_CHECK,
                        lot_number="LOT-A1",
                    ),
                    items,
                    TODAY,
                )
                self.assertEqual(assessment.outcome, expected_outcome)
                self.assertEqual(assessment.reason_code, expected_code)

    def test_future_test_date_is_invalid_and_stays_unknown(self):
        """NEW-40 / 31 Dec direction: a future test date is invalid and cannot satisfy."""
        future = TODAY + timedelta(days=1)
        items = _values(
            evidence=[
                {
                    "evidence_type": "LAB_REPORT",
                    "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    "test_date": future.isoformat(),
                    "lot_number": "LOT-A1",
                }
            ]
        )["evidence"]
        assessment = assess_evidence(
            EvidenceRequirement(
                "LAB_REPORT",
                EvidenceVerification.SOURCE_CHECK,
                lot_number="LOT-A1",
            ),
            items,
            TODAY,
        )
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("future", assessment.detail)

    def test_lot_mismatch_gives_unknown_with_evidence_scope_mismatch(self):
        """NEW-40 / APR-48: a different tested lot gives UNKNOWN + EVIDENCE_SCOPE_MISMATCH."""
        items = _values(
            evidence=[
                {
                    "evidence_type": "LAB_REPORT",
                    "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    "test_date": TODAY.isoformat(),
                    "lot_number": "LOT-OTHER",
                }
            ]
        )["evidence"]
        assessment = assess_evidence(
            EvidenceRequirement(
                "LAB_REPORT",
                EvidenceVerification.SOURCE_CHECK,
                lot_number="LOT-REQ",
            ),
            items,
            TODAY,
        )
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
        self.assertEqual(assessment.reason_code, "EVIDENCE_SCOPE_MISMATCH")

    def test_missing_evidence_emits_missing_evidence_reason_code(self):
        """NEW-40 / 31 Dec direction: missing evidence gives UNKNOWN + MISSING_EVIDENCE."""
        assessment = assess_evidence(
            EvidenceRequirement("LAB_REPORT", EvidenceVerification.SOURCE_CHECK),
            (),
            TODAY,
        )
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
        self.assertEqual(assessment.reason_code, "MISSING_EVIDENCE")

    def test_confirmed_failure_only_fails_when_applicable_to_required_lot(self):
        """NEW-39 / NEW-40: a confirmed failure on a different lot does not fail the required lot."""
        items = _values(
            evidence=[
                {
                    "evidence_type": "LAB_REPORT",
                    "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    "test_date": TODAY.isoformat(),
                    "lot_number": "LOT-OTHER",
                    "reviewer_confirmed_failure": {
                        "reason": "Contaminated sample",
                        "audit_event_id": "evt-lot-other",
                    },
                }
            ]
        )["evidence"]
        assessment = assess_evidence(
            EvidenceRequirement(
                "LAB_REPORT",
                EvidenceVerification.SOURCE_CHECK,
                lot_number="LOT-REQ",
            ),
            items,
            TODAY,
        )
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
        self.assertEqual(assessment.reason_code, "EVIDENCE_SCOPE_MISMATCH")
        self.assertIn("LOT-OTHER", assessment.detail)

    def _assess(self, evidence_type, lot_number, *items):
        evidence = _values(
            evidence=[
                {
                    "evidence_type": evidence_type,
                    "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    **item,
                }
                for item in items
            ]
        )["evidence"]
        return assess_evidence(
            EvidenceRequirement(
                evidence_type,
                EvidenceVerification.SOURCE_CHECK,
                lot_number=lot_number,
            ),
            evidence,
            TODAY,
        )

    def test_the_90_day_rule_covers_laboratory_reports_only(self):
        """APR-45: an old test date expires a laboratory report, not other dated evidence."""
        old = {"test_date": (TODAY - timedelta(days=91)).isoformat()}
        for evidence_type in ("LAB_REPORT", "Test Report", "PRODUCT_TEST_REPORT"):
            with self.subTest(evidence_type=evidence_type):
                token = evidence_type.upper().replace(" ", "_")
                assessment = self._assess(token, "", old)
                self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
                self.assertEqual(assessment.reason_code, "EVIDENCE_EXPIRED")
        for evidence_type in ("ISO_CERTIFICATE", "EXPORT_LICENSE"):
            with self.subTest(evidence_type=evidence_type):
                assessment = self._assess(evidence_type, "", old)
                self.assertEqual(assessment.outcome, CriterionOutcome.PASS)
                self.assertIsNone(assessment.reason_code)

    def test_a_report_for_another_lot_does_not_hide_the_expired_code(self):
        """M6-AC1: a wrong-lot document is not in the applicable set."""
        expired = {
            "test_date": (TODAY - timedelta(days=91)).isoformat(),
            "lot_number": "LOT-REQ",
        }
        other_lot = {"test_date": TODAY.isoformat(), "lot_number": "LOT-OTHER"}
        assessment = self._assess("LAB_REPORT", "LOT-REQ", expired, other_lot)
        self.assertEqual(assessment.outcome, CriterionOutcome.UNKNOWN)
        self.assertEqual(assessment.reason_code, "EVIDENCE_EXPIRED")

    def test_a_confirmed_failure_on_the_required_lot_fails_despite_another_lot(self):
        """M6-AC1: FAIL when every document for the required lot has a confirmed failure."""
        failed = {
            "lot_number": "LOT-REQ",
            "reviewer_confirmed_failure": {
                "reason": "Synthetic reason",
                "audit_event_id": "evt-req",
            },
        }
        assessment = self._assess(
            "LAB_REPORT", "LOT-REQ", failed, {"lot_number": "LOT-OTHER"}
        )
        self.assertEqual(assessment.outcome, CriterionOutcome.FAIL)
        self.assertIn("evt-req", assessment.detail)

    def test_two_required_lots_are_never_satisfied_by_one_report(self):
        """A type listed for two lots stays Unknown, in either order; the same lot twice is fine."""
        for lots, expected in (
            (("LOT-A", "LOT-B"), CriterionOutcome.UNKNOWN),
            (("LOT-B", "LOT-A"), CriterionOutcome.UNKNOWN),
            (("LOT-A", "lot-a"), CriterionOutcome.PASS),
        ):
            with self.subTest(lots=lots):
                requirement = requirement_payload(
                    evidence_criteria=[
                        {
                            "evidence_type": "LAB_REPORT",
                            "classification": "mandatory",
                            "verification": "source_check",
                            "lot_number": lot,
                        }
                        for lot in lots
                    ]
                )
                evidence = [
                    {
                        "evidence_type": "LAB_REPORT",
                        "condition": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                        "test_date": TODAY.isoformat(),
                        "lot_number": "LOT-A",
                    }
                ]
                [finding] = [
                    f
                    for f in _findings(requirement, evidence=evidence).findings
                    if f.rule == MatchingRule.REQUIRED_EVIDENCE
                ]
                self.assertEqual(finding.outcome, expected)


class AttributeCriterionTests(unittest.TestCase):
    def _eval(self, key, operator, value, declared):
        criterion = parse_criterion(key, operator, value, "p")
        return evaluate_criterion(
            criterion, _values(declared_attributes=declared)
        ).outcome

    def test_text_equality_is_case_and_separator_insensitive(self):
        self.assertEqual(
            self._eval(
                "spec.grade", "equals", {"value": "ss-316"}, {"spec.grade": "SS 316"}
            ),
            CriterionOutcome.PASS,
        )

    def test_numeric_comparisons(self):
        declared = {"spec.brix": 15}
        self.assertEqual(
            self._eval("spec.brix", "between", {"value": [14, 16]}, declared),
            CriterionOutcome.PASS,
        )
        self.assertEqual(
            self._eval("spec.brix", "gte", {"value": 16}, declared),
            CriterionOutcome.FAIL,
        )
        self.assertEqual(
            self._eval("spec.brix", "lte", {"value": 15}, declared),
            CriterionOutcome.PASS,
        )

    def test_undeclared_attribute_is_unknown(self):
        self.assertEqual(
            self._eval("spec.brix", "gte", {"value": 14}, {}), CriterionOutcome.UNKNOWN
        )

    def test_unit_mismatch_is_unknown(self):
        declared = {"spec.bore": {"value": 4, "unit": "CM"}}
        self.assertEqual(
            self._eval("spec.bore", "equals", {"value": 40, "unit": "MM"}, declared),
            CriterionOutcome.UNKNOWN,
        )

    def test_non_numeric_declared_value_is_unknown(self):
        self.assertEqual(
            self._eval("spec.brix", "gte", {"value": 14}, {"spec.brix": "high"}),
            CriterionOutcome.UNKNOWN,
        )

    def test_export_and_language_attributes_are_rule_9(self):
        criterion = parse_criterion(
            "language.mandarin_label", "equals", {"value": True}, "p"
        )
        self.assertEqual(criterion.rule, MatchingRule.EXPORT_LANGUAGE)


class CriterionValidationTests(unittest.TestCase):
    def _invalid(self, key, operator, value):
        with self.assertRaises(InvalidRequestError):
            parse_criterion(key, operator, value, "requirement.mandatory_criteria.0")

    def test_unknown_key_rejected(self):
        self._invalid("colour", "equals", {"value": "red"})

    def test_bare_prefix_rejected(self):
        self._invalid("spec.", "equals", {"value": "x"})

    def test_unsupported_operator_rejected(self):
        self._invalid("spec.grade", "approximately", {"value": "x"})
        self._invalid("origin_country", "gte", {"value": "IN"})

    def test_bad_between_rejected(self):
        self._invalid("spec.brix", "between", {"value": [16, 14]})
        self._invalid("spec.brix", "between", {"value": 14})

    def test_measured_criterion_needs_a_unit(self):
        self._invalid("moq", "lte", {"value": 10})

    def test_unrecognised_code_rejected(self):
        self._invalid("origin_country", "equals", {"value": "Atlantis"})
        self._invalid(
            "origin_country", "equals", {"value": "India"}
        )  # CFG-12: never mapped

    def test_lead_time_criterion_must_be_in_days(self):
        """CFG-09."""
        self._invalid("lead_time", "lte", {"value": 4, "unit": "WEEKS"})
        parse_criterion("lead_time", "lte", {"value": 30, "unit": "days"}, "p")

    def test_capacity_criterion_is_monthly_only(self):
        """CFG-08."""
        self._invalid("capacity", "gte", {"value": 100, "unit": "KG", "period": "YEAR"})
        self.assertEqual(
            parse_criterion(
                "capacity", "gte", {"value": 100, "unit": "KG"}, "p"
            ).period,
            "MONTH",
        )

    def test_price_criterion_needs_basis_and_price_unit(self):
        """CFG-07: currency, unit and basis must all be stated so they can match exactly."""
        self._invalid(
            "price_max", "lte", {"value": 20, "currency": "USD", "price_unit": "PIECE"}
        )
        self._invalid(
            "price_max", "lte", {"value": 20, "currency": "USD", "basis": "FOB"}
        )

    def test_export_and_language_criteria_are_never_mandatory(self):
        """CFG-10: no export-market or language criterion is mandatory in the MVP."""
        for criterion in (
            {
                "criterion_key": "origin_country",
                "operator": "equals",
                "value": {"value": "IN"},
            },
            {
                "criterion_key": "language.mandarin_label",
                "operator": "equals",
                "value": {"value": True},
            },
            {
                "criterion_key": "export.licence",
                "operator": "equals",
                "value": {"value": "yes"},
            },
        ):
            with self.subTest(key=criterion["criterion_key"]):
                requirement = BuyerRequirementInput(
                    **requirement_payload(mandatory_criteria=[criterion])
                )
                with self.assertRaises(InvalidRequestError):
                    build_rule_plan(
                        prepare_requirement(requirement), requirement.mandatory_criteria
                    )

    def test_duplicate_keys_rejected(self):
        requirement = BuyerRequirementInput(
            **requirement_payload(
                mandatory_criteria=[
                    {
                        "criterion_key": "spec.grade",
                        "operator": "equals",
                        "value": {"value": "a"},
                    },
                    {
                        "criterion_key": "spec.grade",
                        "operator": "equals",
                        "value": {"value": "b"},
                    },
                ]
            )
        )
        with self.assertRaises(InvalidRequestError):
            build_rule_plan(
                prepare_requirement(requirement), requirement.mandatory_criteria
            )

    def test_country_criterion_still_evaluates_as_a_preference_criterion(self):
        criterion = parse_criterion("origin_country", "equals", {"value": "IN"}, "p")
        finding = evaluate_criterion(criterion, _values())
        self.assertEqual(
            (finding.rule, finding.outcome),
            (MatchingRule.EXPORT_LANGUAGE, CriterionOutcome.PASS),
        )
        self.assertEqual(
            evaluate_criterion(criterion, _values(origin="India")).outcome,
            CriterionOutcome.UNKNOWN,
        )

    def test_price_criterion_respects_basis_and_price_unit(self):
        basis = parse_criterion(
            "price_min",
            "lte",
            {"value": 20, "currency": "USD", "basis": "CIF", "price_unit": "PIECE"},
            "p",
        )
        self.assertEqual(
            evaluate_criterion(basis, _values()).outcome, CriterionOutcome.UNKNOWN
        )
        unit = parse_criterion(
            "price_min",
            "lte",
            {"value": 20, "currency": "USD", "basis": "FOB", "price_unit": "KILOGRAM"},
            "p",
        )
        self.assertEqual(
            evaluate_criterion(unit, _values()).outcome, CriterionOutcome.UNKNOWN
        )
        same = parse_criterion(
            "price_min",
            "lte",
            {"value": 20, "currency": "USD", "basis": "FOB", "price_unit": "PIECE"},
            "p",
        )
        self.assertEqual(
            evaluate_criterion(same, _values()).outcome, CriterionOutcome.PASS
        )


class PreferenceTests(unittest.TestCase):
    def _prefs(self, preferences, preferred_evidence=()):
        parsed = parse_preferences(
            [PreferenceCriteriaInput(**p) for p in preferences], preferred_evidence
        )
        return evaluate_preferences(
            parsed,
            _values(
                declared_attributes={"spec.finish": "polished"},
                evidence=[{"evidence_type": "ISO", "condition": "EXPIRED"}],
            ),
            TODAY,
        )

    def test_structured_preference_met_and_not_met(self):
        results = self._prefs(
            [
                {
                    "preference_key": "spec.finish",
                    "value": {"operator": "equals", "value": "polished"},
                },
                {
                    "preference_key": "lead_time",
                    "value": {"operator": "lte", "value": 20, "unit": "DAYS"},
                },
            ]
        )
        self.assertEqual(
            [r.outcome for r in results],
            [PreferenceOutcome.MET, PreferenceOutcome.NOT_MET],
        )

    def test_free_text_and_unusable_evidence_are_unknown(self):
        results = self._prefs(
            [{"preference_key": "free_text_1", "value": {"text": "Fast"}}],
            (EvidenceRequirement("ISO"),),
        )
        self.assertEqual(
            [r.outcome for r in results],
            [PreferenceOutcome.UNKNOWN, PreferenceOutcome.UNKNOWN],
        )

    def test_preferred_evidence_follows_the_apr43_rule_for_confirmed_failures(self):
        """Preferred evidence is judged like required evidence (rules v2.2-rules-r4)."""
        requirement = (
            EvidenceRequirement("TEST_REPORT", EvidenceVerification.SOURCE_CHECK),
        )
        parsed = parse_preferences([], requirement)
        cases = (
            ([_report("OFFICIAL_SOURCE_CHECKED", "evt-1")], PreferenceOutcome.NOT_MET),
            (
                [_report("EXPIRED", "evt-1"), _report("DOCUMENT_RECEIVED_UNVERIFIED")],
                PreferenceOutcome.UNKNOWN,
            ),
            (
                [_report("EXPIRED", "evt-1"), _report("OFFICIAL_SOURCE_CHECKED")],
                PreferenceOutcome.MET,
            ),
        )
        for items, expected in cases:
            with self.subTest(items=[i["condition"] for i in items]):
                [result] = evaluate_preferences(parsed, _values(evidence=items), TODAY)
                self.assertEqual(result.outcome, expected)

    def test_duplicate_preference_keys_rejected(self):
        with self.assertRaises(InvalidRequestError):
            parse_preferences(
                [PreferenceCriteriaInput(preference_key="evidence.ISO", value={})],
                (EvidenceRequirement("ISO"),),
            )

    def test_language_preference_is_allowed(self):
        """CFG-10 forbids mandatory export/language criteria, not preferences."""
        results = self._prefs(
            [
                {
                    "preference_key": "language.mandarin_label",
                    "value": {"operator": "equals", "value": True},
                }
            ]
        )
        self.assertEqual([r.outcome for r in results], [PreferenceOutcome.UNKNOWN])


class DictionaryAttributeTests(unittest.TestCase):
    """NEW-54 / APR-14 (BNCS, 31 Dec 2026): four non-grade attributes, switched OFF by default."""

    def _eval(self, key, operator, value, declared, *, dictionary_enabled=True):
        criterion = parse_criterion(
            key, operator, value, "p", dictionary_enabled=dictionary_enabled
        )
        return evaluate_criterion(
            criterion,
            _values(declared_attributes=declared),
            dictionary_enabled=dictionary_enabled,
        )

    def test_switch_is_off_by_default_and_preserves_existing_behaviour(self):
        from ai_matching.core.config import dictionary_attributes_enabled

        self.assertFalse(dictionary_attributes_enabled({}))
        finding = self._eval(
            "spec.grade",
            "equals",
            {"value": "GRADE_I"},
            {"spec.grade": "GRADE_I"},
            dictionary_enabled=False,
        )
        self.assertEqual(finding.outcome, CriterionOutcome.PASS)
        self.assertIsNone(finding.reason_code)

    def test_grade_and_unknown_keys_are_refused_when_dictionary_enabled(self):
        for bad_key in (
            "spec.grade",
            "spec.foreign_matter",
            "spec.brix",
            "spec.AGF-A-001",
            "spec.AGF-A-007",
            "AGF-A-001",
            "AGF-A-007",
        ):
            with (
                self.subTest(key=bad_key),
                self.assertRaises(InvalidRequestError),
            ):
                parse_criterion(
                    bad_key,
                    "equals",
                    {"value": "X"},
                    "requirement.mandatory_criteria.0",
                    dictionary_enabled=True,
                )

    def test_unsupported_operators_and_invalid_pct_mass_inputs_refused(self):
        invalid_cases = (
            ("spec.product_form", "equals", {"value": "POWDER"}),
            ("spec.packaging_type", "equals", {"value": "PP_BAG"}),
            ("spec.packaging_type", "in", {"value": ["BAG", "JUTE_BAG"]}),
            ("spec.product_form", "not_equals", {"value": "WHOLE"}),
            ("spec.packaging_type", "lte", {"value": "BAG"}),
            ("spec.moisture_content", "not_equals", {"value": 10, "unit": "PCT_MASS"}),
            ("spec.moisture_content", "lte", {"value": 10}),
            ("spec.moisture_content", "lte", {"value": 10, "unit": "GRAM"}),
            ("spec.moisture_content", "lte", {"value": -0.1, "unit": "PCT_MASS"}),
            ("spec.moisture_content", "lte", {"value": 100.1, "unit": "PCT_MASS"}),
            ("spec.moisture_content", "lte", {"value": 10.25, "unit": "PCT_MASS"}),
            (
                "spec.extraneous_matter",
                "between",
                {"value": [1.0, 2.55], "unit": "PCT_MASS"},
            ),
        )
        for key, op, val in invalid_cases:
            with (
                self.subTest(key=key, op=op, val=val),
                self.assertRaises(InvalidRequestError),
            ):
                parse_criterion(
                    key,
                    op,
                    val,
                    "requirement.mandatory_criteria.0",
                    dictionary_enabled=True,
                )

    def test_code_attributes_positive_negative_missing_and_invalid(self):
        for key, target, good, bad, invalid in (
            ("spec.product_form", "WHOLE", "whole", "GROUND", "POWDER"),
            (
                "spec.packaging_type",
                ["BAG", "CARTON"],
                "carton",
                "DRUM",
                "PP_BAG",
            ),
        ):
            op = "in" if isinstance(target, list) else "equals"
            with self.subTest(key=key, case="pass"):
                f = self._eval(key, op, {"value": target}, {key: good})
                self.assertEqual(f.outcome, CriterionOutcome.PASS)
                self.assertEqual(f.reason_code, "VALUE_MATCH")
            with self.subTest(key=key, case="fail"):
                f = self._eval(key, op, {"value": target}, {key: bad})
                self.assertEqual(f.outcome, CriterionOutcome.FAIL)
                self.assertEqual(f.reason_code, "VALUE_MISMATCH")
            with self.subTest(key=key, case="missing"):
                f = self._eval(key, op, {"value": target}, {})
                self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)
                self.assertEqual(f.reason_code, "VALUE_MISSING")
            with self.subTest(key=key, case="invalid_candidate_code"):
                f = self._eval(key, op, {"value": target}, {key: invalid})
                self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)
                self.assertEqual(f.reason_code, "VALUE_INVALID")

        # Even if a ParsedCriterion held the same invalid code on both sides, an
        # invalid candidate code still returns UNKNOWN.
        from ai_matching.services.eligibility import ParsedCriterion

        for key, invalid in (
            ("spec.product_form", "POWDER"),
            ("spec.packaging_type", "PP_BAG"),
        ):
            criterion = ParsedCriterion(
                MatchingRule.TECHNICAL_SPECIFICATION, key, "equals", target=invalid
            )
            f = evaluate_criterion(
                criterion,
                _values(declared_attributes={key: invalid}),
                dictionary_enabled=True,
            )
            self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)

    def test_pct_mass_attributes_positive_negative_missing_invalid_and_wrong_unit(
        self,
    ):
        for key in ("spec.moisture_content", "spec.extraneous_matter"):
            crit = {"value": 10.5, "unit": "PCT_MASS"}
            form = {"spec.product_form": "WHOLE"}
            with self.subTest(key=key, case="pass"):
                f = self._eval(
                    key, "lte", crit, {**form, key: {"value": 9.5, "unit": "PCT_MASS"}}
                )
                self.assertEqual(f.outcome, CriterionOutcome.PASS)
                self.assertEqual(f.reason_code, "VALUE_MATCH")
            with self.subTest(key=key, case="fail"):
                f = self._eval(
                    key, "lte", crit, {**form, key: {"value": 11.0, "unit": "PCT_MASS"}}
                )
                self.assertEqual(f.outcome, CriterionOutcome.FAIL)
                self.assertEqual(f.reason_code, "VALUE_MISMATCH")
            with self.subTest(key=key, case="missing"):
                f = self._eval(key, "lte", crit, form)
                self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)
                self.assertEqual(f.reason_code, "VALUE_MISSING")
            with self.subTest(key=key, case="wrong_unit"):
                f = self._eval(
                    key, "lte", crit, {**form, key: {"value": 9.5, "unit": "GRAM"}}
                )
                self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)
                self.assertEqual(f.reason_code, "UNIT_MISMATCH")
            for bad_val in ("not_a_number", -0.1, 100.1, 9.55):
                with self.subTest(key=key, case="invalid", val=bad_val):
                    f = self._eval(
                        key,
                        "lte",
                        crit,
                        {**form, key: {"value": bad_val, "unit": "PCT_MASS"}},
                    )
                    self.assertEqual(f.outcome, CriterionOutcome.UNKNOWN)
                    self.assertEqual(f.reason_code, "VALUE_INVALID")

    def test_extraneous_matter_applies_only_to_approved_type_and_form_pairs(self):
        """Dictionary v0.9.2 AGF-C-005: cumin WHOLE/CRACKED and black pepper WHOLE only."""
        key = "spec.extraneous_matter"
        for product_type, form, applicable in (
            ("CUMIN_SEEDS", "WHOLE", True),
            ("CUMIN_SEEDS", "CRACKED", True),
            ("CUMIN_SEEDS", "GROUND", False),
            ("BLACK_PEPPER", "WHOLE", True),
            ("BLACK_PEPPER", "CRACKED", False),
            ("BLACK_PEPPER", "GROUND", False),
            ("CUMIN_SEEDS", None, False),
            ("CUMIN_SEEDS", "POWDER", False),
        ):
            declared = {key: {"value": 1.0, "unit": "PCT_MASS"}}
            if form is not None:
                declared["spec.product_form"] = form
            values = _values(
                product_type_code=product_type, declared_attributes=declared
            )
            for limit, compared in (
                (3, CriterionOutcome.PASS),
                (0.5, CriterionOutcome.FAIL),
            ):
                with self.subTest(product_type=product_type, form=form, limit=limit):
                    criterion = parse_criterion(
                        key,
                        "lte",
                        {"value": limit, "unit": "PCT_MASS"},
                        "p",
                        dictionary_enabled=True,
                    )
                    f = evaluate_criterion(criterion, values, dictionary_enabled=True)
                    self.assertEqual(
                        f.outcome, compared if applicable else CriterionOutcome.UNKNOWN
                    )
                    if not applicable:
                        self.assertIsNone(f.reason_code)


if __name__ == "__main__":
    unittest.main()
