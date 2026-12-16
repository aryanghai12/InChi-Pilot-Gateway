"""
M5 Buyer Requirement API tests (PR #109 review: #104 product specifications, #87 diffs).

All users and records are synthetic.
"""

from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, ProductCategory, RequirementStatus

REQUIREMENTS = "/api/v1/requirements/"


class BuyerRequirementSpecificationTests(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="analyst-m5@example.test", password="Synthetic-Pass-3!", role=Role.COMMERCIAL_ANALYST, is_verified=True
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)

    def make_requirement(self, **overrides):
        values = {
            "buyer_organisation_name": "Synthetic China Buyer",
            "target_market": "China",
            "product_category": ProductCategory.ENGINEERING_GOODS,
            "product_specifications": "Valve; stainless steel; 40 mm",
            "quantity_value": Decimal("100.00"),
            "quantity_unit": "PIECES",
            "delivery_location": "Shanghai, China",
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        return BuyerRequirement.objects.create(**values)

    def test_model_readiness_gate_requires_specifications(self):
        for blank in ("", "   "):
            with self.subTest(value=repr(blank)):
                requirement = self.make_requirement(product_specifications=blank)
                is_ready, reasons = requirement.evaluate_readiness()
                self.assertFalse(is_ready)
                self.assertIn("Product specifications are required for matching readiness.", reasons)

    def test_mark_ready_blocked_without_specifications(self):
        requirement = self.make_requirement(product_specifications="")
        response = self.client.post(f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Product specifications", str(response.json()))
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.DRAFT)

    def test_status_patch_with_blank_specifications_is_rejected(self):
        # ISSUE-007: a status change by PATCH is rejected outright (use mark-ready/), so the
        # blank-specification gate can never be bypassed this way.
        requirement = self.make_requirement()
        response = self.client.patch(
            f"{REQUIREMENTS}{requirement.pk}/",
            {"requirement_status": "ready_for_matching", "product_specifications": "  "},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()["code"], "invalid_transition")
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.DRAFT)

    def test_mark_ready_succeeds_with_specifications(self):
        requirement = self.make_requirement()
        response = self.client.post(f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def test_mark_ready_requires_assurance_for_mandatory_evidence(self):
        requirement = self.make_requirement(
            required_evidence=[{"evidence_type": "ORGANIC_CERTIFICATE", "classification": "mandatory"}],
        )

        response = self.client.post(f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("accepted assurance level", str(response.json()))
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.DRAFT)

    def test_mark_ready_does_not_require_assurance_for_preferred_evidence(self):
        requirement = self.make_requirement(
            required_evidence=[{"evidence_type": "ORGANIC_CERTIFICATE", "classification": "preferred"}],
        )

        response = self.client.post(f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def test_update_audit_records_field_diff(self):
        requirement = self.make_requirement()
        response = self.client.patch(
            f"{REQUIREMENTS}{requirement.pk}/",
            {"product_specifications": "Valve; brass; 50 mm", "price_unit": "METRIC_TONNE"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertEqual(response.json()["price_unit"], "METRIC_TONNE")
        event = AuditEvent.objects.get(action="update", object_id=str(requirement.pk))
        self.assertEqual(
            event.changes["product_specifications"],
            {"before": "Valve; stainless steel; 40 mm", "after": "Valve; brass; 50 mm"},
        )
