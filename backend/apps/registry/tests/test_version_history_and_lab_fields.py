"""
Model-level tests for NEW-50 (append-only SupplierVersion & ProductVersion, immutable
MatchRun & MatchResult, snapshot consistency) and NEW-40 (EvidenceItem test_date/lot_number
and lot-scoped ConfirmedEvidenceFailure).
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement
from apps.matching.models import MatchResult, MatchRun
from apps.registry.models import (
    ConfirmedEvidenceFailure,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductVersion,
    Supplier,
    SupplierVersion,
)

User = get_user_model()


class SupplierAndProductVersionTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Spice Co",
            trade_name="SpiceCo",
            country_of_registration="IN",
            version=1,
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Whole Cumin Seeds",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            origin="IN",
            version=1,
        )

    def test_supplier_version_record_and_immutability(self):
        with transaction.atomic():
            v1 = SupplierVersion.record(self.supplier)

        self.assertEqual(v1.version, 1)
        self.assertEqual(v1.content["legal_name"], "Synthetic Spice Co")
        self.assertFalse(v1.backfilled)

        # Updating supplier does not overwrite v1.
        self.supplier.legal_name = "Renamed Spice Co"
        self.supplier.version = 2
        self.supplier.save()

        with transaction.atomic():
            v2 = SupplierVersion.record(self.supplier)

        v1.refresh_from_db()
        self.assertEqual(v1.content["legal_name"], "Synthetic Spice Co")
        self.assertEqual(v2.content["legal_name"], "Renamed Spice Co")

        # Append-only guard: cannot modify or delete.
        v1.backfilled = True
        with self.assertRaises(ValidationError) as ctx:
            v1.save()
        self.assertEqual(ctx.exception.code, "immutable_supplier_version")

        with self.assertRaises(ValidationError) as ctx:
            v1.delete()
        self.assertEqual(ctx.exception.code, "immutable_supplier_version")

    def test_supplier_version_unique_per_supplier_and_version(self):
        with transaction.atomic():
            SupplierVersion.record(self.supplier)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SupplierVersion.record(self.supplier)

    def test_product_version_record_and_immutability(self):
        with transaction.atomic():
            v1 = ProductVersion.record(self.product)

        self.assertEqual(v1.version, 1)
        self.assertEqual(v1.content["product_name"], "Whole Cumin Seeds")

        self.product.product_name = "Organic Whole Cumin Seeds"
        self.product.version = 2
        self.product.save()

        with transaction.atomic():
            v2 = ProductVersion.record(self.product)

        v1.refresh_from_db()
        self.assertEqual(v1.content["product_name"], "Whole Cumin Seeds")
        self.assertEqual(v2.content["product_name"], "Organic Whole Cumin Seeds")

        v1.backfilled = True
        with self.assertRaises(ValidationError) as ctx:
            v1.save()
        self.assertEqual(ctx.exception.code, "immutable_product_version")

        with self.assertRaises(ValidationError) as ctx:
            v1.delete()
        self.assertEqual(ctx.exception.code, "immutable_product_version")


class MatchRunAndResultImmutabilityTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(legal_name="Match Supplier", version=1)
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Black Pepper",
            product_category="AGRICULTURE_FOOD",
            product_type_code="BLACK_PEPPER",
            version=1,
        )
        self.requirement = BuyerRequirement.objects.create(
            buyer_organisation_name="Synthetic Buyer",
            product_category="AGRICULTURE_FOOD",
            product_type_code="BLACK_PEPPER",
            version=1,
        )
        with transaction.atomic():
            self.supplier_v1 = SupplierVersion.record(self.supplier)
            self.product_v1 = ProductVersion.record(self.product)

        now = timezone.now()
        self.run = MatchRun.objects.create(
            requirement=self.requirement,
            requirement_version=1,
            status=MatchRun.Status.COMPLETED,
            engine="rules",
            rules_version="v2.2-rules-r5",
            contract_version="0.5.0",
            dictionary_version="",
            evaluation_date=date(2026, 12, 30),
            started_at=now,
            finished_at=now,
        )
        self.result = MatchResult.objects.create(
            run=self.run,
            candidate_id=str(self.product.pk),
            supplier_id=str(self.supplier.pk),
            supplier_version=1,
            supplier_snapshot=self.supplier_v1,
            product_version=1,
            product_snapshot=self.product_v1,
            evidence_snapshot=[
                {
                    "id": "synthetic-ev-1",
                    "document_type": "LAB_REPORT",
                    "review_status": "THIRD_PARTY_REPORT_SOURCE_CHECKED",
                    "test_date": "2026-10-01",
                    "lot_number": "LOT-001",
                }
            ],
            eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
        )

    def test_match_run_stores_versions_and_is_immutable(self):
        self.assertEqual(self.run.contract_version, "0.5.0")
        self.assertEqual(self.run.dictionary_version, "")

        self.run.dictionary_version = "v0.9.2"
        with self.assertRaises(ValidationError) as ctx:
            self.run.save()
        self.assertEqual(ctx.exception.code, "immutable_match_run")

        with self.assertRaises(ValidationError) as ctx:
            self.run.delete()
        self.assertEqual(ctx.exception.code, "immutable_match_run")

    def test_match_result_preserves_snapshots_and_is_immutable(self):
        # Editing supplier and product does not alter the linked snapshots.
        self.supplier.legal_name = "Updated Supplier"
        self.supplier.version = 2
        self.supplier.save()
        self.product.product_name = "Updated Pepper"
        self.product.version = 2
        self.product.save()

        self.result.refresh_from_db()
        self.assertEqual(
            self.result.supplier_snapshot.content["legal_name"], "Match Supplier"
        )
        self.assertEqual(
            self.result.product_snapshot.content["product_name"], "Black Pepper"
        )
        self.assertEqual(len(self.result.evidence_snapshot), 1)
        self.assertEqual(self.result.evidence_snapshot[0]["lot_number"], "LOT-001")

        self.result.readiness_outcome = "CHANGED"
        with self.assertRaises(ValidationError) as ctx:
            self.result.save()
        self.assertEqual(ctx.exception.code, "immutable_match_result")

        with self.assertRaises(ValidationError) as ctx:
            self.result.delete()
        self.assertEqual(ctx.exception.code, "immutable_match_result")

    def test_match_result_rejects_mismatched_supplier_snapshot(self):
        other_supplier = Supplier.objects.create(legal_name="Other", version=1)
        with transaction.atomic():
            other_v1 = SupplierVersion.record(other_supplier)

        with self.assertRaises(ValidationError) as ctx:
            MatchResult.objects.create(
                run=self.run,
                candidate_id=str(self.product.pk),
                supplier_id=str(self.supplier.pk),
                supplier_version=1,
                supplier_snapshot=other_v1,
                eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
            )
        self.assertEqual(ctx.exception.code, "supplier_snapshot_mismatch")

    def test_match_result_rejects_mismatched_product_snapshot(self):
        other_product = Product.objects.create(
            supplier=self.supplier,
            product_name="Other Cumin",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
            version=1,
        )
        with transaction.atomic():
            other_v1 = ProductVersion.record(other_product)

        with self.assertRaises(ValidationError) as ctx:
            MatchResult.objects.create(
                run=self.run,
                candidate_id=str(self.product.pk),
                supplier_id=str(self.supplier.pk),
                product_version=1,
                product_snapshot=other_v1,
                eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
            )
        self.assertEqual(ctx.exception.code, "product_snapshot_mismatch")


class LabReportFieldsAndLotScopeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reviewer_new40@example.com",
            password="SyntheticPassword123!",
        )
        self.supplier = Supplier.objects.create(legal_name="Lab Supplier")
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Cumin Lot Test",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
        )
        self.requirement = BuyerRequirement.objects.create(
            buyer_organisation_name="Lab Buyer",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
        )
        self.evidence = EvidenceItem.objects.create(
            subject_type=EvidenceSubjectType.PRODUCT,
            subject_id=self.product.pk,
            document_type="LAB_REPORT",
            evidence_reference="LAB-REF-001",
            test_date=date(2026, 10, 1),
            lot_number="LOT-A",
        )
        self.audit = AuditEvent.objects.create(
            action="evidence.confirm_failure",
            object_type="evidence_item",
            object_id=str(self.evidence.pk),
            actor=self.user,
        )

    def test_evidence_stores_test_date_and_lot_number(self):
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.test_date, date(2026, 10, 1))
        self.assertEqual(self.evidence.lot_number, "LOT-A")

    def test_confirmed_failure_scoped_to_tested_lot(self):
        failure = ConfirmedEvidenceFailure.objects.create(
            evidence_item=self.evidence,
            requirement=self.requirement,
            subject_type=self.evidence.subject_type,
            subject_id=self.evidence.subject_id,
            lot_number="LOT-A",
            criterion_id="lab_purity",
            reviewer=self.user,
            reason="Failed pesticide limit for LOT-A.",
            audit_event=self.audit,
        )

        # Same lot matches.
        self.assertTrue(failure.applies_to(self.requirement.pk, self.evidence))

        # Different lot does not match.
        other_lot_evidence = EvidenceItem.objects.create(
            subject_type=EvidenceSubjectType.PRODUCT,
            subject_id=self.product.pk,
            document_type="LAB_REPORT",
            evidence_reference="LAB-REF-002",
            test_date=date(2026, 10, 1),
            lot_number="LOT-B",
        )
        self.assertFalse(failure.applies_to(self.requirement.pk, other_lot_evidence))
