"""
Unit Tests: Text Preprocessing and Sanitization (Pipeline Stage 1).

Tests text normalisation, code/alias normalisation, unknown-stays-unknown
handling and quality flags. No text is prepared for embedding (NEW-29).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
"""

import unittest
from decimal import Decimal

from pydantic import ValidationError

from ai_matching.core.constants import EvidenceVerification, QualityFlag
from ai_matching.schemas.buyer import BuyerRequirementInput
from ai_matching.schemas.supplier import SupplierCandidateInput
from ai_matching.services import preprocessing as pp
from ai_matching.tests.factories import candidate_payload, requirement_payload


def _flags(prepared) -> set[tuple[QualityFlag, str]]:
    return {(issue.flag, issue.field) for issue in prepared.quality_issues}


class NormaliseTextTests(unittest.TestCase):
    def test_collapses_whitespace_and_strips(self):
        self.assertEqual(
            pp.normalise_text("  Synthetic \t\n  board  "), "Synthetic board"
        )

    def test_removes_control_characters(self):
        self.assertEqual(pp.normalise_text("Board\x00\x07name"), "Board name")

    def test_applies_nfkc(self):
        # Full-width letters fold to ASCII under NFKC.
        self.assertEqual(pp.normalise_text("ＡＢＣ"), "ABC")

    def test_none_and_empty_return_empty_string(self):
        self.assertEqual(pp.normalise_text(None), "")
        self.assertEqual(pp.normalise_text(""), "")


