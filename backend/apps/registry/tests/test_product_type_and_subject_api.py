"""
Product type code and canonical evidence subject on the registry API (PR #159 cutover).

* product_type_code (CFG-04: CUMIN_SEEDS, BLACK_PEPPER) is required on product create and
  full update, validated on partial update when sent, and filterable.
* Evidence links by subject_type ("supplier" / "product") + subject_id. The legacy supplier /
  product and entity_type / entity_id inputs still work, stay in sync, and must agree with the
  subject pair when both are sent. Unknown subjects are a 400, never a foreign-key error.

All users and records are synthetic.
"""

import uuid
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.registry.models import EvidenceItem, Product, Supplier

PRODUCTS = "/api/v1/products/"
EVIDENCE = "/api/v1/evidence/"


class RegistryApiBase(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="pt-analyst@example.test",
            password="Synthetic-Pass-8!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Spice Exports", country_of_registration="IN"
        )
        self.other_supplier = Supplier.objects.create(
            legal_name="Synthetic Pepper Traders", country_of_registration="IN"
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic cumin seeds",
            product_category="Agriculture and Food",
            product_type_code="CUMIN_SEEDS",
        )


class ProductTypeCodeApiTests(RegistryApiBase):
    def payload(self, **overrides):
        body = {
            "supplier": str(self.supplier.pk),
            "product_name": "Synthetic black pepper",
            "product_category": "Agriculture and Food",
            "product_type_code": "BLACK_PEPPER",
        }
        body.update(overrides)
        return {k: v for k, v in body.items() if v is not None}

    def test_create_accepts_each_active_code_and_returns_it(self):
        for code in ("CUMIN_SEEDS", "BLACK_PEPPER"):
            with self.subTest(code=code):
                response = self.client.post(
                    PRODUCTS, self.payload(product_type_code=code), format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.json()["product_type_code"], code)
                self.assertEqual(
                    Product.objects.get(pk=response.json()["id"]).product_type_code,
                    code,
                )

    def test_create_rejects_missing_blank_or_unknown_code(self):
        before = Product.objects.count()
        for label, value in (
            ("missing", None),
            ("blank", ""),
            ("whitespace", "   "),
            ("unknown", "TURMERIC"),
            ("lower case", "cumin_seeds"),
            ("label not code", "Cumin seeds"),
        ):
            with self.subTest(label):
                response = self.client.post(
                    PRODUCTS, self.payload(product_type_code=value), format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn("product_type_code", response.json()["field_errors"])
        self.assertEqual(Product.objects.count(), before)

    def test_full_update_requires_the_code(self):
        url = f"{PRODUCTS}{self.product.pk}/"
        body = self.payload(product_type_code=None, version=self.product.version)
        response = self.client.put(url, body, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("product_type_code", response.json()["field_errors"])

        body["product_type_code"] = "BLACK_PEPPER"
        self.assertEqual(self.client.put(url, body, format="json").status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.product_type_code, "BLACK_PEPPER")

    def test_partial_update_validates_the_code_only_when_sent(self):
        url = f"{PRODUCTS}{self.product.pk}/"
        for value in ("", "TURMERIC"):
            with self.subTest(value=value):
                response = self.client.patch(
                    url,
                    {"product_type_code": value, "version": self.product.version},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("product_type_code", response.json()["field_errors"])
        self.product.refresh_from_db()
        self.assertEqual(self.product.product_type_code, "CUMIN_SEEDS")

        # A legacy row stored without a code can still have other fields edited.
        legacy = Product.objects.create(
            supplier=self.supplier,
            product_name="Legacy product",
            product_category="Agriculture and Food",
        )
        response = self.client.patch(
            f"{PRODUCTS}{legacy.pk}/",
            {"description": "Edited", "version": legacy.version},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(response.json()["product_type_code"], "")

    def test_filter_by_product_type_code(self):
        pepper = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic pepper",
            product_category="Agriculture and Food",
            product_type_code="BLACK_PEPPER",
        )
        response = self.client.get(f"{PRODUCTS}?product_type_code=black_pepper")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [p["id"] for p in response.json()["results"]], [str(pepper.pk)]
        )

        response = self.client.get(f"{PRODUCTS}?product_type_code=TURMERIC")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("product_type_code", response.json()["field_errors"])


class EvidenceSubjectApiTests(RegistryApiBase):
    def create(self, **link):
        body = {
            "document_type": "PHYTOSANITARY_CERTIFICATE",
            "evidence_reference": "SYN-1",
        }
        body.update(link)
        return self.client.post(EVIDENCE, body, format="json")

    def test_create_with_subject_pair_syncs_the_legacy_parent(self):
        for subject_type, target in (
            ("supplier", self.supplier),
            ("product", self.product),
        ):
            with self.subTest(subject_type=subject_type):
                response = self.create(
                    subject_type=subject_type, subject_id=str(target.pk)
                )
                self.assertEqual(
                    response.status_code, status.HTTP_201_CREATED, response.json()
                )
                body = response.json()
                self.assertEqual(body["subject_type"], subject_type)
                self.assertEqual(body["subject_id"], str(target.pk))
                self.assertEqual(body["entity_type"], subject_type)
                self.assertEqual(body["entity_id"], str(target.pk))
                self.assertEqual(body[subject_type], str(target.pk))
                other = "product" if subject_type == "supplier" else "supplier"
                self.assertIsNone(body[other])
                stored = EvidenceItem.objects.get(pk=body["id"])
                self.assertEqual(
                    (stored.subject_type, stored.subject_id), (subject_type, target.pk)
                )

    def test_legacy_inputs_still_work_and_return_the_subject_pair(self):
        cases = (
            ({"supplier": str(self.supplier.pk)}, "supplier", self.supplier),
            ({"product": str(self.product.pk)}, "product", self.product),
            (
                {"entity_type": "product", "entity_id": str(self.product.pk)},
                "product",
                self.product,
            ),
        )
        for link, subject_type, target in cases:
            with self.subTest(link=link):
                response = self.create(**link)
                self.assertEqual(
                    response.status_code, status.HTTP_201_CREATED, response.json()
                )
                self.assertEqual(response.json()["subject_type"], subject_type)
                self.assertEqual(response.json()["subject_id"], str(target.pk))

    def test_invalid_or_incomplete_subjects_are_400(self):
        before = EvidenceItem.objects.count()
        cases = (
            ("no link", {}, "non_field_errors"),
            ("type only", {"subject_type": "supplier"}, "subject_id"),
            ("id only", {"subject_id": str(self.supplier.pk)}, "subject_type"),
            (
                "unknown type",
                {
                    "subject_type": "buyer_requirement",
                    "subject_id": str(self.supplier.pk),
                },
                "subject_type",
            ),
            (
                "blank type",
                {"subject_type": "", "subject_id": str(self.supplier.pk)},
                "subject_type",
            ),
            (
                "not a uuid",
                {"subject_type": "supplier", "subject_id": "abc"},
                "subject_id",
            ),
            (
                "unknown supplier",
                {"subject_type": "supplier", "subject_id": str(uuid.uuid4())},
                "subject_id",
            ),
            (
                "product id as supplier",
                {"subject_type": "supplier", "subject_id": str(self.product.pk)},
                "subject_id",
            ),
        )
        for label, link, field in cases:
            with self.subTest(label):
                response = self.create(**link)
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST, response.content
                )
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn(field, response.json()["field_errors"])
        self.assertEqual(EvidenceItem.objects.count(), before)

    def test_subject_pair_and_legacy_fields_must_agree(self):
        before = EvidenceItem.objects.count()
        for label, link in (
            ("other supplier", {"supplier": str(self.other_supplier.pk)}),
            ("product given", {"product": str(self.product.pk)}),
            (
                "entity mismatch",
                {"entity_type": "supplier", "entity_id": str(self.other_supplier.pk)},
            ),
        ):
            with self.subTest(label):
                response = self.create(
                    subject_type="supplier", subject_id=str(self.supplier.pk), **link
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("non_field_errors", response.json()["field_errors"])
        self.assertEqual(EvidenceItem.objects.count(), before)

        matching = self.create(
            subject_type="supplier",
            subject_id=str(self.supplier.pk),
            supplier=str(self.supplier.pk),
        )
        self.assertEqual(matching.status_code, status.HTTP_201_CREATED, matching.json())

    def test_patch_subject_moves_the_evidence_and_audits_the_change(self):
        evidence_id = self.create(supplier=str(self.supplier.pk)).json()["id"]
        response = self.client.patch(
            f"{EVIDENCE}{evidence_id}/",
            {"subject_type": "product", "subject_id": str(self.product.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        body = response.json()
        self.assertEqual(
            (body["subject_type"], body["subject_id"]),
            ("product", str(self.product.pk)),
        )
        self.assertEqual(
            (body["supplier"], body["product"]), (None, str(self.product.pk))
        )
        stored = EvidenceItem.objects.get(pk=evidence_id)
        self.assertEqual(
            (stored.supplier_id, stored.product_id), (None, self.product.pk)
        )

        event = AuditEvent.objects.filter(object_id=evidence_id, action="update").get()
        self.assertEqual(
            event.changes["subject_type"], {"before": "supplier", "after": "product"}
        )
        self.assertEqual(event.changes["subject_id"]["after"], str(self.product.pk))
        self.assertIn("supplier", event.changes)
        self.assertIn("product", event.changes)

    def test_patch_legacy_parent_also_updates_the_subject_pair(self):
        evidence_id = self.create(supplier=str(self.supplier.pk)).json()["id"]
        response = self.client.patch(
            f"{EVIDENCE}{evidence_id}/",
            {"supplier": str(self.other_supplier.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(response.json()["subject_id"], str(self.other_supplier.pk))
        stored = EvidenceItem.objects.get(pk=evidence_id)
        self.assertEqual(
            (stored.subject_type, stored.subject_id),
            ("supplier", self.other_supplier.pk),
        )

    def test_patch_of_other_fields_keeps_the_subject(self):
        evidence_id = self.create(product=str(self.product.pk)).json()["id"]
        response = self.client.patch(
            f"{EVIDENCE}{evidence_id}/", {"document_name": "Renamed"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(response.json()["subject_type"], "product")
        event = AuditEvent.objects.filter(object_id=evidence_id, action="update").get()
        self.assertNotIn("subject_type", event.changes)

    def test_patch_with_unknown_subject_is_400_and_changes_nothing(self):
        evidence_id = self.create(supplier=str(self.supplier.pk)).json()["id"]
        response = self.client.patch(
            f"{EVIDENCE}{evidence_id}/",
            {"subject_type": "product", "subject_id": str(uuid.uuid4())},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("subject_id", response.json()["field_errors"])
        stored = EvidenceItem.objects.get(pk=evidence_id)
        self.assertEqual(
            (stored.subject_type, stored.supplier_id), ("supplier", self.supplier.pk)
        )

    def test_filter_by_subject(self):
        on_supplier = self.create(supplier=str(self.supplier.pk)).json()["id"]
        on_product = self.create(product=str(self.product.pk)).json()["id"]

        def ids(query):
            response = self.client.get(f"{EVIDENCE}{query}")
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
            return {item["id"] for item in response.json()["results"]}

        self.assertEqual(ids("?subject_type=product"), {on_product})
        self.assertEqual(ids("?subject_type=SUPPLIER"), {on_supplier})
        self.assertEqual(ids(f"?subject_id={self.product.pk}"), {on_product})
        self.assertEqual(
            ids(f"?subject_type=supplier&subject_id={self.product.pk}"), set()
        )
        self.assertEqual(ids(f"?supplier_id={self.supplier.pk}"), {on_supplier})

        for query, field in (
            ("?subject_type=buyer", "subject_type"),
            ("?subject_id=abc", "subject_id"),
        ):
            with self.subTest(query=query):
                response = self.client.get(f"{EVIDENCE}{query}")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.json()["field_errors"])


class LabReportEvidenceApiTests(RegistryApiBase):
    """NEW-40 (APR-45, APR-48): test_date (never future) and lot_number on evidence."""

    def payload(self, **overrides):
        body = {
            "subject_type": "product",
            "subject_id": str(self.product.pk),
            "document_type": "LAB_REPORT",
            "evidence_reference": "SYNTHETIC-LAB-001",
            **overrides,
        }
        return body

    def test_create_and_patch_accept_today_or_past_test_date_and_lot_number(self):
        today = timezone.localdate()
        created = self.client.post(
            EVIDENCE,
            self.payload(test_date=today.isoformat(), lot_number="  LOT-2026-01  "),
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED, created.json())
        body = created.json()
        self.assertEqual(body["test_date"], today.isoformat())
        self.assertEqual(body["lot_number"], "LOT-2026-01")

        past = (today - timedelta(days=90)).isoformat()
        updated = self.client.patch(
            f"{EVIDENCE}{body['id']}/",
            {"test_date": past, "lot_number": "LOT-2026-02"},
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK, updated.json())
        self.assertEqual(updated.json()["test_date"], past)
        self.assertEqual(updated.json()["lot_number"], "LOT-2026-02")

        cleared = self.client.patch(
            f"{EVIDENCE}{body['id']}/",
            {"test_date": None, "lot_number": ""},
            format="json",
        )
        self.assertEqual(cleared.status_code, status.HTTP_200_OK, cleared.json())
        self.assertIsNone(cleared.json()["test_date"])
        self.assertEqual(cleared.json()["lot_number"], "")

    def test_future_test_date_is_refused_on_create_and_patch(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        before = EvidenceItem.objects.count()
        created = self.client.post(
            EVIDENCE,
            self.payload(test_date=tomorrow, lot_number="LOT-FUTURE"),
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("test_date", created.json()["field_errors"])
        self.assertEqual(EvidenceItem.objects.count(), before)

        valid = self.client.post(
            EVIDENCE,
            self.payload(
                test_date=timezone.localdate().isoformat(), lot_number="LOT-OK"
            ),
            format="json",
        ).json()
        updated = self.client.patch(
            f"{EVIDENCE}{valid['id']}/", {"test_date": tomorrow}, format="json"
        )
        self.assertEqual(updated.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("test_date", updated.json()["field_errors"])
        stored = EvidenceItem.objects.get(pk=valid["id"])
        self.assertEqual(stored.test_date, timezone.localdate())
