"""
Unit Tests: v2.2 deterministic rules engine end to end (NEW-01).

Covers Baseline v2.2 AC-12 to AC-18, the §11 worked examples A, B and C, the
§9.3 result logic, D-26 explicit failure with no partial results, the request
contract and engine configuration. No embedding provider, model, weight or
score is involved anywhere (D-21).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import re
import unittest
from datetime import date
from unittest import mock

from pydantic import ValidationError

from ai_matching.core.config import load_settings
from ai_matching.core.constants import (
    CONTRACT_VERSION,
    MAX_CANDIDATES_PER_REQUEST,
    RULES_VERSION,
    CriterionOutcome,
    EligibilityResult,
    MatchingRule,
    PreferenceOutcome,
)
from ai_matching.core.exceptions import (
    CategoryNotActiveError,
    ConfigurationError,
    InvalidRequestError,
    RequirementIncompleteError,
    RequirementNotReadyError,
    RuleEvaluationError,
)
from ai_matching.schemas.matching import MatchRequest
from ai_matching.schemas.result import CandidateResult, MandatoryFinding, MatchResponse
from ai_matching.services import matching_pipeline
from ai_matching.services.matching_pipeline import run_pipeline
from ai_matching.tests.factories import (
    WORKED_EXAMPLE_CATEGORIES,
    candidate_payload,
    match_request_payload,
    requirement_payload,
    worked_example_a,
    worked_example_b,
    worked_example_c,
)


def _run(candidates=None, requirement=None, **overrides) -> MatchResponse:
    return run_pipeline(
        MatchRequest(**match_request_payload(candidates, requirement, **overrides))
    )


def _worked(body: dict) -> MatchResponse:
    """The v2.2 §11 examples illustrate rule logic in categories that are Phase 2 for the MVP."""
    return run_pipeline(
        MatchRequest(**body), active_categories=WORKED_EXAMPLE_CATEGORIES
    )


def _only(response: MatchResponse) -> CandidateResult:
    assert len(response.results) == 1
    return response.results[0]


def _by_rule(result: CandidateResult) -> dict[MatchingRule, list[CriterionOutcome]]:
    found: dict[MatchingRule, list[CriterionOutcome]] = {}
    for finding in result.mandatory_findings:
        found.setdefault(finding.rule, []).append(finding.outcome)
    return found


_PERCENT_OR_SCORE = re.compile(
    r"\d\s*%|\bscore\b|\bconfidence\b|\bweight", re.IGNORECASE
)


class ProductTypeScopeTests(unittest.TestCase):
    """BNCS Q5: the gate exists only for a category with approved product types (AGRICULTURE_FOOD)."""

    def test_worked_example_categories_have_no_product_type_gate(self):
        for build in (worked_example_a, worked_example_b, worked_example_c):
            with self.subTest(example=build.__name__):
                result = _only(_worked(build()))
                self.assertNotIn(MatchingRule.PRODUCT_TYPE, _by_rule(result))

    def test_requirement_in_a_category_without_product_types_must_not_name_one(self):
        body = worked_example_c()
        body["requirement"]["product_type_code"] = "CUMIN_SEEDS"
        with self.assertRaises(RequirementIncompleteError) as raised:
            _worked(body)
        self.assertIn("requirement.product_type_code", raised.exception.field_errors)

    def test_candidate_product_type_is_ignored_where_no_gate_exists(self):
        body = worked_example_c()
        body["candidates"][0]["product_type_code"] = "BLACK_PEPPER"
        result = _only(_worked(body))
        self.assertEqual(result.eligibility_result, EligibilityResult.NOT_ELIGIBLE)
        self.assertNotIn(MatchingRule.PRODUCT_TYPE, _by_rule(result))


class WorkedExampleTests(unittest.TestCase):
    """Baseline v2.2 §11 — the three worked examples reproduce exactly."""

    def test_example_a_eligible_engineering_component(self):
        result = _only(_worked(worked_example_a()))
        self.assertEqual(result.eligibility_result, EligibilityResult.ELIGIBLE)
        self.assertEqual(
            _by_rule(result),
            {
                MatchingRule.CATEGORY_FIT: [CriterionOutcome.PASS],
                MatchingRule.TECHNICAL_SPECIFICATION: [
                    CriterionOutcome.PASS,
                    CriterionOutcome.PASS,
                ],
                MatchingRule.QUANTITY_CAPACITY: [CriterionOutcome.PASS],
                MatchingRule.MOQ: [CriterionOutcome.PASS],
                MatchingRule.LEAD_TIME_DELIVERY: [CriterionOutcome.PASS],
                MatchingRule.REQUIRED_EVIDENCE: [CriterionOutcome.PASS],
            },
        )
        # "ISO preference Met, but certificate remains unverified and is shown with that limitation."
        self.assertTrue(result.preferences_evaluated)
        self.assertEqual((result.preferences_met, result.preferences_total), (1, 1))
        iso = result.preference_findings[0]
        self.assertEqual(
            (iso.preference_key, iso.outcome),
            ("evidence.ISO_CERTIFICATE", PreferenceOutcome.MET),
        )
        self.assertIn("DOCUMENT_RECEIVED_UNVERIFIED", iso.detail)
        self.assertIn("not verified", iso.detail)

    def test_example_b_information_required_shelf_stable_food(self):
        result = _only(_worked(worked_example_b()))
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )
        self.assertEqual(
            _by_rule(result),
            {
                MatchingRule.CATEGORY_FIT: [CriterionOutcome.PASS],
                MatchingRule.TECHNICAL_SPECIFICATION: [
                    CriterionOutcome.UNKNOWN
                ],  # specification Partial
                MatchingRule.QUANTITY_CAPACITY: [CriterionOutcome.PASS],
                MatchingRule.MOQ: [CriterionOutcome.PASS],
                MatchingRule.LEAD_TIME_DELIVERY: [CriterionOutcome.PASS],
                MatchingRule.REQUIRED_EVIDENCE: [
                    CriterionOutcome.UNKNOWN
                ],  # report is expired
            },
        )
        evidence = next(
            f
            for f in result.mandatory_findings
            if f.rule == MatchingRule.REQUIRED_EVIDENCE
        )
        self.assertIn("expired", evidence.detail)
        # "Preference findings: Not evaluated because mandatory information is unresolved."
        self.assertFalse(result.preferences_evaluated)
        self.assertEqual(result.preference_findings, [])
        self.assertTrue(
            any(
                line.startswith("Preferences not evaluated")
                for line in result.explanation
            )
        )

    def test_example_c_not_eligible_for_this_requirement(self):
        result = _only(_worked(worked_example_c()))
        self.assertEqual(result.eligibility_result, EligibilityResult.NOT_ELIGIBLE)
        failed = [
            f for f in result.mandatory_findings if f.outcome == CriterionOutcome.FAIL
        ]
        self.assertEqual([f.rule for f in failed], [MatchingRule.MOQ])
        self.assertIn("below the supplier MOQ of 500", failed[0].detail)
        self.assertFalse(result.preferences_evaluated)


class AcceptanceCriteriaTests(unittest.TestCase):
    """Baseline v2.2 AC-12 to AC-18."""

    def test_ac12_requirement_not_ready_creates_no_run(self):
        for status in ("draft", "closed", ""):
            with (
                self.subTest(status=status),
                self.assertRaises(RequirementNotReadyError),
            ):
                _run(requirement=requirement_payload(requirement_status=status))

    def test_ac13_confirmed_mandatory_failure_is_not_eligible_and_preferences_cannot_override(
        self,
    ):
        requirement = requirement_payload(
            preference_criteria=[
                {
                    "preference_key": "spec.finish",
                    "value": {"operator": "equals", "value": "polished"},
                },
            ]
        )
        failing = candidate_payload(
            1,
            moq_value="9000",  # MOQ above the requested 8000: confirmed Fail
            declared_attributes={
                "spec.material_grade": "SS316",
                "spec.finish": "polished",
            },
        )
        result = _only(_run([failing], requirement))
        self.assertEqual(result.eligibility_result, EligibilityResult.NOT_ELIGIBLE)
        self.assertFalse(
            result.preferences_evaluated
        )  # a fully met preference changes nothing
        self.assertEqual(result.preference_findings, [])

    def test_ac13_any_fail_wins_over_unknown(self):
        candidate = candidate_payload(
            1, moq_value="9000", capacity_quantity=None
        )  # Fail + Unknown
        self.assertEqual(
            _only(_run([candidate])).eligibility_result, EligibilityResult.NOT_ELIGIBLE
        )

    def test_ac14_unknown_mandatory_value_is_information_required(self):
        result = _only(_run([candidate_payload(1, lead_time_value=None)]))
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )
        self.assertIn(
            CriterionOutcome.UNKNOWN, _by_rule(result)[MatchingRule.LEAD_TIME_DELIVERY]
        )

    def test_ac15_all_mandatory_pass_is_eligible_with_preferences_shown_separately(
        self,
    ):
        requirement = requirement_payload(
            preference_criteria=[
                {
                    "preference_key": "spec.finish",
                    "value": {"operator": "equals", "value": "polished"},
                },
                {"preference_key": "Fast shipping", "value": {"text": "Fast shipping"}},
            ]
        )
        result = _only(_run([candidate_payload(1)], requirement))
        self.assertEqual(result.eligibility_result, EligibilityResult.ELIGIBLE)
        self.assertTrue(
            all(f.outcome == CriterionOutcome.PASS for f in result.mandatory_findings)
        )
        self.assertEqual(
            [p.outcome for p in result.preference_findings],
            [PreferenceOutcome.UNKNOWN, PreferenceOutcome.UNKNOWN],
        )  # not declared; free text
        self.assertEqual((result.preferences_met, result.preferences_total), (0, 2))
        self.assertTrue(
            any(
                line.startswith("Preferences: Met 0 of 2")
                for line in result.explanation
            )
        )

    def test_ac15_preference_outcomes_never_change_the_result(self):
        requirement = requirement_payload(
            preference_criteria=[
                {
                    "preference_key": "spec.finish",
                    "value": {"operator": "equals", "value": "polished"},
                },
            ]
        )
        met = candidate_payload(
            1,
            declared_attributes={
                "spec.material_grade": "SS316",
                "spec.finish": "polished",
            },
        )
        not_met = candidate_payload(
            2,
            declared_attributes={
                "spec.material_grade": "SS316",
                "spec.finish": "matte",
            },
        )
        results = {r.candidate_id: r for r in _run([met, not_met], requirement).results}
        self.assertEqual(
            {r.eligibility_result for r in results.values()},
            {EligibilityResult.ELIGIBLE},
        )
        self.assertEqual(
            results[met["candidate_id"]].preference_findings[0].outcome,
            PreferenceOutcome.MET,
        )
        self.assertEqual(
            results[not_met["candidate_id"]].preference_findings[0].outcome,
            PreferenceOutcome.NOT_MET,
        )

    def test_ac16_incompatible_quantity_units_are_unknown_not_guessed(self):
        candidate = candidate_payload(1, capacity_unit="KG", moq_unit="BOXES")
        result = _only(_run([candidate]))
        rules = _by_rule(result)
        self.assertEqual(
            rules[MatchingRule.QUANTITY_CAPACITY], [CriterionOutcome.UNKNOWN]
        )
        self.assertEqual(rules[MatchingRule.MOQ], [CriterionOutcome.UNKNOWN])
        capacity = next(
            f
            for f in result.mandatory_findings
            if f.rule == MatchingRule.QUANTITY_CAPACITY
        )
        self.assertIn("no conversion is applied", capacity.detail)
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )

    def test_ac17_incompatible_currency_or_basis_is_unknown_and_nothing_is_converted(
        self,
    ):
        requirement = requirement_payload(
            target_price_max="20", currency_code="USD", price_basis="FOB"
        )
        cases = {
            "currency": candidate_payload(1, currency="INR"),
            "basis": candidate_payload(2, price_basis="CIF"),
            "missing basis": candidate_payload(3, price_basis=""),
            "price unit": candidate_payload(4, price_unit="KILOGRAM"),
            "missing price unit": candidate_payload(5, price_unit=""),
        }
        results = {
            r.candidate_id: r for r in _run(list(cases.values()), requirement).results
        }
        for name, payload in cases.items():
            with self.subTest(case=name):
                result = results[payload["candidate_id"]]
                self.assertEqual(
                    _by_rule(result)[MatchingRule.COMMERCIAL_FIT],
                    [CriterionOutcome.UNKNOWN],
                )
                self.assertEqual(
                    result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
                )

    def test_cfg07_price_range_against_buyer_maximum(self):
        """CFG-07: min > max -> Fail; supplier max within -> Pass; overlap -> Unknown; lowest price alone never passes."""
        requirement = requirement_payload(
            target_price_max="11", currency_code="USD", price_basis="FOB"
        )
        cases = {
            "range within": (
                candidate_payload(1, price_min="9", price_max="11"),
                CriterionOutcome.PASS,
            ),
            "minimum above": (
                candidate_payload(2, price_min="12", price_max="13"),
                CriterionOutcome.FAIL,
            ),
            "overlap": (
                candidate_payload(3, price_min="10", price_max="12"),
                CriterionOutcome.UNKNOWN,
            ),
            "only minimum, within": (
                candidate_payload(4, price_min="10", price_max=None),
                CriterionOutcome.UNKNOWN,
            ),
            "only minimum, above": (
                candidate_payload(5, price_min="12", price_max=None),
                CriterionOutcome.FAIL,
            ),
            "only maximum, within": (
                candidate_payload(6, price_min=None, price_max="11"),
                CriterionOutcome.PASS,
            ),
            "only maximum, above": (
                candidate_payload(7, price_min=None, price_max="12"),
                CriterionOutcome.UNKNOWN,
            ),
        }
        results = {
            r.candidate_id: r
            for r in _run([c for c, _ in cases.values()], requirement).results
        }
        for name, (payload, expected) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(
                    _by_rule(results[payload["candidate_id"]])[
                        MatchingRule.COMMERCIAL_FIT
                    ],
                    [expected],
                )

    def test_cfg05_candidate_without_ready_assessment_is_refused_not_evaluated(self):
        """CFG-05: a candidate that is not ready never receives an eligibility result."""
        for overrides in (
            {"readiness_outcome": "information_required"},
            {"readiness_outcome": None},
            {"assessment_id": None},
            {"assessment_version": None},
        ):
            with self.subTest(**{k: str(v) for k, v in overrides.items()}):
                body = match_request_payload(
                    candidates=[candidate_payload(1, **overrides)]
                )
                with self.assertRaises(ValidationError):
                    MatchRequest.model_validate(body)

    def test_ac18_result_retains_exact_input_versions_rules_version_date_and_findings(
        self,
    ):
        response = _run([candidate_payload(1)])
        self.assertEqual(
            (response.rules_version, response.evaluation_date),
            (RULES_VERSION, date(2026, 12, 1)),
        )
        self.assertEqual(
            (response.requirement_id, response.requirement_version),
            ("00000000-0000-4000-8000-000000000004", 1),
        )
        result = response.results[0]
        self.assertEqual(
            (
                result.supplier_version,
                result.product_version,
                result.assessment_version,
            ),
            (3, 2, 1),
        )
        self.assertEqual(result.assessment_id, "33333333-3333-4333-8333-000000000001")
        self.assertGreater(len(result.mandatory_findings), 0)
        inputs = " ".join(result.explanation[1:3])
        for expected in (
            "v3",
            "v2",
            "requirement 00000000-0000-4000-8000-000000000004 v1",
            "assessment 33333333-3333-4333-8333-000000000001 v1",
            RULES_VERSION,
            "2026-12-01",
        ):
            self.assertIn(expected, inputs)


class ResultLogicTests(unittest.TestCase):
    """v2.2 §9.2 sequence, §9.3 result logic and §9.4 explanation."""

    def test_category_is_always_evaluated_even_without_a_category_criterion(self):
        requirement = requirement_payload(mandatory_criteria=[])
        result = _only(
            _run(
                [candidate_payload(1, product_category="Agriculture and Food")],
                requirement,
            )
        )
        self.assertEqual(result.mandatory_findings[0].rule, MatchingRule.CATEGORY_FIT)
        self.assertEqual(result.mandatory_findings[0].outcome, CriterionOutcome.PASS)

    def test_different_code_in_active_categories_is_a_category_fail(self):
        """A structured, comparable contradiction still FAILs (CFG-02) when both categories are active."""
        requirement = requirement_payload(mandatory_criteria=[])
        response = run_pipeline(
            MatchRequest(
                **match_request_payload(
                    [candidate_payload(1, product_category="TEXTILES")], requirement
                )
            ),
            active_categories=frozenset({"AGRICULTURE_FOOD", "TEXTILES"}),
        )
        self.assertEqual(
            _only(response).mandatory_findings[0].outcome, CriterionOutcome.FAIL
        )


class ActiveCategoryTests(unittest.TestCase):
    """Configuration v1.3: AGRICULTURE_FOOD is the only active MVP category; the rest are Phase 2."""

    def test_candidate_in_phase2_category_is_not_included_and_gets_no_category_fail(
        self,
    ):
        response = _run(
            [
                candidate_payload(1),
                candidate_payload(2, product_category="SHELF_STABLE_FOOD"),
                candidate_payload(3, product_category="Marine Products"),
            ]
        )
        self.assertEqual(
            [r.candidate_id for r in response.results],
            [candidate_payload(1)["candidate_id"]],
        )
        self.assertEqual(
            [(n.candidate_id, n.reason_code) for n in response.not_included],
            [
                (candidate_payload(2)["candidate_id"], "category_not_active"),
                (candidate_payload(3)["candidate_id"], "category_not_active"),
            ],
        )
        # APR-16: the approved text, shown on the Matching page from excluded_candidates.
        self.assertEqual(
            {n.detail for n in response.not_included},
            {"Category is not active for the MVP demonstration (Phase 2)."},
        )
        self.assertEqual(
            (response.metrics.candidates_received, response.metrics.not_included),
            (3, 2),
        )
        self.assertFalse(
            any(
                f.outcome == CriterionOutcome.FAIL
                and f.rule == MatchingRule.CATEGORY_FIT
                for r in response.results
                for f in r.mandatory_findings
            )
        )

    def test_every_inactive_d02_category_is_excluded_not_evaluated(self):
        """v1.3-C4: Minerals & Metals, Marine Products, Chemicals and Petroleum Products are Phase 2."""
        for index, category in enumerate(
            ("Minerals & Metals", "Marine Products", "Chemicals", "Petroleum Products"),
            start=2,
        ):
            with self.subTest(category=category):
                response = _run([candidate_payload(index, product_category=category)])
                self.assertEqual(
                    (response.results, [n.reason_code for n in response.not_included]),
                    ([], ["category_not_active"]),
                )

    def test_inactive_category_uses_the_approved_apr16_text(self):
        """APR-16 (BNCS, 23 Dec 2026): the exact approved text, for a candidate left out and for a
        refused requirement; never a category failure."""
        text = "Category is not active for the MVP demonstration (Phase 2)."
        response = _run([candidate_payload(2, product_category="MARINE_PRODUCTS")])
        self.assertEqual([n.detail for n in response.not_included], [text])
        with self.assertRaises(CategoryNotActiveError) as raised:
            _run(
                [candidate_payload(1)],
                requirement_payload(product_category="PETROLEUM_PRODUCTS"),
            )
        self.assertTrue(raised.exception.message.startswith(text))

    def test_requirement_in_phase2_category_is_blocked_before_evaluation(self):
        for category in (
            "ENG_COMPONENT",
            "Marine Products",
            "TEXTILES",
            "Petroleum Products",
        ):
            with (
                self.subTest(category=category),
                self.assertRaises(CategoryNotActiveError),
            ):
                _run(
                    [candidate_payload(1)],
                    requirement_payload(product_category=category),
                )

    def test_unrecognised_candidate_category_is_evaluated_as_unknown_not_excluded(self):
        """An unrecognised value is not a Phase 2 category: CFG-02 keeps it Unknown."""
        response = _run([candidate_payload(1, product_category="Spices of the world")])
        self.assertEqual(response.not_included, [])
        self.assertEqual(
            _by_rule(_only(response))[MatchingRule.CATEGORY_FIT],
            [CriterionOutcome.UNKNOWN],
        )

    def test_display_spellings_of_the_active_category(self):
        for raw in (
            "AGRICULTURE_FOOD",
            "Agriculture & Food",
            "Agriculture and Food",
            "agri-food",
        ):
            with self.subTest(raw=raw):
                response = _run([candidate_payload(1, product_category=raw)])
                self.assertEqual(
                    _by_rule(_only(response))[MatchingRule.CATEGORY_FIT],
                    [CriterionOutcome.PASS],
                )


class EvidenceAssuranceLevelTests(unittest.TestCase):
    """Configuration v1.3: a mandatory evidence criterion without an accepted assurance level is incomplete."""

    def test_undefined_assurance_level_is_unknown_even_with_source_checked_evidence(
        self,
    ):
        requirement = requirement_payload(
            evidence_criteria=[
                {"evidence_type": "TEST_REPORT", "classification": "mandatory"}
            ]
        )
        result = _only(_run([candidate_payload(1)], requirement))
        evidence = next(
            f
            for f in result.mandatory_findings
            if f.rule == MatchingRule.REQUIRED_EVIDENCE
        )
        self.assertEqual(evidence.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("assurance level", evidence.detail)
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )

    def test_declaration_permitted_alone_is_not_an_assurance_level(self):
        """APR-15 (BNCS, 23 Dec 2026; rules v2.2-rules-r5): declaration_permitted never replaces
        verification, so a criterion that only permits a declaration is incomplete."""
        requirement = requirement_payload(
            evidence_criteria=[
                {
                    "evidence_type": "TEST_REPORT",
                    "classification": "mandatory",
                    "declaration_permitted": True,
                }
            ]
        )
        candidate = candidate_payload(
            1, evidence=[{"evidence_type": "TEST_REPORT", "condition": "SELF_DECLARED"}]
        )
        result = _only(_run([candidate], requirement))
        [evidence] = [
            f
            for f in result.mandatory_findings
            if f.rule == MatchingRule.REQUIRED_EVIDENCE
        ]
        self.assertEqual(evidence.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("assurance level", evidence.detail)
        self.assertIn("APR-15", evidence.detail)
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )

    def test_presence_level_with_a_declaration_permitted_accepts_a_self_declaration(
        self,
    ):
        """APR-15: the level and the declaration are two separate inputs; with both, a
        self-declaration satisfies the criterion (CFG-01)."""
        requirement = requirement_payload(
            evidence_criteria=[
                {
                    "evidence_type": "TEST_REPORT",
                    "classification": "mandatory",
                    "verification": "presence",
                    "declaration_permitted": True,
                }
            ]
        )
        candidate = candidate_payload(
            1, evidence=[{"evidence_type": "TEST_REPORT", "condition": "SELF_DECLARED"}]
        )
        result = _only(_run([candidate], requirement))
        self.assertEqual(
            _by_rule(result)[MatchingRule.REQUIRED_EVIDENCE], [CriterionOutcome.PASS]
        )

    def test_findings_follow_the_v22_rule_order(self):
        requirement = requirement_payload(
            target_price_max="20",
            currency_code="USD",
            price_basis="FOB",
            mandatory_criteria=[
                {
                    "criterion_key": "Synthetic free text",
                    "operator": "manual_review",
                    "value": {"text": "x"},
                },
                {
                    "criterion_key": "spec.material_grade",
                    "operator": "equals",
                    "value": {"value": "SS316"},
                },
            ],
        )
        rules = [
            f.rule
            for f in _only(_run([candidate_payload(1)], requirement)).mandatory_findings
        ]
        # Rule 9 (export and language) produces no mandatory finding in the MVP (CFG-10).
        # The BNCS Q5 product type gate follows category fit.
        self.assertEqual(
            rules,
            [
                MatchingRule.CATEGORY_FIT,
                MatchingRule.PRODUCT_TYPE,
                MatchingRule.TECHNICAL_SPECIFICATION,
                MatchingRule.QUANTITY_CAPACITY,
                MatchingRule.MOQ,
                MatchingRule.LEAD_TIME_DELIVERY,
                MatchingRule.REQUIRED_EVIDENCE,
                MatchingRule.COMMERCIAL_FIT,
                MatchingRule.UNSTRUCTURED_CRITERION,
            ],
        )

    def test_optional_rules_not_applied_when_buyer_did_not_set_them(self):
        requirement = requirement_payload(
            required_lead_time_value=None, evidence_criteria=[]
        )
        rules = _by_rule(_only(_run([candidate_payload(1)], requirement)))
        for absent in (
            MatchingRule.LEAD_TIME_DELIVERY,
            MatchingRule.REQUIRED_EVIDENCE,
            MatchingRule.COMMERCIAL_FIT,
            MatchingRule.EXPORT_LANGUAGE,
        ):
            self.assertNotIn(absent, rules)

    def test_free_text_specification_without_attributes_is_unknown(self):
        requirement = requirement_payload(mandatory_criteria=[])
        result = _only(_run([candidate_payload(1)], requirement))
        self.assertEqual(
            _by_rule(result)[MatchingRule.TECHNICAL_SPECIFICATION],
            [CriterionOutcome.UNKNOWN],
        )
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )

    def test_free_text_mandatory_criterion_is_unknown(self):
        requirement = requirement_payload(
            mandatory_criteria=[
                {
                    "criterion_key": "spec.material_grade",
                    "operator": "equals",
                    "value": {"value": "SS316"},
                },
                {
                    "criterion_key": "manual_review_1",
                    "operator": "manual_review",
                    "value": {"text": "Synthetic need"},
                },
            ]
        )
        result = _only(_run([candidate_payload(1)], requirement))
        self.assertEqual(
            _by_rule(result)[MatchingRule.UNSTRUCTURED_CRITERION],
            [CriterionOutcome.UNKNOWN],
        )
        self.assertEqual(
            result.eligibility_result, EligibilityResult.INFORMATION_REQUIRED
        )

    def test_explanation_states_why_and_has_no_score_or_percentage(self):
        response = _run(
            [
                candidate_payload(1),
                candidate_payload(2, moq_value="9000"),
                candidate_payload(3, lead_time_value=None),
            ]
        )
        for result in response.results:
            text = " ".join(result.explanation)
            with self.subTest(result=result.eligibility_result):
                self.assertTrue(
                    result.explanation[0].startswith(
                        f"Result {result.eligibility_result.value}"
                    )
                )
                self.assertIsNone(_PERCENT_OR_SCORE.search(text))
                self.assertIn("Decision support only", result.explanation[-1])
        dumped = response.model_dump_json()
        for forbidden in ("hybrid", "score", "rank", "weight", "embedding"):
            self.assertNotIn(forbidden, dumped.lower())

    def test_results_grouped_then_ordered_by_ids_and_counted(self):
        response = _run(
            [
                candidate_payload(3, moq_value="9000"),
                candidate_payload(2, lead_time_value=None),
                candidate_payload(1),
            ]
        )
        self.assertEqual(
            [r.eligibility_result for r in response.results],
            [
                EligibilityResult.ELIGIBLE,
                EligibilityResult.INFORMATION_REQUIRED,
                EligibilityResult.NOT_ELIGIBLE,
            ],
        )
        self.assertEqual(
            (
                response.metrics.eligible,
                response.metrics.information_required,
                response.metrics.not_eligible,
                response.metrics.candidates_received,
            ),
            (1, 1, 1, 3),
        )
        self.assertEqual(response.run_warnings, [])

    def test_zero_eligible_is_honest(self):
        response = _run([candidate_payload(1, moq_value="9000")])
        self.assertEqual(response.metrics.eligible, 0)
        self.assertTrue(
            any("No ELIGIBLE candidates" in w for w in response.run_warnings)
        )

    def test_empty_candidate_pool_completes(self):
        response = _run([])
        self.assertEqual(
            (response.results, response.metrics.candidates_received), ([], 0)
        )

    def test_deterministic(self):
        candidates = [candidate_payload(1), candidate_payload(2, lead_time_value=None)]
        self.assertEqual(_run(candidates).model_dump(), _run(candidates).model_dump())

    def test_response_identifies_the_engine_and_contract(self):
        response = _run([candidate_payload(1)])
        self.assertEqual(
            (response.contract_version, response.engine.value, response.status.value),
            (CONTRACT_VERSION, "deterministic_rules", "completed"),
        )


class FailureTests(unittest.TestCase):
    """D-26: a run that cannot complete raises; there are never partial results."""

    def test_forced_rule_failure_raises_and_returns_no_results(self):
        with (
            mock.patch.object(
                matching_pipeline,
                "evaluate_candidate",
                side_effect=RuntimeError("synthetic"),
            ),
            self.assertRaises(RuleEvaluationError),
        ):
            _run([candidate_payload(1), candidate_payload(2)])

    def test_failure_on_a_later_candidate_still_returns_nothing(self):
        real = matching_pipeline.evaluate_candidate
        calls = {"n": 0}

        def fail_second(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 2:
                raise ValueError("synthetic")
            return real(*args, **kwargs)

        with (
            mock.patch.object(
                matching_pipeline, "evaluate_candidate", side_effect=fail_second
            ),
            self.assertRaises(RuleEvaluationError),
        ):
            _run([candidate_payload(1), candidate_payload(2)])

    def test_incomplete_requirement_fails_the_run(self):
        cases = {
            "requirement.product_category": requirement_payload(product_category=""),
            "requirement.quantity_value": requirement_payload(quantity_value=None),
            "requirement.specification_text": requirement_payload(
                specification_text="", mandatory_criteria=[]
            ),
        }
        for field, requirement in cases.items():
            with (
                self.subTest(field=field),
                self.assertRaises(RequirementIncompleteError) as ctx,
            ):
                _run([candidate_payload(1)], requirement)
            self.assertIn(field, ctx.exception.field_errors)

    def test_unrecognised_requirement_category_fails_the_run(self):
        with self.assertRaises(RequirementIncompleteError):
            _run(
                [candidate_payload(1)],
                requirement_payload(product_category="Spaceships"),
            )

    def test_invalid_configured_criterion_fails_the_run(self):
        requirement = requirement_payload(
            mandatory_criteria=[
                {
                    "criterion_key": "colour",
                    "operator": "equals",
                    "value": {"value": "x"},
                },
            ]
        )
        with self.assertRaises(InvalidRequestError):
            _run([candidate_payload(1)], requirement)

    def test_invalid_structured_preference_fails_the_run(self):
        requirement = requirement_payload(
            preference_criteria=[
                {
                    "preference_key": "spec.finish",
                    "value": {"operator": "approximately", "value": "x"},
                },
            ]
        )
        with self.assertRaises(InvalidRequestError):
            _run([candidate_payload(1)], requirement)


class ResultSchemaIntegrityTests(unittest.TestCase):
    """The response schema itself refuses results that contradict v2.2 §9.3 or rule 10."""

    def _result(self, **overrides) -> dict:
        body = _only(_run([candidate_payload(1)])).model_dump()
        body.update(overrides)
        return body

    def test_result_must_follow_the_findings(self):
        findings = [
            MandatoryFinding(
                rule=MatchingRule.MOQ,
                criterion_key="moq",
                outcome=CriterionOutcome.FAIL,
            )
        ]
        with self.assertRaises(ValidationError):
            CandidateResult(
                **self._result(mandatory_findings=[f.model_dump() for f in findings])
            )

    def test_preferences_only_for_eligible(self):
        findings = [
            {"rule": "MOQ", "criterion_key": "moq", "outcome": "FAIL", "detail": ""}
        ]
        with self.assertRaises(ValidationError):
            CandidateResult(
                **self._result(
                    eligibility_result="NOT_ELIGIBLE",
                    mandatory_findings=findings,
                    preferences_evaluated=True,
                )
            )


class MatchRequestContractTests(unittest.TestCase):
    def test_wrong_contract_version_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(**match_request_payload(contract_version="0.2.0-proposed"))

    def test_wrong_rules_version_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(**match_request_payload(rules_version="v0-UNAPPROVED"))

    def test_evaluation_date_required(self):
        payload = match_request_payload()
        del payload["evaluation_date"]
        with self.assertRaises(ValidationError):
            MatchRequest(**payload)

    def test_unknown_field_rejected(self):
        payload = match_request_payload()
        payload["requirement"]["weight_key"] = "x"
        with self.assertRaises(ValidationError):
            MatchRequest(**payload)

    def test_duplicate_candidate_ids_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(
                **match_request_payload(
                    candidates=[candidate_payload(1), candidate_payload(1)]
                )
            )

    def test_non_positive_quantity_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(
                **match_request_payload(
                    candidates=[candidate_payload(1, moq_value="0")]
                )
            )

    def test_oversized_text_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(
                **match_request_payload(
                    candidates=[candidate_payload(1, description="x" * 5001)]
                )
            )

    def test_candidate_pool_is_bounded(self):
        too_many = [candidate_payload(i) for i in range(MAX_CANDIDATES_PER_REQUEST + 1)]
        with self.assertRaises(ValidationError):
            MatchRequest(**match_request_payload(candidates=too_many))

    def _with_criterion_value(self, value):
        return match_request_payload(
            requirement=requirement_payload(
                mandatory_criteria=[
                    {
                        "criterion_key": "origin_country",
                        "operator": "equals",
                        "value": value,
                    }
                ]
            )
        )

    def test_oversized_criterion_value_rejected(self):
        """ISSUE-034: criterion values are bounded by serialised size."""
        with self.assertRaises(ValidationError):
            MatchRequest(
                **self._with_criterion_value({"value": "IN", "padding": "x" * 5000})
            )

    def test_deeply_nested_criterion_value_rejected(self):
        """ISSUE-034: criterion values are bounded by nesting depth."""
        with self.assertRaises(ValidationError):
            MatchRequest(
                **self._with_criterion_value({"a": {"b": {"c": {"d": {"e": "IN"}}}}})
            )

    def test_oversized_declared_attributes_rejected(self):
        with self.assertRaises(ValidationError):
            MatchRequest(
                **match_request_payload(
                    candidates=[
                        candidate_payload(
                            1, declared_attributes={"spec.note": "x" * 5000}
                        )
                    ]
                )
            )

    def test_normal_criterion_values_still_accepted(self):
        request = MatchRequest(**self._with_criterion_value({"value": ["IN", "AE"]}))
        self.assertEqual(
            request.requirement.mandatory_criteria[0].value, {"value": ["IN", "AE"]}
        )


class ConfigurationTests(unittest.TestCase):
    def test_defaults_bind_to_loopback(self):
        s = load_settings({})
        self.assertEqual((s.host, s.port), ("127.0.0.1", 8001))

    def test_settings_have_no_embedding_configuration(self):
        """NEW-29 (D-28): EMBEDDING_* variables are not read, whatever they say."""
        s = load_settings(
            {
                "EMBEDDING_PROVIDER": "sentence_transformers",
                "EMBEDDING_MODEL_NAME": "any-model",
            }
        )
        self.assertEqual(set(vars(s)), {"host", "port"})

    def test_matching_needs_no_settings_or_provider(self):
        """D-21: run_pipeline takes only the request; no model or provider exists."""
        self.assertEqual(
            _only(_run([candidate_payload(1)])).eligibility_result,
            EligibilityResult.ELIGIBLE,
        )

    def test_invalid_port_rejected(self):
        with self.assertRaises(ConfigurationError):
            load_settings({"MATCHING_ENGINE_PORT": "not-a-port"})


if __name__ == "__main__":
    unittest.main()