class CodeNormalisationTests(unittest.TestCase):
    def test_quantity_unit_aliases(self):
        """CFG-03: spelling aliases, including the registry codes, map onto the canonical codes."""
        for raw, expected in [
            ("kg", "KILOGRAM"),
            ("Kilograms", "KILOGRAM"),
            ("metric tonnes", "METRIC_TONNE"),
            ("MT", "METRIC_TONNE"),
            ("pcs", "PIECE"),
            ("PIECES", "PIECE"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(pp.normalise_quantity_unit(raw).code, expected)

    def test_only_cfg03_canonical_units_exist(self):
        """CFG-03: PIECE, KILOGRAM, METRIC_TONNE, LITRE, CARTON; BOXES and CONTAINERS stay unrecognised."""
        from ai_matching.core.constants import CANONICAL_QUANTITY_UNITS

        self.assertEqual(
            set(pp.QUANTITY_UNIT_ALIASES.values()), set(CANONICAL_QUANTITY_UNITS)
        )
        for raw in ("BOXES", "box", "CONTAINERS", "L"):
            with self.subTest(raw=raw):
                self.assertIsNone(pp.normalise_quantity_unit(raw).code)

    def test_ambiguous_ton_is_not_guessed(self):
        result = pp.normalise_quantity_unit("ton")
        self.assertIsNone(result.code)
        self.assertEqual(result.raw, "ton")

    def test_lead_time_unit_matches_demand_seed_lowercase(self):
        self.assertEqual(pp.normalise_lead_time_unit("days").code, "DAYS")

    def test_country_codes_are_iso_alpha2_and_names_are_never_mapped(self):
        """CFG-12: IN and CN are accepted in any case; names and alpha-3 codes are not mapped."""
        self.assertEqual(pp.normalise_country("in").code, "IN")
        self.assertEqual(pp.normalise_country("CN").code, "CN")
        for raw in ("India", "CHN", "China", "Atlantis"):
            with self.subTest(raw=raw):
                self.assertIsNone(pp.normalise_country(raw).code)

    def test_category_display_name_maps_to_reference_code(self):
        self.assertEqual(pp.normalise_category("Electronic Goods").code, "ELECTRONICS")
        self.assertEqual(
            pp.normalise_category("Minerals & Metals").code, "MINERALS_METALS"
        )
        self.assertIsNone(pp.normalise_category("Spaceships").code)

    def test_d02_category_codes_are_the_registry_codes(self):
        """NEW-04: the canonical codes equal the registry's; the shorter names stay accepted."""
        for raw, code in (
            ("MINERALS_METALS", "MINERALS_METALS"),
            ("MINERALS", "MINERALS_METALS"),
            ("Minerals and Metals", "MINERALS_METALS"),
            ("MARINE_PRODUCTS", "MARINE_PRODUCTS"),
            ("MARINE", "MARINE_PRODUCTS"),
            ("Marine Products", "MARINE_PRODUCTS"),
            ("CHEMICALS", "CHEMICALS"),
            ("PETROLEUM_PRODUCTS", "PETROLEUM_PRODUCTS"),
            ("AGRICULTURE_FOOD", "AGRICULTURE_FOOD"),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(pp.normalise_category(raw).code, code)

    def test_active_mvp_category_code_and_spellings(self):
        """Configuration v1.3: Agriculture & Food is AGRICULTURE_FOOD, in the v1.4 list."""
        for raw in (
            "AGRICULTURE_FOOD",
            "Agriculture & Food",
            "Agriculture and Food",
            "AGRI_FOOD",
        ):
            with self.subTest(raw=raw):
                self.assertEqual(pp.normalise_category(raw).code, "AGRICULTURE_FOOD")
        self.assertEqual(pp.category_list("AGRICULTURE_FOOD"), "v1.4")

    def test_v22_category_codes_and_their_reference_list(self):
        self.assertEqual(
            pp.normalise_category("Shelf-stable food").code, "SHELF_STABLE_FOOD"
        )
        self.assertEqual(pp.category_list("ENG_COMPONENT"), "v2.2")
        self.assertEqual(pp.category_list("ENGINEERING"), "v1.4")
        self.assertIsNone(pp.category_list(None))

    def test_v22_units(self):
        for raw, expected in [
            ("PIECE", "PIECE"),
            ("KILOGRAM", "KILOGRAM"),
            ("METRIC_TONNE", "METRIC_TONNE"),
            ("litres", "LITRE"),
            ("Cartons", "CARTON"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(pp.normalise_quantity_unit(raw).code, expected)

    def test_evidence_condition_accepts_readiness_lowercase_codes(self):
        self.assertEqual(
            pp.normalise_evidence_condition("document_received_unverified").value,
            "DOCUMENT_RECEIVED_UNVERIFIED",
        )
        self.assertIsNone(pp.normalise_evidence_condition("verified"))

    def test_price_basis_token(self):
        self.assertEqual(pp.normalise_price_basis(" fob "), "FOB")
        self.assertIsNone(pp.normalise_price_basis(""))

    def test_currency_shape_only_no_conversion(self):
        self.assertEqual(pp.normalise_currency(" usd ").code, "USD")
        self.assertIsNone(pp.normalise_currency("US$").code)

    def test_empty_value_is_unknown_not_default(self):
        result = pp.normalise_quantity_unit("")
        self.assertIsNone(result.code)
        self.assertEqual(result.raw, "")


class PrepareCandidateTests(unittest.TestCase):
    def test_complete_candidate_is_normalised_without_issues(self):
        prepared = pp.prepare_candidate(SupplierCandidateInput(**candidate_payload()))
        self.assertEqual(prepared.quality_issues, ())
        self.assertEqual(prepared.values["product_category"], "AGRICULTURE_FOOD")
        self.assertEqual(prepared.values["origin_country"], "IN")
        self.assertEqual(prepared.values["moq_unit"], "PIECE")
        self.assertEqual(prepared.values["price_unit"], "PIECE")
        self.assertEqual(prepared.values["moq_value"], Decimal(1000))
        self.assertEqual(prepared.values["capacity_period"], "MONTH")
        self.assertEqual(prepared.values["lead_time_unit"], "DAYS")
        self.assertEqual(prepared.values["currency"], "USD")
        self.assertEqual(prepared.values["price_basis"], "FOB")
        evidence = prepared.values["evidence"]
        self.assertEqual(
            [(e.evidence_type, e.condition.value) for e in evidence],
            [("TEST_REPORT", "THIRD_PARTY_REPORT_SOURCE_CHECKED")],
        )

    def test_unrecognised_evidence_condition_is_flagged(self):
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(
                **candidate_payload(
                    evidence=[
                        {"evidence_type": "TEST_REPORT", "condition": "unreviewed"}
                    ]
                )
            )
        )
        self.assertIsNone(prepared.values["evidence"][0].condition)
        self.assertIn(
            (QualityFlag.UNRECOGNISED_EVIDENCE_CONDITION, "evidence[0].condition"),
            _flags(prepared),
        )

    def test_missing_numeric_value_stays_none_and_is_flagged(self):
        """M3-AC2: unknown values are never zero or a default."""
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(**candidate_payload(moq_value=None))
        )
        self.assertIsNone(prepared.values["moq_value"])
        self.assertIn((QualityFlag.MISSING_VALUE, "moq_value"), _flags(prepared))

    def test_value_without_unit_is_flagged(self):
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(**candidate_payload(moq_unit=""))
        )
        self.assertIn((QualityFlag.MISSING_UNIT, "moq_unit"), _flags(prepared))

    def test_unrecognised_codes_are_flagged_not_guessed(self):
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(
                **candidate_payload(origin="Atlantis", product_category="Spaceships")
            )
        )
        self.assertIsNone(prepared.values["origin_country"])
        self.assertIsNone(prepared.values["product_category"])
        self.assertIn((QualityFlag.LEGACY_FREE_TEXT_VALUE, "origin"), _flags(prepared))
        self.assertIn(
            (QualityFlag.UNRECOGNISED_CATEGORY, "product_category"), _flags(prepared)
        )

    def test_legacy_country_name_is_flagged_for_correction_not_mapped(self):
        """CFG-12: 'India' is not silently turned into IN."""
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(**candidate_payload(origin="India"))
        )
        self.assertIsNone(prepared.values["origin_country"])
        issue = next(i for i in prepared.quality_issues if i.field == "origin")
        self.assertEqual(issue.flag, QualityFlag.LEGACY_FREE_TEXT_VALUE)
        self.assertIn("ISO 3166-1 alpha-2", issue.message)

    def test_reviewer_confirmed_failure_is_carried_with_reason_and_audit_event(self):
        item = {
            "evidence_type": "TEST_REPORT",
            "condition": "DISCREPANCY",
            "reviewer_confirmed_failure": {
                "reason": "Batch number does not match",
                "audit_event_id": "evt-1",
            },
        }
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(**candidate_payload(evidence=[item]))
        )
        self.assertEqual(
            prepared.values["evidence"][0].confirmed_failure,
            ("Batch number does not match", "evt-1"),
        )

    def test_single_price_bound_is_incomplete_range(self):
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(**candidate_payload(price_max=None))
        )
        self.assertIn((QualityFlag.INCOMPLETE_RANGE, "price_range"), _flags(prepared))

    def test_no_descriptive_text_is_flagged(self):
        prepared = pp.prepare_candidate(
            SupplierCandidateInput(
                **candidate_payload(description="", specifications="")
            )
        )
        self.assertIn(
            (QualityFlag.NO_DESCRIPTIVE_TEXT, "description"), _flags(prepared)
        )
        issue = next(
            i
            for i in prepared.quality_issues
            if i.flag == QualityFlag.NO_DESCRIPTIVE_TEXT
        )
        self.assertNotIn(
            "semantic", issue.message.lower()
        )  # NEW-29: no semantic wording reaches the warnings

    def test_prepared_records_carry_no_embedding_text(self):
        """NEW-29: Stage 1 prepares no embedding-ready text."""
        candidate = pp.prepare_candidate(SupplierCandidateInput(**candidate_payload()))
        requirement = pp.prepare_requirement(
            BuyerRequirementInput(**requirement_payload())
        )
        self.assertFalse(
            hasattr(candidate, "embedding") or hasattr(requirement, "embedding")
        )
        self.assertFalse(hasattr(pp, "build_candidate_embedding_record"))


