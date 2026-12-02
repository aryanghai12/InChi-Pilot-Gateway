"""
Unit Tests: v2.2 mandatory rules (services/eligibility.py) and preferences (services/preferences.py).

Rule-by-rule checks of category fit, attribute comparison, quantity/capacity,
MOQ, lead time, required evidence (conditions and expiry), commercial fit and
configured-criterion validation. Unknown is never a pass; nothing is converted.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import unittest
from datetime import date

from ai_matching.core.constants import CriterionOutcome, MatchingRule, PreferenceOutcome
from ai_matching.core.exceptions import InvalidRequestError
from ai_matching.schemas.buyer import BuyerRequirementInput, PreferenceCriteriaInput
from ai_matching.schemas.supplier import SupplierCandidateInput
from ai_matching.services.eligibility import (
    assess_evidence,
    build_rule_plan,
    evaluate_candidate,
    evaluate_criterion,
    parse_criterion,
)
from ai_matching.services.preferences import evaluate_preferences, parse_preferences
from ai_matching.services.preprocessing import prepare_candidate, prepare_requirement
from ai_matching.tests.factories import candidate_payload, requirement_payload

TODAY = date(2026, 12, 1)


def _values(**overrides) -> dict:
    return prepare_candidate(SupplierCandidateInput(**candidate_payload(**overrides))).values


def _findings(requirement: dict | None = None, **candidate_overrides):
    req = BuyerRequirementInput(**(requirement or requirement_payload()))
    plan = build_rule_plan(prepare_requirement(req), req.mandatory_criteria)
    return evaluate_candidate(plan, _values(**candidate_overrides), TODAY)


def _outcome(rule: MatchingRule, requirement: dict | None = None, **candidate_overrides) -> CriterionOutcome:
    found = [f.outcome for f in _findings(requirement, **candidate_overrides).findings if f.rule == rule]
    assert len(found) == 1, found
    return found[0]


class CategoryFitTests(unittest.TestCase):
    def test_same_code_passes(self):
        self.assertEqual(_outcome(MatchingRule.CATEGORY_FIT, product_category="ENG_COMPONENT"), CriterionOutcome.PASS)

    def test_display_name_alias_passes(self):
        self.assertEqual(_outcome(MatchingRule.CATEGORY_FIT, product_category="engineering components"),
                         CriterionOutcome.PASS)

    def test_different_code_in_same_list_fails(self):
        self.assertEqual(_outcome(MatchingRule.CATEGORY_FIT, product_category="INDUSTRIAL_INPUT"), CriterionOutcome.FAIL)

    def test_code_from_another_reference_list_is_unknown_not_mapped(self):
        """D-23: v1.4 'Engineering Goods' is never mapped onto v2.2 ENG_COMPONENT."""
        self.assertEqual(_outcome(MatchingRule.CATEGORY_FIT, product_category="Engineering Goods"),
                         CriterionOutcome.UNKNOWN)

    def test_missing_or_unrecognised_category_is_unknown(self):
        for raw in ("", "Spaceships"):
            with self.subTest(raw=raw):
                self.assertEqual(_outcome(MatchingRule.CATEGORY_FIT, product_category=raw), CriterionOutcome.UNKNOWN)


class QuantityAndMoqTests(unittest.TestCase):
    def test_capacity_meeting_quantity_passes_and_below_fails(self):
        self.assertEqual(_outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity="8000"), CriterionOutcome.PASS)
        self.assertEqual(_outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity="7999"), CriterionOutcome.FAIL)

    def test_missing_capacity_or_unit_is_unknown(self):
        self.assertEqual(_outcome(MatchingRule.QUANTITY_CAPACITY, capacity_quantity=None), CriterionOutcome.UNKNOWN)
        self.assertEqual(_outcome(MatchingRule.QUANTITY_CAPACITY, capacity_unit=""), CriterionOutcome.UNKNOWN)

    def test_v22_unit_spelling_matches_registry_code(self):
        """PIECE (v2.2) and PIECES (registry) are the same unit, not a conversion."""
        self.assertEqual(_outcome(MatchingRule.MOQ, moq_unit="PIECE"), CriterionOutcome.PASS)

    def test_box_is_not_assumed_to_be_carton(self):
        requirement = requirement_payload(quantity_unit="CARTON")
        self.assertEqual(_outcome(MatchingRule.MOQ, requirement, moq_unit="BOXES"), CriterionOutcome.UNKNOWN)

    def test_moq_equal_to_quantity_passes(self):
        self.assertEqual(_outcome(MatchingRule.MOQ, moq_value="8000"), CriterionOutcome.PASS)
        self.assertEqual(_outcome(MatchingRule.MOQ, moq_value="8001"), CriterionOutcome.FAIL)
        self.assertEqual(_outcome(MatchingRule.MOQ, moq_value=None), CriterionOutcome.UNKNOWN)


class LeadTimeTests(unittest.TestCase):
    def test_within_and_beyond_maximum(self):
        self.assertEqual(_outcome(MatchingRule.LEAD_TIME_DELIVERY, lead_time_value=45), CriterionOutcome.PASS)
        self.assertEqual(_outcome(MatchingRule.LEAD_TIME_DELIVERY, lead_time_value=46), CriterionOutcome.FAIL)

    def test_different_unit_is_unknown_not_converted(self):
        self.assertEqual(_outcome(MatchingRule.LEAD_TIME_DELIVERY, lead_time_value=4, lead_time_unit="WEEKS"),
                         CriterionOutcome.UNKNOWN)


class RequiredEvidenceTests(unittest.TestCase):
    def _evidence(self, *items):
        return list(items)

    def test_usable_conditions_pass_with_condition_shown(self):
        for condition in ("SELF_DECLARED", "DOCUMENT_RECEIVED_UNVERIFIED", "OFFICIAL_SOURCE_CHECKED",
                          "third_party_report_received_unverified", "THIRD_PARTY_REPORT_SOURCE_CHECKED"):
            with self.subTest(condition=condition):
                result = _findings(evidence=[{"evidence_type": "TEST_REPORT", "condition": condition}])
                finding = next(f for f in result.findings if f.rule == MatchingRule.REQUIRED_EVIDENCE)
                self.assertEqual(finding.outcome, CriterionOutcome.PASS)
                self.assertIn(condition.upper(), finding.detail)

    def test_unusable_conditions_are_unknown_never_pass(self):
        for condition in ("NOT_PROVIDED", "EXPIRED", "DISCREPANCY", "NOT_APPLICABLE", "unreviewed", ""):
            with self.subTest(condition=condition):
                self.assertEqual(
                    _outcome(MatchingRule.REQUIRED_EVIDENCE,
                             evidence=[{"evidence_type": "TEST_REPORT", "condition": condition}]),
                    CriterionOutcome.UNKNOWN,
                )

    def test_document_past_its_expiry_date_is_expired_whatever_its_condition(self):
        """v2.2 §7 EXPIRED, §9.2 rule 7: an expired document cannot satisfy a current requirement."""
        expired = {"evidence_type": "TEST_REPORT", "condition": "OFFICIAL_SOURCE_CHECKED", "expiry_date": "2026-11-30"}
        result = _findings(evidence=[expired])
        finding = next(f for f in result.findings if f.rule == MatchingRule.REQUIRED_EVIDENCE)
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("expired", finding.detail)
        self.assertEqual([n.condition for n in result.evidence_notes], ["EXPIRED"])

    def test_document_valid_on_the_evaluation_date_passes(self):
        current = {"evidence_type": "TEST_REPORT", "condition": "OFFICIAL_SOURCE_CHECKED", "expiry_date": "2026-12-01"}
        self.assertEqual(_outcome(MatchingRule.REQUIRED_EVIDENCE, evidence=[current]), CriterionOutcome.PASS)

    def test_one_usable_item_among_unusable_ones_passes(self):
        items = [{"evidence_type": "TEST_REPORT", "condition": "EXPIRED"},
                 {"evidence_type": "TEST_REPORT", "condition": "DOCUMENT_RECEIVED_UNVERIFIED"}]
        self.assertEqual(_outcome(MatchingRule.REQUIRED_EVIDENCE, evidence=items), CriterionOutcome.PASS)

    def test_missing_evidence_is_unknown_not_proof_of_absence(self):
        finding = next(f for f in _findings(evidence=[]).findings if f.rule == MatchingRule.REQUIRED_EVIDENCE)
        self.assertEqual(finding.outcome, CriterionOutcome.UNKNOWN)
        self.assertIn("not proof of absence", finding.detail)

    def test_evidence_never_produces_a_confirmed_failure(self):
        assessment = assess_evidence("TEST_REPORT", (), TODAY)
        self.assertFalse(assessment.usable)


class AttributeCriterionTests(unittest.TestCase):
    def _eval(self, key, operator, value, declared):
        criterion = parse_criterion(key, operator, value, "p")
        return evaluate_criterion(criterion, _values(declared_attributes=declared)).outcome

    def test_text_equality_is_case_and_separator_insensitive(self):
        self.assertEqual(self._eval("spec.grade", "equals", {"value": "ss-316"}, {"spec.grade": "SS 316"}),
                         CriterionOutcome.PASS)

    def test_numeric_comparisons(self):
        declared = {"spec.brix": 15}
        self.assertEqual(self._eval("spec.brix", "between", {"value": [14, 16]}, declared), CriterionOutcome.PASS)
        self.assertEqual(self._eval("spec.brix", "gte", {"value": 16}, declared), CriterionOutcome.FAIL)
        self.assertEqual(self._eval("spec.brix", "lte", {"value": 15}, declared), CriterionOutcome.PASS)

    def test_undeclared_attribute_is_unknown(self):
        self.assertEqual(self._eval("spec.brix", "gte", {"value": 14}, {}), CriterionOutcome.UNKNOWN)

    def test_unit_mismatch_is_unknown(self):
        declared = {"spec.bore": {"value": 4, "unit": "CM"}}
        self.assertEqual(self._eval("spec.bore", "equals", {"value": 40, "unit": "MM"}, declared),
                         CriterionOutcome.UNKNOWN)

    def test_non_numeric_declared_value_is_unknown(self):
        self.assertEqual(self._eval("spec.brix", "gte", {"value": 14}, {"spec.brix": "high"}), CriterionOutcome.UNKNOWN)

    def test_export_and_language_attributes_are_rule_9(self):
        criterion = parse_criterion("language.mandarin_label", "equals", {"value": True}, "p")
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

    def test_duplicate_keys_rejected(self):
        requirement = BuyerRequirementInput(**requirement_payload(mandatory_criteria=[
            {"criterion_key": "spec.grade", "operator": "equals", "value": {"value": "a"}},
            {"criterion_key": "spec.grade", "operator": "equals", "value": {"value": "b"}},
        ]))
        with self.assertRaises(InvalidRequestError):
            build_rule_plan(prepare_requirement(requirement), requirement.mandatory_criteria)

    def test_legacy_field_criteria_still_supported_in_their_rule(self):
        criterion = parse_criterion("origin_country", "equals", {"value": "India"}, "p")
        finding = evaluate_criterion(criterion, _values())
        self.assertEqual((finding.rule, finding.outcome), (MatchingRule.EXPORT_LANGUAGE, CriterionOutcome.PASS))

    def test_legacy_price_criterion_respects_basis(self):
        criterion = parse_criterion("price_min", "lte", {"value": 20, "currency": "USD", "basis": "CIF"}, "p")
        self.assertEqual(evaluate_criterion(criterion, _values()).outcome, CriterionOutcome.UNKNOWN)


class PreferenceTests(unittest.TestCase):
    def _prefs(self, preferences, preferred_evidence=()):
        parsed = parse_preferences([PreferenceCriteriaInput(**p) for p in preferences], preferred_evidence)
        return evaluate_preferences(parsed, _values(declared_attributes={"spec.finish": "polished"},
                                                    evidence=[{"evidence_type": "ISO", "condition": "EXPIRED"}]),
                                    TODAY)

    def test_structured_preference_met_and_not_met(self):
        results = self._prefs([
            {"preference_key": "spec.finish", "value": {"operator": "equals", "value": "polished"}},
            {"preference_key": "lead_time", "value": {"operator": "lte", "value": 20, "unit": "DAYS"}},
        ])
        self.assertEqual([r.outcome for r in results], [PreferenceOutcome.MET, PreferenceOutcome.NOT_MET])

    def test_free_text_and_unusable_evidence_are_unknown(self):
        results = self._prefs([{"preference_key": "free_text_1", "value": {"text": "Fast"}}], ("ISO",))
        self.assertEqual([r.outcome for r in results], [PreferenceOutcome.UNKNOWN, PreferenceOutcome.UNKNOWN])

    def test_duplicate_preference_keys_rejected(self):
        with self.assertRaises(InvalidRequestError):
            parse_preferences([PreferenceCriteriaInput(preference_key="evidence.ISO", value={})], ("ISO",))


if __name__ == "__main__":
    unittest.main()
