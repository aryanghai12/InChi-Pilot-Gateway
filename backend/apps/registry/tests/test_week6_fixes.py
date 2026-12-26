"""
Registry fixes: product partial update with a price (ISSUE-009), evidence parent rule
(ISSUE-016), version handling (NEW-26) and audit atomicity (ISSUE-006).

All users and records are synthetic.
"""

from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.registry.models import (
    EvidenceItem,
    Product,
    Supplier,
    SupplierStatus,
    SupplierType,
)


class RegistryFixBase(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="reg-analyst@example.test",
            password="Synthetic-Pass-7!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Spices Ltd",
            country_of_registration="IN",
            record_status=SupplierStatus.COMPLETE,
            supplier_type=SupplierType.MANUFACTURER,
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Turmeric",
            product_category="spices",
            price_min="10.00",
            price_max="12.00",
            currency="USD",
        )


class ProductPricedPartialUpdateTests(RegistryFixBase):
    """ISSUE-009 and QA-003."""

    def url(self):
        return f"/api/v1/products/{self.product.pk}/"

    def test_name_only_patch_on_priced_product_succeeds(self):
        response = self.client.patch(
            self.url(), {"product_name": "Renamed"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.product.refresh_from_db()
        self.assertEqual(
            (self.product.product_name, self.product.currency), ("Renamed", "USD")
        )

    def test_price_change_without_currency_is_rejected(self):
        response = self.client.patch(self.url(), {"price_min": "11.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("currency", response.json()["field_errors"])

    def test_price_change_with_currency_succeeds(self):
        response = self.client.patch(
            self.url(), {"price_min": "11.00", "currency": "INR"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.product.refresh_from_db()
        self.assertEqual(self.product.currency, "INR")

    def test_create_with_price_requires_currency(self):
        # QA-003: a priced product must state its currency when it is created.
        response = self.client.post(
            "/api/v1/products/",
            {
                "supplier": str(self.supplier.pk),
                "product_name": "Chilli",
                "product_category": "spices",
                "product_type_code": "BLACK_PEPPER",
                "price_min": "5.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("currency", response.json()["field_errors"])


class EvidenceParentTests(RegistryFixBase):
    """ISSUE-016: evidence links to exactly one supplier or one product."""

    def post(self, payload):
        base = {"document_type": "certificate", "evidence_reference": "SYN-2"}
        return self.client.post("/api/v1/evidence/", {**base, **payload}, format="json")

    def test_orphan_and_double_parent_rejected(self):
        for payload in (
            {},
            {"supplier": str(self.supplier.pk), "product": str(self.product.pk)},
        ):
            with self.subTest(payload=list(payload)):
                response = self.post(payload)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("non_field_errors", response.json()["field_errors"])
        self.assertEqual(EvidenceItem.objects.count(), 0)

    def test_single_parent_accepted(self):
        for payload in (
            {"supplier": str(self.supplier.pk)},
            {"product": str(self.product.pk)},
            {"entity_type": "supplier", "entity_id": str(self.supplier.pk)},
        ):
            with self.subTest(payload=list(payload)):
                self.assertEqual(
                    self.post(payload).status_code, status.HTTP_201_CREATED
                )


class RegistryVersionTests(RegistryFixBase):
    """NEW-26 alignment: validated integer comparison for suppliers and products."""

    def test_decimal_string_and_stale_versions(self):
        for url, field in (
            (f"/api/v1/suppliers/{self.supplier.pk}/", "trade_name"),
            (f"/api/v1/products/{self.product.pk}/", "description"),
        ):
            with self.subTest(url=url):
                self.assertEqual(
                    self.client.patch(
                        url, {field: "a", "version": "1.0"}, format="json"
                    ).status_code,
                    200,
                )
                self.assertEqual(
                    self.client.patch(
                        url, {field: "b", "version": 1}, format="json"
                    ).status_code,
                    409,
                )
                self.assertEqual(
                    self.client.patch(
                        url, {field: "c", "version": "x"}, format="json"
                    ).status_code,
                    400,
                )


class RegistryAuditAtomicityTests(RegistryFixBase):
    """ISSUE-006: with the audit insert failing, supplier and product changes do not persist."""

    def test_supplier_and_product_writes_roll_back(self):
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            created = self.client.post(
                "/api/v1/suppliers/",
                {"legal_name": "Ghost Supplier", "country_of_registration": "IN"},
                format="json",
            )
            renamed = self.client.patch(
                f"/api/v1/products/{self.product.pk}/",
                {"product_name": "Lost"},
                format="json",
            )
            completed = self.client.post(
                f"/api/v1/suppliers/{self.supplier.pk}/archive/", {}, format="json"
            )
        for response in (created, renamed, completed):
            self.assertEqual(
                response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        self.assertFalse(Supplier.objects.filter(legal_name="Ghost Supplier").exists())
        self.product.refresh_from_db()
        self.supplier.refresh_from_db()
        self.assertEqual(self.product.product_name, "Turmeric")
        self.assertEqual(self.supplier.record_status, SupplierStatus.COMPLETE)
