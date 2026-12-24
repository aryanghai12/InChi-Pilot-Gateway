from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, transaction
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.registry.models import (
    ConfirmedEvidenceFailure,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductTypeCode,
    Supplier,
    SupplierStatus,
    SupplierType,
    TranslationStatus,
)
from apps.registry.views import EvidenceItemViewSet


class SupplierRegistryTests(TestCase):
    """
    Test suite for Module M2: Supplier Registry.
    Covers Draft saving, Complete validation gate, Archiving, Concurrency, and RBAC.
    """

    def setUp(self):
        self.client = APIClient()

        # Analyst user (allowed to create/edit)
        self.analyst = User.objects.create_user(
            email="analyst@bncs.local",
            password="Password123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )

        # Reviewer user (read-only for supplier create/edit)
        self.reviewer = User.objects.create_user(
            email="reviewer@bncs.local",
            password="Password123!",
            role=Role.REVIEWER,
            is_verified=True,
        )

    def test_evidence_item_requires_exactly_one_parent_in_database(self):
        supplier = Supplier.objects.create(
            legal_name="Synthetic Evidence Supplier",
            country_of_registration="IN",
        )
        product = Product.objects.create(
            supplier=supplier,
            product_name="Synthetic Evidence Product",
            product_category="Agriculture & Food",
        )

        invalid_parents = (
            {"supplier": None, "product": None},
            {"supplier": supplier, "product": product},
        )
        for index, parents in enumerate(invalid_parents):
            with (
                self.subTest(parents=parents),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                EvidenceItem.objects.create(
                    document_type="CERTIFICATE",
                    evidence_reference=f"SYNTHETIC-INVALID-{index}",
                    **parents,
                )

    def test_evidence_subject_fields_are_derived_from_legacy_parent(self):
        supplier = Supplier.objects.create(legal_name="Evidence Subject Supplier")
        product = Product.objects.create(
            supplier=supplier,
            product_name="Evidence Subject Product",
            product_category="Agriculture & Food",
        )

        supplier_evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="CERTIFICATE",
            evidence_reference="SYNTHETIC-SUPPLIER-SUBJECT",
        )
        product_evidence = EvidenceItem.objects.create(
            product=product,
            document_type="CERTIFICATE",
            evidence_reference="SYNTHETIC-PRODUCT-SUBJECT",
        )

        self.assertEqual(supplier_evidence.subject_type, EvidenceSubjectType.SUPPLIER)
        self.assertEqual(supplier_evidence.subject_id, supplier.pk)
        self.assertEqual(product_evidence.subject_type, EvidenceSubjectType.PRODUCT)
        self.assertEqual(product_evidence.subject_id, product.pk)

    def test_evidence_subject_pair_sets_legacy_parent_and_rejects_mismatch(self):
        supplier = Supplier.objects.create(legal_name="Subject Pair Supplier")
        product = Product.objects.create(
            supplier=supplier,
            product_name="Subject Pair Product",
            product_category="Agriculture & Food",
        )
        evidence = EvidenceItem.objects.create(
            subject_type=EvidenceSubjectType.PRODUCT,
            subject_id=product.pk,
            document_type="CERTIFICATE",
            evidence_reference="SYNTHETIC-SUBJECT-PAIR",
        )
        self.assertEqual(evidence.product_id, product.pk)
        self.assertIsNone(evidence.supplier_id)

        evidence.subject_type = EvidenceSubjectType.SUPPLIER
        evidence.subject_id = supplier.pk
        evidence.supplier_id = supplier.pk
        evidence.product_id = product.pk
        with self.assertRaises(ValidationError):
            evidence.save()

    def test_database_rejects_unsupported_evidence_subject_type(self):
        supplier = Supplier.objects.create(legal_name="Invalid Subject Supplier")
        evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="CERTIFICATE",
            evidence_reference="SYNTHETIC-INVALID-SUBJECT",
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            EvidenceItem.objects.filter(pk=evidence.pk).update(
                subject_type="buyer_requirement"
            )

    def test_confirmed_evidence_failure_links_reviewer_criterion_and_audit(self):
        supplier = Supplier.objects.create(
            legal_name="Synthetic Failure Supplier",
            country_of_registration="IN",
        )
        evidence = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="CERTIFICATE",
            evidence_reference="SYNTHETIC-FAILURE-001",
        )
        audit_event = AuditEvent.objects.create(
            actor=self.reviewer,
            action="confirm_evidence_failure",
            object_type="evidenceitem",
            object_id=str(evidence.pk),
            reason="Synthetic objective failure.",
        )

        failure = ConfirmedEvidenceFailure.objects.create(
            evidence_item=evidence,
            criterion_id="BUY-022",
            reviewer=self.reviewer,
            reason="Synthetic objective failure.",
            audit_event=audit_event,
        )

        self.assertEqual(failure.evidence_item, evidence)
        self.assertEqual(failure.criterion_id, "BUY-022")
        self.assertEqual(failure.reviewer, self.reviewer)
        self.assertEqual(failure.audit_event_id, audit_event.pk)
        self.assertIsNotNone(failure.confirmed_at)

        failure.reason = "Edited synthetic failure."
        with self.assertRaises(ValidationError):
            failure.save()
        with self.assertRaises(ValidationError):
            failure.delete()

        with self.assertRaises(IntegrityError), transaction.atomic():
            ConfirmedEvidenceFailure.objects.create(
                evidence_item=evidence,
                criterion_id=" ",
                reviewer=self.reviewer,
                reason=" ",
                audit_event=AuditEvent.objects.create(
                    actor=self.reviewer,
                    action="confirm_evidence_failure",
                    object_type="evidenceitem",
                    object_id=str(evidence.pk),
                    reason="",
                ),
            )

    def test_create_draft_supplier_success(self):
        """M2-AC1: Analyst can save a draft supplier with partial/draft-minimum fields."""
        self.client.force_login(self.analyst)

        payload = {
            "legal_name": "Agro Bharat Pvt Ltd",
            "country_of_registration": "IN",
        }
        response = self.client.post("/api/v1/suppliers/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["legal_name"], "Agro Bharat Pvt Ltd")
        self.assertEqual(data["record_status"], SupplierStatus.DRAFT)
        self.assertEqual(data["version"], 1)

        # Verify audit event emitted
        self.assertTrue(
            AuditEvent.objects.filter(object_id=data["id"], action="create").exists()
        )

    def test_complete_supplier_validation_failure(self):
        """M2-AC2: Marking Complete fails with field errors if mandatory fields are missing."""
        self.client.force_login(self.analyst)

        # Create draft missing supplier_type
        supplier = Supplier.objects.create(
            legal_name="Partial Agro Ltd",
            country_of_registration="IN",
            supplier_type="",
            record_status=SupplierStatus.DRAFT,
            created_by=self.analyst,
        )

        # Attempt to mark complete
        response = self.client.post(f"/api/v1/suppliers/{supplier.id}/complete/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        data = response.json()
        self.assertEqual(data["code"], "validation_error")
        self.assertIn("supplier_type", data["field_errors"])

    def test_complete_supplier_success(self):
        """M2-AC2: Marking Complete succeeds when all required fields are present."""
        self.client.force_login(self.analyst)

        supplier = Supplier.objects.create(
            legal_name="Complete Exports Ltd",
            country_of_registration="IN",
            supplier_type=SupplierType.MANUFACTURER,
            record_status=SupplierStatus.DRAFT,
            created_by=self.analyst,
        )

        response = self.client.post(f"/api/v1/suppliers/{supplier.id}/complete/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        supplier.refresh_from_db()
        self.assertEqual(supplier.record_status, SupplierStatus.COMPLETE)
        self.assertEqual(supplier.version, 2)

        # Verify audit event for complete
        self.assertTrue(
            AuditEvent.objects.filter(
                object_id=str(supplier.id), action="complete"
            ).exists()
        )

    def test_archive_supplier_success(self):
        """Analyst can archive a supplier record."""
        self.client.force_login(self.analyst)

        supplier = Supplier.objects.create(
            legal_name="To Archive Ltd",
            country_of_registration="IN",
            supplier_type=SupplierType.TRADER,
            record_status=SupplierStatus.DRAFT,
            created_by=self.analyst,
        )

        response = self.client.post(f"/api/v1/suppliers/{supplier.id}/archive/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        supplier.refresh_from_db()
        self.assertEqual(supplier.record_status, SupplierStatus.ARCHIVED)

    def test_supplier_concurrency_conflict(self):
        """M2-AC7: Updating with a stale version returns HTTP 409 Conflict."""
        self.client.force_login(self.analyst)

        supplier = Supplier.objects.create(
            legal_name="Concurrency Corp",
            country_of_registration="IN",
            supplier_type=SupplierType.MERCHANT_EXPORTER,
            version=2,
            created_by=self.analyst,
        )

        # Send stale version=1
        update_payload = {
            "legal_name": "Concurrency Corp Updated",
            "version": 1,
        }
        response = self.client.patch(
            f"/api/v1/suppliers/{supplier.id}/", update_payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        data = response.json()
        self.assertEqual(data["code"], "conflict")

    def test_supplier_rbac_reviewer_denied_create(self):
        """RBAC: Reviewer cannot create a supplier (403 Forbidden)."""
        self.client.force_login(self.reviewer)

        payload = {
            "legal_name": "Unauthorized Create",
            "country_of_registration": "IN",
        }
        response = self.client.post("/api/v1/suppliers/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.json()["code"], "permission_denied")


class ProductCatalogueTests(TestCase):
    """
    Test suite for Module M3: Product Catalogue.
    Covers creation, supplier linkage, Mandarin fields, units/pricing validation, and concurrency.
    """

    def setUp(self):
        self.client = APIClient()

        self.analyst = User.objects.create_user(
            email="analyst@bncs.local",
            password="Password123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )

        self.supplier = Supplier.objects.create(
            legal_name="Bharat Rice Mills",
            country_of_registration="IN",
            supplier_type=SupplierType.MANUFACTURER,
            record_status=SupplierStatus.COMPLETE,
            created_by=self.analyst,
        )

        self.archived_supplier = Supplier.objects.create(
            legal_name="Old Mills",
            country_of_registration="IN",
            record_status=SupplierStatus.ARCHIVED,
            created_by=self.analyst,
        )

    def test_product_type_code_accepts_only_bncs_confirmed_values(self):
        self.assertEqual(
            set(dict(ProductTypeCode.choices)),
            {"CUMIN_SEEDS", "BLACK_PEPPER"},
        )
        for product_type_code in ProductTypeCode.values:
            with self.subTest(product_type_code=product_type_code):
                product = Product.objects.create(
                    supplier=self.supplier,
                    product_name=f"Demo {product_type_code}",
                    product_category="agriculture_food",
                    product_type_code=product_type_code,
                )
                self.assertEqual(product.product_type_code, product_type_code)

    def test_database_rejects_unsupported_product_type_code(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Product.objects.create(
                supplier=self.supplier,
                product_name="Invalid Demo Product",
                product_category="agriculture_food",
                product_type_code="TURMERIC",
            )

    def test_create_product_success(self):
        """M3-AC1: Commercial Analyst can create a product linked to an existing supplier."""
        self.client.force_login(self.analyst)

        payload = {
            "supplier": str(self.supplier.id),
            "product_name": "Basmati 1121 Steam Rice",
            "product_category": "rice",
            "product_type_code": "CUMIN_SEEDS",
            "description": "Extra long grain aromatic basmati rice.",
            "moq_value": "25.00",
            "moq_unit": "MT",
            "price_min": "900.00",
            "price_max": "1100.00",
            "currency": "USD",
            "price_unit": "METRIC_TONNE",
            "capacity_quantity": "500.00",
            "capacity_unit": "MT",
            "capacity_period": "MONTH",
            "lead_time_value": 21,
            "lead_time_unit": "DAYS",
        }
        response = self.client.post("/api/v1/products/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["product_name"], "Basmati 1121 Steam Rice")
        self.assertEqual(data["supplier_name"], "Bharat Rice Mills")
        self.assertEqual(data["translation_status"], TranslationStatus.NOT_PROVIDED)
        self.assertEqual(data["price_unit"], "METRIC_TONNE")

    def test_product_record_status_cannot_be_changed_by_patch(self):
        self.client.force_login(self.analyst)
        product = Product.objects.create(
            supplier=self.supplier,
            product_name="Archived Demo Product",
            product_category="rice",
            created_by=self.analyst,
        )

        response = self.client.patch(
            f"/api/v1/products/{product.id}/",
            {"record_status": "archived", "version": product.version},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertEqual(response.json()["record_status"], "active")
        product.refresh_from_db()
        self.assertEqual(product.record_status, "active")

    def test_create_product_under_archived_supplier_rejected(self):
        """Cannot create products under an archived supplier."""
        self.client.force_login(self.analyst)

        payload = {
            "supplier": str(self.archived_supplier.id),
            "product_name": "Product for Archived",
            "product_category": "rice",
            "product_type_code": "CUMIN_SEEDS",
        }
        response = self.client.post("/api/v1/products/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("supplier", response.json()["field_errors"])

    def test_product_mandarin_translation_status(self):
        """M3-AC4: Supplying Mandarin text updates translation_status to provided_unreviewed."""
        self.client.force_login(self.analyst)

        payload = {
            "supplier": str(self.supplier.id),
            "product_name": "Organic Black Pepper",
            "product_category": "spices",
            "product_type_code": "BLACK_PEPPER",
            "product_name_zh": "有机黑胡椒",
            "short_description_zh": "高品质印度黑胡椒",
        }
        response = self.client.post("/api/v1/products/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertEqual(data["product_name_zh"], "有机黑胡椒")
        self.assertEqual(
            data["translation_status"], TranslationStatus.PROVIDED_UNREVIEWED
        )

    def test_product_validation_errors(self):
        """M3-AC2: Validate positive numeric values, units, and price bounds."""
        self.client.force_login(self.analyst)

        payload = {
            "supplier": str(self.supplier.id),
            "product_name": "Invalid Product",
            "product_category": "pulses",
            "product_type_code": "CUMIN_SEEDS",
            "moq_value": "-5.00",  # Negative MOQ
            "price_min": "1000.00",
            "price_max": "800.00",  # Max < Min
            "lead_time_value": 0,  # Zero lead time
        }
        response = self.client.post("/api/v1/products/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        field_errors = response.json()["field_errors"]
        self.assertIn("moq_value", field_errors)
        self.assertIn("price_max", field_errors)
        self.assertIn("lead_time_value", field_errors)

    def test_product_concurrency_conflict(self):
        """Product update with stale version returns 409 Conflict."""
        self.client.force_login(self.analyst)

        product = Product.objects.create(
            supplier=self.supplier,
            product_name="Concurrency Rice",
            product_category="rice",
            version=3,
            created_by=self.analyst,
        )

        update_payload = {
            "product_name": "Updated Concurrency Rice",
            "version": 1,  # Stale version
        }
        response = self.client.patch(
            f"/api/v1/products/{product.id}/", update_payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.json()["code"], "conflict")

    def test_frontend_supplier_payload_compatibility(self):
        """Verify frontend-specific payload shape (nested contact_details, address alias, Title Case) works."""
        self.client.force_login(self.analyst)

        frontend_payload = {
            "legal_name": "Frontend Compatible Exporters",
            "country_of_registration": "IN",
            "supplier_type": "Manufacturer",  # Title Case
            "address_registration_reference": "Plot 42, Export City",
            "contact_details": {
                "contact_name": "Priyanka Singh",
                "email": "priyanka@frontend.local",
                "phone": "+91 9876543210",
            },
            "industry_description": "Agricultural commodities",
            "record_status": "Draft",  # Title Case
        }
        response = self.client.post(
            "/api/v1/suppliers/", frontend_payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()

        # Check both id and supplier_id are exposed
        self.assertIn("id", data)
        self.assertIn("supplier_id", data)
        self.assertEqual(data["id"], data["supplier_id"])
        self.assertEqual(data["supplier_type"], "manufacturer")
        self.assertEqual(data["record_status"], "draft")
        self.assertEqual(data["address"], "Plot 42, Export City")
        self.assertEqual(data["contact_details"]["contact_name"], "Priyanka Singh")
        self.assertEqual(data["contact_details"]["email"], "priyanka@frontend.local")

    def test_frontend_product_payload_compatibility(self):
        """Verify frontend-specific product payload (supplier_id alias, minimum_order_quantity, indicative_price) works."""
        self.client.force_login(self.analyst)

        frontend_payload = {
            "supplier_id": str(self.supplier.id),
            "product_name": "Frontend Sourced Basmati",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "minimum_order_quantity": 25,
            "minimum_order_unit": "tonnes",
            "indicative_price_min": 750,
            "indicative_price_max": 850,
            "currency": "USD",
            "price_basis": "FOB",
            "translation_status": "Not provided",
        }
        response = self.client.post(
            "/api/v1/products/", frontend_payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()

        # Check both id and product_id are exposed
        self.assertIn("id", data)
        self.assertIn("product_id", data)
        self.assertEqual(data["id"], data["product_id"])
        self.assertEqual(data["supplier_id"], str(self.supplier.id))
        self.assertEqual(data["translation_status"], "not_provided")
        self.assertEqual(data["minimum_order_quantity"], 25.0)
        self.assertEqual(data["indicative_price_min"], 750.0)


class EvidenceVerifyAndAuditDiffTests(TestCase):
    """
    PR #109 review (M3, CodeRabbit #5-#9): verify input validation, atomic save + audit,
    and foreign-key audit diffs that record primary keys.
    """

    def setUp(self):
        self.client = APIClient()
        self.analyst = User.objects.create_user(
            email="analyst-evd@bncs.local",
            password="Password123!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="reviewer-evd@bncs.local",
            password="Password123!",
            role=Role.REVIEWER,
            is_verified=True,
        )
        self.supplier = Supplier.objects.create(
            legal_name="Evidence Supplier", country_of_registration="IN"
        )
        self.evidence = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="test_report",
            document_name="Synthetic Test Report",
            evidence_reference="REF-001",
            review_status="unreviewed",
        )
        self.url = f"/api/v1/evidence/{self.evidence.id}/verify/"

    def verify(self, payload):
        # NEW-27: the Analyst records evidence conditions (v2.2 §4.2, §7.1).
        self.client.force_login(self.analyst)
        return self.client.post(self.url, payload, format="json")

    def test_invalid_reason_values_return_400(self):
        for payload in (
            {"reason": None},
            {"reason": ""},
            {"reason": "   "},
            {"reason": 123},
            {"reason": ["x"]},
            {},
        ):
            with self.subTest(payload=payload):
                response = self.verify(payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("reason", response.json()["field_errors"])
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")
        self.assertFalse(AuditEvent.objects.filter(action="verify").exists())

    def test_invalid_condition_values_return_400(self):
        for field in ("condition", "evidence_condition"):
            for value in ("approved", "verified", "x" * 51, 5, None):
                with self.subTest(field=field, value=value):
                    response = self.verify({"reason": "Checked source", field: value})
                    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                    self.assertIn(field, response.json()["field_errors"])
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")

    def test_condition_is_required_with_no_default(self):
        # APR-19 / NEW-37: the condition must always be stated; nothing is stored without it.
        for payload in (
            {"reason": "Checked GACC registry"},
            {"reason": "Checked GACC registry", "condition": ""},
            {"reason": "Checked GACC registry", "evidence_condition": ""},
        ):
            with self.subTest(payload=payload):
                response = self.verify(payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                errors = response.json()["field_errors"]
                self.assertTrue(
                    "condition" in errors or "evidence_condition" in errors, errors
                )
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")
        self.assertFalse(AuditEvent.objects.filter(action="verify").exists())

    def test_explicit_condition_and_alias_precedence(self):
        response = self.verify(
            {
                "reason": "  Checked GACC registry  ",
                "condition": "official_source_checked",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertEqual(response.json()["review_status"], "official_source_checked")
        event = AuditEvent.objects.get(action="verify", object_id=str(self.evidence.id))
        self.assertEqual(event.reason, "Checked GACC registry")
        self.assertEqual(
            event.changes["review_status"],
            {"before": "unreviewed", "after": "official_source_checked"},
        )

        response = self.verify(
            {
                "reason": "Expired",
                "condition": "expired",
                "evidence_condition": "discrepancy",
            }
        )
        self.assertEqual(response.json()["review_status"], "expired")
        response = self.verify(
            {"reason": "Conflict", "evidence_condition": "discrepancy"}
        )
        self.assertEqual(response.json()["review_status"], "discrepancy")

    def test_verify_writes_only_review_status(self):
        # Simulate a concurrent analyst edit that lands after the reviewer's request loaded
        # the row: the verify save must not overwrite evidence_reference with a stale value.
        original_get_object = EvidenceItemViewSet.get_object

        def get_object_then_concurrent_edit(view):
            obj = original_get_object(view)
            EvidenceItem.objects.filter(pk=obj.pk).update(
                evidence_reference="REF-EDITED"
            )
            return obj

        with patch.object(
            EvidenceItemViewSet, "get_object", get_object_then_concurrent_edit
        ):
            response = self.verify(
                {"reason": "Checked", "condition": "official_source_checked"}
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.evidence_reference, "REF-EDITED")
        self.assertEqual(response.json()["evidence_reference"], "REF-EDITED")

    def test_verify_rolls_back_when_audit_write_fails(self):
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            response = self.verify(
                {"reason": "Checked", "condition": "official_source_checked"}
            )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")

    def test_reviewer_denied_and_admin_allowed(self):
        # NEW-27: Reviewers only review evidence; Analyst and Admin record the condition.
        self.client.force_login(self.reviewer)
        response = self.client.post(
            self.url,
            {"reason": "Reviewer check", "condition": "official_source_checked"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.evidence.refresh_from_db()
        self.assertEqual(self.evidence.review_status, "unreviewed")

        admin = User.objects.create_user(
            email="admin-evd@bncs.local",
            password="Password123!",
            role=Role.PLATFORM_ADMIN,
            is_verified=True,
        )
        self.client.force_login(admin)
        response = self.client.post(
            self.url,
            {
                "reason": "Admin checked GACC registry",
                "condition": "official_source_checked",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        event = AuditEvent.objects.get(action="verify", object_id=str(self.evidence.id))
        self.assertEqual(event.actor, admin)
        self.assertEqual(event.reason, "Admin checked GACC registry")

    def test_foreign_key_diff_records_primary_keys(self):
        # Two suppliers with the same display name must still give a distinguishable diff.
        twin_a = Supplier.objects.create(
            legal_name="Twin Supplier", country_of_registration="IN"
        )
        twin_b = Supplier.objects.create(
            legal_name="Twin Supplier", country_of_registration="IN"
        )
        evidence = EvidenceItem.objects.create(
            supplier=twin_a,
            document_type="certificate",
            document_name="Cert",
            evidence_reference="REF-T",
        )
        self.client.force_login(self.analyst)
        response = self.client.patch(
            f"/api/v1/evidence/{evidence.id}/",
            {"supplier": str(twin_b.id)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        event = AuditEvent.objects.get(action="update", object_id=str(evidence.id))
        diff = event.changes["supplier"]
        self.assertEqual(diff["before"], str(twin_a.id))
        self.assertEqual(diff["after"], str(twin_b.id))
        self.assertEqual(diff["before_display"], diff["after_display"])


class SupplierCountryCodeTests(TestCase):
    """CFG-12 / NEW-04: the supplier country is an ISO 3166-1 alpha-2 code, never converted."""

    def setUp(self):
        self.analyst = User.objects.create_user(
            email="country-analyst@example.test",
            password="Synthetic-Pass-3!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)

    def create(self, country):
        return self.client.post(
            "/api/v1/suppliers/",
            {
                "legal_name": "Synthetic Country Supplier",
                "country_of_registration": country,
            },
            format="json",
        )

    def test_two_letter_codes_are_stored_upper_case(self):
        for sent, stored in (("IN", "IN"), ("in", "IN"), (" cn ", "CN"), ("Sg", "SG")):
            with self.subTest(sent=sent):
                response = self.create(sent)
                self.assertEqual(
                    response.status_code, status.HTTP_201_CREATED, response.content
                )
                self.assertEqual(response.json()["country_of_registration"], stored)

    def test_names_and_other_codes_are_refused_not_converted(self):
        before = Supplier.objects.count()
        for value in ("India", "China", "IND", "CHN", "I", "I1", "", "   "):
            with self.subTest(value=value):
                response = self.create(value)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn(
                    "country_of_registration", response.json()["field_errors"]
                )
        self.assertEqual(Supplier.objects.count(), before)

    def test_patch_refuses_names_and_keeps_the_stored_code(self):
        supplier = Supplier.objects.create(
            legal_name="Synthetic Patch Supplier", country_of_registration="IN"
        )
        url = f"/api/v1/suppliers/{supplier.pk}/"
        for value in ("China", "CHN", "India"):
            with self.subTest(value=value):
                response = self.client.patch(
                    url,
                    {"country_of_registration": value, "version": supplier.version},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(
                    "country_of_registration", response.json()["field_errors"]
                )
        supplier.refresh_from_db()
        self.assertEqual(supplier.country_of_registration, "IN")

        response = self.client.patch(
            url,
            {"country_of_registration": "cn", "version": supplier.version},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        supplier.refresh_from_db()
        self.assertEqual(supplier.country_of_registration, "CN")