class PrepareRequirementTests(unittest.TestCase):
    def test_requirement_normalisation_and_evidence_split(self):
        prepared = pp.prepare_requirement(
            BuyerRequirementInput(**requirement_payload())
        )
        self.assertEqual(prepared.values["requirement_status"], "READY_FOR_MATCHING")
        self.assertEqual(prepared.values["product_category"], "AGRICULTURE_FOOD")
        self.assertEqual(prepared.values["quantity_unit"], "PIECE")
        self.assertEqual(prepared.values["required_lead_time_unit"], "DAYS")
        self.assertEqual(
            prepared.values["mandatory_evidence"],
            (pp.EvidenceRequirement("TEST_REPORT", EvidenceVerification.PRESENCE),),
        )
        self.assertEqual(prepared.values["preferred_evidence"], ())
        self.assertEqual(prepared.quality_issues, ())

    def test_evidence_listed_twice_is_mandatory_only(self):
        prepared = pp.prepare_requirement(
            BuyerRequirementInput(
                **requirement_payload(
                    evidence_criteria=[
                        {"evidence_type": "ISO", "classification": "mandatory"},
                        {"evidence_type": "ISO", "classification": "preferred"},
                    ]
                )
            )
        )
        self.assertEqual(
            (
                prepared.values["mandatory_evidence"],
                prepared.values["preferred_evidence"],
            ),
            ((pp.EvidenceRequirement("ISO"),), ()),
        )

    def test_evidence_listed_twice_takes_the_stricter_reading(self):
        """CFG-01: a source check if either entry asks for one; a declaration only if every entry permits it."""
        prepared = pp.prepare_requirement(
            BuyerRequirementInput(
                **requirement_payload(
                    evidence_criteria=[
                        {
                            "evidence_type": "ISO",
                            "classification": "mandatory",
                            "declaration_permitted": True,
                        },
                        {
                            "evidence_type": "ISO",
                            "classification": "mandatory",
                            "verification": "source_check",
                        },
                    ]
                )
            )
        )
        self.assertEqual(
            prepared.values["mandatory_evidence"],
            (pp.EvidenceRequirement("ISO", EvidenceVerification.SOURCE_CHECK, False),),
        )

    def test_source_check_criterion_cannot_permit_a_declaration(self):
        with self.assertRaises(ValidationError):
            BuyerRequirementInput(
                **requirement_payload(
                    evidence_criteria=[
                        {
                            "evidence_type": "ISO",
                            "classification": "mandatory",
                            "verification": "source_check",
                            "declaration_permitted": True,
                        },
                    ]
                )
            )

    def test_delivery_window_must_be_ordered(self):
        with self.assertRaises(ValidationError):
            BuyerRequirementInput(
                **requirement_payload(
                    delivery_window_start="2026-12-10", delivery_window_end="2026-12-01"
                )
            )

    def test_missing_quantity_is_flagged(self):
        prepared = pp.prepare_requirement(
            BuyerRequirementInput(**requirement_payload(quantity_value=None))
        )
        self.assertIsNone(prepared.values["quantity_value"])
        self.assertIn((QualityFlag.MISSING_VALUE, "quantity_value"), _flags(prepared))


if __name__ == "__main__":
    unittest.main()
