"""
product_type_code on buyer requirements (CFG-04: CUMIN_SEEDS, BLACK_PEPPER; PR #159 cutover).

Required on create and full update, validated on partial update when sent, filterable, and a
Ready-for-Matching condition on every path (mark-ready/, create as Ready, PATCH of a Ready
requirement). Legacy rows stored with "" are blocked from Ready and report the reason in
blocking_reasons; a legacy Ready row reports matching_ready false.

All users and records are synthetic.
"""

from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.demand.models import BuyerRequirement, ProductCategory, RequirementStatus
from apps.demand.services import PRODUCT_TYPE_REQUIRED_REASON

REQUIREMENTS = "/api/v1/requirements/"


class RequirementProductTypeBase(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="ptc-analyst@example.test",
            password="Synthetic-Pass-9!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)

    def payload(self, **overrides):
        body = {
            "buyer_organisation_name": "Synthetic Spice Buyer",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "Cumin seeds; whole; machine cleaned",
            "quantity_value": "20.00",
            "quantity_unit": "MT",
            "target_market": "China",
            "delivery_location": "Shanghai, China",
        }
        body.update(overrides)
        return {k: v for k, v in body.items() if v is not None}

    def legacy_requirement(self, **overrides):
        """A row stored before the cutover: no product type code."""
        values = {
            "buyer_organisation_name": "Legacy Buyer",
            "target_market": "China",
            "product_category": ProductCategory.AGRICULTURE_AND_FOOD,
            "product_specifications": "Cumin seeds; whole",
            "quantity_value": Decimal("20.00"),
            "quantity_unit": "MT",
            "delivery_location": "Shanghai, China",
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        requirement = BuyerRequirement.objects.create(**values)
        self.assertEqual(requirement.product_type_code, "")
        return requirement


class RequirementProductTypeFieldTests(RequirementProductTypeBase):
    def test_create_accepts_each_active_code(self):
        for code in ("CUMIN_SEEDS", "BLACK_PEPPER"):
            with self.subTest(code=code):
                response = self.client.post(
                    REQUIREMENTS, self.payload(product_type_code=code), format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.json()["product_type_code"], code)

    def test_create_rejects_missing_blank_or_unknown_code(self):
        for label, value in (
            ("missing", None),
            ("blank", ""),
            ("whitespace", "  "),
            ("unknown", "TURMERIC"),
        ):
            with self.subTest(label):
                response = self.client.post(
                    REQUIREMENTS, self.payload(product_type_code=value), format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("product_type_code", response.json()["field_errors"])
        self.assertFalse(BuyerRequirement.objects.exists())

    def test_full_update_requires_and_partial_update_validates_the_code(self):
        created = self.client.post(REQUIREMENTS, self.payload(), format="json").json()
        url = f"{REQUIREMENTS}{created['id']}/"

        put = self.client.put(
            url,
            self.payload(product_type_code=None, version=created["version"]),
            format="json",
        )
        self.assertEqual(put.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("product_type_code", put.json()["field_errors"])

        for value in ("", "TURMERIC"):
            with self.subTest(value=value):
                patch = self.client.patch(
                    url,
                    {"product_type_code": value, "version": created["version"]},
                    format="json",
                )
                self.assertEqual(patch.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("product_type_code", patch.json()["field_errors"])

        patch = self.client.patch(
            url,
            {"product_type_code": "BLACK_PEPPER", "version": created["version"]},
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK, patch.json())
        self.assertEqual(patch.json()["product_type_code"], "BLACK_PEPPER")

    def test_filter_by_product_type_code(self):
        cumin = self.client.post(REQUIREMENTS, self.payload(), format="json").json()
        self.client.post(
            REQUIREMENTS, self.payload(product_type_code="BLACK_PEPPER"), format="json"
        )
        response = self.client.get(f"{REQUIREMENTS}?product_type_code=cumin_seeds")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([r["id"] for r in response.json()["results"]], [cumin["id"]])

        response = self.client.get(f"{REQUIREMENTS}?product_type_code=PEPPER")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("product_type_code", response.json()["field_errors"])


class RequirementProductTypeReadyGateTests(RequirementProductTypeBase):
    def test_legacy_blank_code_blocks_mark_ready_and_is_reported(self):
        legacy = self.legacy_requirement()

        detail = self.client.get(f"{REQUIREMENTS}{legacy.pk}/").json()
        self.assertIn(PRODUCT_TYPE_REQUIRED_REASON, detail["blocking_reasons"])
        self.assertEqual(detail["completeness_status"], "Incomplete")

        response = self.client.post(
            f"{REQUIREMENTS}{legacy.pk}/mark-ready/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        errors = response.json()["field_errors"]
        self.assertEqual(errors["product_type_code"], [PRODUCT_TYPE_REQUIRED_REASON])
        self.assertIn(PRODUCT_TYPE_REQUIRED_REASON, errors["blocking_reasons"])
        legacy.refresh_from_db()
        self.assertEqual(legacy.requirement_status, RequirementStatus.DRAFT)

    def test_mark_ready_passes_once_the_code_is_set(self):
        legacy = self.legacy_requirement()
        patch = self.client.patch(
            f"{REQUIREMENTS}{legacy.pk}/",
            {"product_type_code": "CUMIN_SEEDS", "version": legacy.version},
            format="json",
        )
        self.assertEqual(patch.status_code, status.HTTP_200_OK, patch.json())
        self.assertNotIn(PRODUCT_TYPE_REQUIRED_REASON, patch.json()["blocking_reasons"])

        response = self.client.post(
            f"{REQUIREMENTS}{legacy.pk}/mark-ready/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        ready = response.json()["requirement"]
        self.assertEqual(ready["requirement_status"], "ready_for_matching")
        self.assertTrue(ready["matching_ready"])

    def test_patch_of_a_legacy_ready_requirement_must_supply_the_code(self):
        legacy = self.legacy_requirement(
            requirement_status=RequirementStatus.READY_FOR_MATCHING
        )
        detail = self.client.get(f"{REQUIREMENTS}{legacy.pk}/").json()
        self.assertFalse(detail["matching_ready"])
        self.assertIn(PRODUCT_TYPE_REQUIRED_REASON, detail["blocking_reasons"])

        response = self.client.patch(
            f"{REQUIREMENTS}{legacy.pk}/",
            {"requirement_notes": "Edited", "version": legacy.version},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("product_type_code", response.json()["field_errors"])

        response = self.client.patch(
            f"{REQUIREMENTS}{legacy.pk}/",
            {
                "requirement_notes": "Edited",
                "product_type_code": "BLACK_PEPPER",
                "version": legacy.version,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        # Changing the product type returns the requirement to Draft (ISSUE-008).
        self.assertEqual(response.json()["requirement_status"], "draft")
        self.assertEqual(response.json()["blocking_reasons"], [])

    def test_draft_without_code_from_before_the_cutover_can_still_be_edited(self):
        legacy = self.legacy_requirement()
        response = self.client.patch(
            f"{REQUIREMENTS}{legacy.pk}/",
            {"requirement_notes": "Draft note", "version": legacy.version},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.assertEqual(response.json()["product_type_code"], "")
