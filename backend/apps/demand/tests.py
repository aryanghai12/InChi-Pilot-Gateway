"""
M5 Buyer Requirement API tests (PR #109 review: #104 product specifications, #87 diffs) and
the BNCS configuration v1.3 Ready-gate conditions C3 and C4 (NEW-33).

All users and records are synthetic.
"""

from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand import services
from apps.demand.models import BuyerRequirement, ProductCategory, RequirementStatus
from apps.registry.models import ProductTypeCode

REQUIREMENTS = "/api/v1/requirements/"


class BuyerRequirementSpecificationTests(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="analyst-m5@example.test",
            password="Synthetic-Pass-3!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)

    def make_requirement(self, **overrides):
        values = {
            "buyer_organisation_name": "Synthetic China Buyer",
            "target_market": "China",
            "product_category": ProductCategory.AGRICULTURE_AND_FOOD,
            "product_type_code": ProductTypeCode.CUMIN_SEEDS,
            "product_specifications": "Valve; stainless steel; 40 mm",
            "quantity_value": Decimal("100.00"),
            "quantity_unit": "PIECES",
            "delivery_location": "Shanghai, China",
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        return BuyerRequirement.objects.create(**values)

    def test_requirement_accepts_bncs_product_type_codes(self):
        self.assertEqual(
            set(dict(ProductTypeCode.choices)),
            {"CUMIN_SEEDS", "BLACK_PEPPER"},
        )
        for product_type_code in ProductTypeCode.values:
            with self.subTest(product_type_code=product_type_code):
                requirement = self.make_requirement(product_type_code=product_type_code)
                self.assertEqual(requirement.product_type_code, product_type_code)

    def test_database_rejects_unapproved_requirement_product_type_code(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_requirement(product_type_code="TURMERIC")

    def test_model_readiness_gate_requires_specifications(self):
        for blank in ("", "   "):
            with self.subTest(value=repr(blank)):
                requirement = self.make_requirement(product_specifications=blank)
                is_ready, reasons = requirement.evaluate_readiness()
                self.assertFalse(is_ready)
                self.assertIn(
                    "Product specifications are required for matching readiness.",
                    reasons,
                )

    def test_mark_ready_blocked_without_specifications(self):
        requirement = self.make_requirement(product_specifications="")
        response = self.client.post(
            f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json"
        )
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
            {
                "requirement_status": "ready_for_matching",
                "product_specifications": "  ",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()["code"], "invalid_transition")
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.DRAFT)

    def test_mark_ready_succeeds_with_specifications(self):
        requirement = self.make_requirement()
        response = self.client.post(
            f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def test_update_audit_records_field_diff(self):
        requirement = self.make_requirement()
        response = self.client.patch(
            f"{REQUIREMENTS}{requirement.pk}/",
            {
                "product_specifications": "Valve; brass; 50 mm",
                "price_unit": "METRIC_TONNE",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assertEqual(response.json()["price_unit"], "METRIC_TONNE")
        event = AuditEvent.objects.get(action="update", object_id=str(requirement.pk))
        self.assertEqual(
            event.changes["product_specifications"],
            {"before": "Valve; stainless steel; 40 mm", "after": "Valve; brass; 50 mm"},
        )


# ---------------------------------------------------------------------------------------
# NEW-33: BNCS configuration v1.3 (14 Dec 2026) conditions on the Ready-for-Matching gate.
# NEW-34 / APR-15 (23 Dec 2026): a mandatory entry states both "verification" and an explicit
# boolean "declaration_permitted"; the flag never replaces the level.

# APR-16 (BNCS, 23 Dec 2026): the approved inactive-category reason, word for word.
APPROVED_INACTIVE_CATEGORY_REASON = (
    "Category is not active for the MVP demonstration (Phase 2)."
)

PRESENCE = {
    "document_name": "Phytosanitary certificate",
    "is_mandatory": True,
    "verification": "presence",
    "declaration_permitted": False,
}
SOURCE_CHECK = {
    "evidence_type": "FSSAI_LICENCE",
    "classification": "mandatory",
    "verification": "Source-Check",
    "declaration_permitted": False,
}
DECLARATION = {
    "document_name": "Origin declaration",
    "is_mandatory": True,
    "verification": "presence",
    "declaration_permitted": True,
}
PREFERRED_NO_LEVEL = {"document_name": "Organic certificate", "is_mandatory": False}

INVALID_MANDATORY_EVIDENCE = {
    "missing assurance level": [
        {"document_name": "Phytosanitary certificate", "is_mandatory": True}
    ],
    # APR-15: the declaration flag never replaces the assurance level.
    "declaration true without verification": [
        {
            "document_name": "Origin declaration",
            "is_mandatory": True,
            "declaration_permitted": True,
        }
    ],
    "declaration false without verification": [
        {"evidence_type": "LAB_REPORT", "declaration_permitted": False}
    ],
    # APR-15: declaration_permitted must be stated explicitly as true or false.
    "presence without declaration_permitted": [
        {"document_name": "Lab report", "verification": "presence"}
    ],
    "presence with null declaration_permitted": [
        {
            "document_name": "Lab report",
            "verification": "presence",
            "declaration_permitted": None,
        }
    ],
    "presence with declaration_permitted 'yes'": [
        {
            "document_name": "Lab report",
            "verification": "presence",
            "declaration_permitted": "yes",
        }
    ],
    "presence with declaration_permitted 1": [
        {
            "document_name": "Lab report",
            "verification": "presence",
            "declaration_permitted": 1,
        }
    ],
    "null verification": [{"evidence_type": "LAB_REPORT", "verification": None}],
    "unrecognised verification": [
        {"document_name": "Lab report", "verification": "audited"}
    ],
    "declaration not true": [
        {"document_name": "Lab report", "declaration_permitted": "yes"}
    ],
    "plain string item": ["Phytosanitary certificate"],
    "source check plus declaration": [
        {
            "document_name": "Lab report",
            "verification": "source_check",
            "declaration_permitted": True,
        }
    ],
    "no evidence type": [{"verification": "presence"}],
    "contradictory classification": [
        {
            "document_name": "Lab report",
            "classification": "mandatory",
            "is_mandatory": False,
        }
    ],
    "not a list": {"document_name": "Lab report", "verification": "presence"},
}


class ReadyGateV13Base(TestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="analyst-new33@example.test",
            password="Synthetic-Pass-33!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.client = APIClient()
        self.client.force_login(self.analyst)

    def make_requirement(self, requirement_status=RequirementStatus.DRAFT, **overrides):
        values = {
            "buyer_organisation_name": "Synthetic Spice Buyer",
            "target_market": "China",
            "product_category": ProductCategory.AGRICULTURE_AND_FOOD,
            "product_type_code": ProductTypeCode.CUMIN_SEEDS,
            "product_specifications": "Cumin seeds; whole; machine cleaned",
            "quantity_value": Decimal("20.00"),
            "quantity_unit": "MT",
            "delivery_location": "Shanghai, China",
            "requirement_status": requirement_status,
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        return BuyerRequirement.objects.create(**values)

    def mark_ready(self, requirement):
        return self.client.post(
            f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json"
        )

    def assert_unchanged(self, requirement, expected_status=RequirementStatus.DRAFT):
        requirement.refresh_from_db()
        self.assertEqual(
            (requirement.requirement_status, requirement.version), (expected_status, 1)
        )

    def create_payload(self, **overrides):
        payload = {
            "buyer_organisation_name": "Synthetic Spice Buyer",
            "product_category": "Agriculture and Food",
            "product_type_code": "BLACK_PEPPER",
            "product_specifications": "Black pepper; 550 g/l",
            "quantity_value": "10.00",
            "quantity_unit": "MT",
            "target_market": "China",
            "delivery_location": "Qingdao, China",
            "requirement_status": "ready_for_matching",
        }
        payload.update(overrides)
        return payload


class MarkReadyEvidenceAssuranceTests(ReadyGateV13Base):
    """v1.3-C3 / CFG-01: no mandatory evidence criterion without an assurance level reaches Ready."""

    def test_mandatory_evidence_without_valid_assurance_level_is_blocked(self):
        for case, evidence in INVALID_MANDATORY_EVIDENCE.items():
            with self.subTest(case=case):
                requirement = self.make_requirement(required_evidence=evidence)
                response = self.mark_ready(requirement)
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST, response.content
                )
                body = response.json()
                self.assertEqual(body["code"], "validation_error")
                self.assertTrue(body["field_errors"]["required_evidence"])
                self.assertTrue(body["field_errors"]["blocking_reasons"])
                self.assert_unchanged(requirement)
                self.assertFalse(
                    AuditEvent.objects.filter(
                        object_id=str(requirement.pk),
                        action="mark_ready",
                        outcome="success",
                    ).exists()
                )

    def test_valid_assurance_levels_and_empty_evidence_pass(self):
        # APR-15 valid combinations: presence + false, presence + true, source_check + false.
        cases = {
            "presence, declaration not permitted": [PRESENCE],
            "source check (normalised spelling), declaration not permitted": [
                SOURCE_CHECK
            ],
            "presence, declaration permitted": [DECLARATION],
            "mixed with a preferred entry that has no level": [
                PRESENCE,
                DECLARATION,
                PREFERRED_NO_LEVEL,
            ],
            "no evidence criteria": [],
        }
        for case, evidence in cases.items():
            with self.subTest(case=case):
                requirement = self.make_requirement(required_evidence=evidence)
                response = self.mark_ready(requirement)
                self.assertEqual(
                    response.status_code, status.HTTP_200_OK, response.content
                )
                requirement.refresh_from_db()
                self.assertEqual(
                    (requirement.requirement_status, requirement.version),
                    ("ready_for_matching", 2),
                )

    def test_malformed_preferred_entry_is_still_blocked(self):
        requirement = self.make_requirement(
            required_evidence=[
                {
                    "document_name": "Lab report",
                    "is_mandatory": False,
                    "verification": "source_check",
                    "declaration_permitted": True,
                },
            ]
        )
        self.assertEqual(
            self.mark_ready(requirement).status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assert_unchanged(requirement)

    def test_no_default_level_is_written_back(self):
        evidence = [
            {"document_name": "Phytosanitary certificate", "is_mandatory": True}
        ]
        requirement = self.make_requirement(required_evidence=evidence)
        self.mark_ready(requirement)
        requirement.refresh_from_db()
        self.assertEqual(requirement.required_evidence, evidence)


class MarkReadyInactiveCategoryTests(ReadyGateV13Base):
    """v1.3-C4 / CFG-04: only AGRICULTURE_FOOD reaches Ready; a block is recorded with its reason."""

    def test_inactive_category_is_blocked_and_the_denial_is_audited(self):
        for category in (
            ProductCategory.CHEMICALS,
            ProductCategory.TEXTILES,
            ProductCategory.ENGINEERING_GOODS,
        ):
            with self.subTest(category=category):
                requirement = self.make_requirement(product_category=category)
                response = self.mark_ready(requirement)
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST, response.content
                )
                body = response.json()
                self.assertEqual(body["code"], "validation_error")
                self.assertEqual(
                    body["field_errors"]["product_category"],
                    [APPROVED_INACTIVE_CATEGORY_REASON],
                )
                self.assertIn(
                    APPROVED_INACTIVE_CATEGORY_REASON,
                    body["field_errors"]["blocking_reasons"],
                )
                self.assert_unchanged(requirement)

                # The denied event survives the rolled-back transition.
                event = AuditEvent.objects.get(
                    object_id=str(requirement.pk), action="mark_ready"
                )
                self.assertEqual(
                    (event.outcome, event.object_type), ("denied", "buyerrequirement")
                )
                # APR-16 text as the reason; the category itself is kept in the changes.
                self.assertEqual(event.reason, APPROVED_INACTIVE_CATEGORY_REASON)
                self.assertEqual(event.actor, self.analyst)
                self.assertEqual(event.changes["product_category"], category)

    def test_closed_or_ready_inactive_requirement_gets_invalid_transition_without_block_audit(
        self,
    ):
        for start in (RequirementStatus.CLOSED, RequirementStatus.READY_FOR_MATCHING):
            with self.subTest(start=start):
                requirement = self.make_requirement(
                    start, product_category=ProductCategory.CHEMICALS
                )
                response = self.mark_ready(requirement)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "invalid_transition")
                self.assert_unchanged(requirement, start)
                self.assertFalse(
                    AuditEvent.objects.filter(object_id=str(requirement.pk)).exists()
                )

    def test_evidence_only_block_writes_no_audit_event(self):
        requirement = self.make_requirement(
            required_evidence=["Phytosanitary certificate"]
        )
        self.assertEqual(
            self.mark_ready(requirement).status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertFalse(
            AuditEvent.objects.filter(object_id=str(requirement.pk)).exists()
        )

    def test_active_category_passes(self):
        requirement = self.make_requirement()
        self.assertEqual(self.mark_ready(requirement).status_code, status.HTTP_200_OK)
        event = AuditEvent.objects.get(
            object_id=str(requirement.pk), action="mark_ready"
        )
        self.assertEqual(event.outcome, "success")

    def test_blocking_reasons_on_read_include_the_v13_conditions(self):
        requirement = self.make_requirement(
            product_category=ProductCategory.TEXTILES,
            required_evidence=[{"document_name": "Lab report"}],
        )
        data = self.client.get(f"{REQUIREMENTS}{requirement.pk}/").json()
        self.assertEqual(data["completeness_status"], "Incomplete")
        reasons = " ".join(data["blocking_reasons"])
        self.assertIn(APPROVED_INACTIVE_CATEGORY_REASON, reasons)
        self.assertIn("assurance level", reasons)


class SerializerReadyPathTests(ReadyGateV13Base):
    """NEW-33: creating as Ready or PATCHing a Ready requirement cannot bypass C3 or C4."""

    def test_create_as_ready_enforces_c3_and_c4(self):
        cases = {
            "inactive category": (
                {"product_category": "Chemicals"},
                "product_category",
            ),
            "missing assurance level": (
                {
                    "required_evidence": [
                        {"document_name": "Lab report", "is_mandatory": True}
                    ]
                },
                "required_evidence",
            ),
        }
        for case, (overrides, field) in cases.items():
            with self.subTest(case=case):
                response = self.client.post(
                    REQUIREMENTS, self.create_payload(**overrides), format="json"
                )
                self.assertEqual(
                    response.status_code, status.HTTP_400_BAD_REQUEST, response.content
                )
                self.assertIn(field, response.json()["field_errors"])
        self.assertEqual(BuyerRequirement.objects.count(), 0)
        self.assertFalse(
            AuditEvent.objects.filter(object_type="buyerrequirement").exists()
        )

    def test_create_as_ready_in_active_category_with_levels_succeeds(self):
        response = self.client.post(
            REQUIREMENTS,
            self.create_payload(required_evidence=[PRESENCE, DECLARATION]),
            format="json",
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        self.assertEqual(response.json()["requirement_status"], "ready_for_matching")

    def test_draft_in_inactive_category_can_still_be_saved(self):
        payload = self.create_payload(
            product_category="Textiles",
            requirement_status="draft",
            required_evidence=["Lab report"],
        )
        response = self.client.post(REQUIREMENTS, payload, format="json")
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        self.assertEqual(response.json()["requirement_status"], "draft")

    def test_gate_breaking_patch_of_ready_requirement_returns_to_draft_while_note_keeps_ready(
        self,
    ):
        for case, payload, field in (
            (
                "inactive category",
                {"product_category": "Chemicals"},
                "product_category",
            ),
            (
                "evidence without level",
                {"required_evidence": [{"document_name": "Lab report"}]},
                "required_evidence",
            ),
        ):
            with self.subTest(case=case):
                requirement = self.make_requirement(
                    RequirementStatus.READY_FOR_MATCHING, required_evidence=[PRESENCE]
                )
                url = f"{REQUIREMENTS}{requirement.pk}/"
                response = self.client.patch(url, payload, format="json")
                self.assertEqual(
                    response.status_code, status.HTTP_200_OK, response.content
                )
                self.assertEqual(response.json()["requirement_status"], "draft")
                self.assertFalse(response.json()["matching_ready"])
                self.assertEqual(response.json()["completeness_status"], "Incomplete")
                requirement.refresh_from_db()
                self.assertEqual(
                    (requirement.requirement_status, requirement.version),
                    (RequirementStatus.DRAFT, 2),
                )
                re_ready = self.mark_ready(requirement)
                self.assertEqual(re_ready.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, re_ready.json()["field_errors"])

        still_ready = self.make_requirement(
            RequirementStatus.READY_FOR_MATCHING, required_evidence=[PRESENCE]
        )
        ok = self.client.patch(
            f"{REQUIREMENTS}{still_ready.pk}/",
            {"requirement_notes": "Buyer confirmed sample size"},
            format="json",
        )
        self.assertEqual(ok.status_code, status.HTTP_200_OK, ok.content)
        self.assertEqual(ok.json()["requirement_status"], "ready_for_matching")


class ReadyGateAlignmentTests(SimpleTestCase):
    """The demand gate and the match-run precondition use the same active-category reading."""

    def test_tokens_match_the_matching_contract_mirror(self):
        from apps.matching.schemas.matching_request import ACTIVE_CATEGORY_TOKENS

        self.assertEqual(services.ACTIVE_CATEGORY_TOKENS, ACTIVE_CATEGORY_TOKENS)

    def test_every_category_spelling_agrees_with_the_matching_service(self):
        from apps.matching.services.matching_service import category_is_active

        spellings = [c.value for c in ProductCategory] + [
            "AGRICULTURE_FOOD",
            "Agriculture & Food",
            "agri-food",
            "",
            None,
            "Agriculture",
        ]
        for spelling in spellings:
            with self.subTest(spelling=spelling):
                self.assertEqual(
                    services.category_is_active(spelling), category_is_active(spelling)
                )
        self.assertEqual(
            [c.value for c in ProductCategory if services.category_is_active(c.value)],
            ["Agriculture and Food"],
        )
