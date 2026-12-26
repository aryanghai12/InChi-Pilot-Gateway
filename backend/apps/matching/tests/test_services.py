"""
Integration Tests: Candidate payload mapping from registry records (Component A).

Uses real registry models (synthetic records) to prove the Product -> candidate
payload mapping is field-for-field, keeps unknown values unknown (M3-AC2),
carries input versions (v2.2 AC-18), maps registry evidence to v2.2 §7
conditions with no default (APR-19), carries the product type (BNCS Q5) and does
not filter candidates (the rules engine does).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
"""

from datetime import date
from decimal import Decimal

from django.test import TestCase

from apps.matching.services.supplier_selector import (
    CandidateAssessment,
    build_candidate_payloads,
    candidate_from_product,
    prefilter_candidates,
)
from apps.registry.models import (
    EvidenceItem,
    Product,
    ProductStatus,
    Supplier,
    SupplierStatus,
)


class SupplierSelectorTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Supplier Pvt Ltd",
            country_of_registration="IN",
            supplier_type="manufacturer",
            industry_description="Synthetic electronics assembly.",
            record_status=SupplierStatus.COMPLETE,
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic Circuit Board",
            product_category="Electronic Goods",
            description="Synthetic board.",
            origin="India",
            moq_value=Decimal("100.00"),
            moq_unit="PIECES",
            lead_time_value=30,
            lead_time_unit="DAYS",
        )
        self.product_evidence = EvidenceItem.objects.create(
            product=self.product,
            document_type="QUALITY_CERTIFICATE",
            evidence_reference="SYN-001",
            expiry_date=date(2027, 1, 31),
        )
        EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="ORIGIN_CERTIFICATE",
            evidence_reference="SYN-002",
        )

    def _conditions(self):
        return {
            e.evidence_type: e.condition
            for e in candidate_from_product(self.product).evidence
        }

    def test_maps_product_and_supplier_fields(self):
        payload = candidate_from_product(self.product)
        self.assertEqual(payload.candidate_id, str(self.product.id))
        self.assertEqual(payload.supplier_id, str(self.supplier.id))
        self.assertEqual(payload.supplier_country, "IN")
        self.assertEqual(payload.moq_value, Decimal("100.00"))
        self.assertEqual(payload.origin, "India")  # raw; the engine normalises

    def test_carries_input_versions(self):
        payload = candidate_from_product(self.product)
        self.assertEqual(
            (payload.supplier_version, payload.product_version),
            (self.supplier.version, self.product.version),
        )

    def test_carries_product_price_unit(self):
        self.product.price_unit = "METRIC_TONNE"
        self.product.save()

        payload = candidate_from_product(self.product)

        self.assertEqual(payload.price_unit, "METRIC_TONNE")

    def test_prefilter_excludes_archived_product_model(self):
        self.product.record_status = ProductStatus.ARCHIVED
        self.product.save()

        included, excluded = prefilter_candidates(
            [self.product],
            {
                str(self.product.id): CandidateAssessment(
                    "assessment-1", 1, "ready_for_matching"
                )
            },
        )

        self.assertEqual(included, [])
        self.assertEqual([item.reason_code for item in excluded], ["product_archived"])

    def test_includes_product_and_supplier_evidence_with_expiry(self):
        payload = candidate_from_product(self.product)
        self.assertEqual(
            sorted(item.evidence_type for item in payload.evidence),
            ["ORIGIN_CERTIFICATE", "QUALITY_CERTIFICATE"],
        )
        expiry = {e.evidence_type: e.expiry_date for e in payload.evidence}
        self.assertEqual(expiry["QUALITY_CERTIFICATE"], "2027-01-31")

    def test_unreviewed_evidence_has_no_default_condition(self):
        """APR-19: no default; the registry's "unreviewed" is sent as no condition (the engine gives Unknown)."""
        self.assertEqual(self._conditions()["QUALITY_CERTIFICATE"], "")

    def test_explicitly_recorded_unverified_condition_is_passed_through(self):
        """v2.2 §7.1: receipt is not verification, so Document Received Unverified must be recorded explicitly."""
        self.product_evidence.review_status = "document_received_unverified"
        self.product_evidence.save()
        self.assertEqual(
            self._conditions()["QUALITY_CERTIFICATE"], "DOCUMENT_RECEIVED_UNVERIFIED"
        )

    def test_unrecognised_review_status_has_no_condition(self):
        for status_value in ("verified", "approved", "provided"):
            with self.subTest(review_status=status_value):
                self.product_evidence.review_status = status_value
                self.product_evidence.save()
                self.assertEqual(self._conditions()["QUALITY_CERTIFICATE"], "")

    def test_carries_product_type_code(self):
        """BNCS Q5: the product's product_type_code travels as recorded; missing stays empty."""
        self.assertEqual(candidate_from_product(self.product).product_type_code, "")
        self.product.product_type_code = "BLACK_PEPPER"
        self.product.save()
        self.assertEqual(
            candidate_from_product(self.product).product_type_code, "BLACK_PEPPER"
        )

    def test_reviewed_condition_is_passed_through(self):
        self.product_evidence.review_status = "official_source_checked"
        self.product_evidence.save()
        self.assertEqual(
            self._conditions()["QUALITY_CERTIFICATE"], "OFFICIAL_SOURCE_CHECKED"
        )

    def test_not_provided_presence_wins(self):
        self.product_evidence.presence_status = "not_provided"
        self.product_evidence.review_status = "official_source_checked"
        self.product_evidence.save()
        self.assertEqual(self._conditions()["QUALITY_CERTIFICATE"], "NOT_PROVIDED")

    def test_unknown_values_stay_unknown(self):
        payload = candidate_from_product(self.product)
        self.assertIsNone(payload.capacity_quantity)
        self.assertIsNone(payload.price_min)
        self.assertIsNone(payload.readiness_outcome)
        self.assertIsNone(payload.assessment_id)
        self.assertEqual(payload.declared_attributes, {})

    def test_does_not_filter_archived_suppliers(self):
        self.supplier.record_status = SupplierStatus.ARCHIVED
        self.supplier.save()
        self.assertEqual(
            len(build_candidate_payloads(Product.objects.select_related("supplier"))), 1
        )

    def test_assessment_lookup_by_product(self):
        """Configuration v1.3: the assessment is cited per exact product, not per supplier."""
        assessment = CandidateAssessment("assessment-1", 2, "ready_for_matching")
        payloads = build_candidate_payloads(
            [self.product], {str(self.product.id): assessment}
        )
        self.assertEqual(
            (
                payloads[0].assessment_id,
                payloads[0].assessment_version,
                payloads[0].readiness_outcome,
            ),
            ("assessment-1", 2, "ready_for_matching"),
        )
        by_supplier = build_candidate_payloads(
            [self.product], {str(self.supplier.id): assessment}
        )
        self.assertIsNone(by_supplier[0].assessment_id)
