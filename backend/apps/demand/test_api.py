"""
Buyer requirement API: per-role access matrix (NEW-10), status transitions (ISSUE-007),
version handling (NEW-26) and audit atomicity (ISSUE-006).

All users and records are synthetic.
"""

from decimal import Decimal
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, ProductCategory, RequirementStatus

REQUIREMENTS = "/api/v1/requirements/"


class DemandApiBase(TestCase):
    def setUp(self):
        self.users = {
            role: User.objects.create_user(
                email=f"dm-{role}@example.test",
                password="Synthetic-Pass-8!",
                role=role,
                is_verified=True,
            )
            for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        }
        self.analyst = self.users[Role.COMMERCIAL_ANALYST]

    def client_as(self, user=None):
        client = APIClient()
        if user is not None:
            client.force_login(user)
        return client

    def make_requirement(self, requirement_status=RequirementStatus.DRAFT, **overrides):
        values = {
            "buyer_organisation_name": "Synthetic China Buyer",
            "target_market": "China",
            "product_category": ProductCategory.AGRICULTURE_AND_FOOD,
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "Valve; stainless steel; 40 mm",
            "quantity_value": Decimal("100.00"),
            "quantity_unit": "PIECES",
            "delivery_location": "Shanghai, China",
            "requirement_status": requirement_status,
            "owner": self.analyst,
            "created_by": self.analyst,
        }
        values.update(overrides)
        return BuyerRequirement.objects.create(**values)

    def create_payload(self):
        return {
            "buyer_organisation_name": "Synthetic buyer",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "40 mm valve",
            "quantity_value": "100.00",
            "quantity_unit": "PIECES",
            "delivery_location": "Shanghai, China",
        }


class DemandAccessMatrixTests(DemandApiBase):
    """NEW-10: allowed and denied paths for every requirement endpoint, per role (policy.py, UNAPPROVED D-09)."""

    def cases(self):
        everyone = {Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER}
        analyst_only = {Role.COMMERCIAL_ANALYST}
        return [
            ("list", "get", lambda: REQUIREMENTS, None, everyone),
            (
                "retrieve",
                "get",
                lambda: f"{REQUIREMENTS}{self.make_requirement().pk}/",
                None,
                everyone,
            ),
            ("create", "post", lambda: REQUIREMENTS, self.create_payload, analyst_only),
            (
                "update",
                "patch",
                lambda: f"{REQUIREMENTS}{self.make_requirement().pk}/",
                lambda: {"requirement_notes": "edit"},
                analyst_only,
            ),
            (
                "mark-ready",
                "post",
                lambda: f"{REQUIREMENTS}{self.make_requirement().pk}/mark-ready/",
                dict,
                analyst_only,
            ),
            (
                "close",
                "post",
                lambda: (
                    f"{REQUIREMENTS}{self.make_requirement(RequirementStatus.READY_FOR_MATCHING).pk}/close/"
                ),
                dict,
                analyst_only,
            ),
        ]

    def call(self, client, method, url, payload):
        return getattr(client, method)(
            url, payload() if payload else None, format="json"
        )

    def test_anonymous_gets_401_everywhere(self):
        for name, method, url, payload, _ in self.cases():
            with self.subTest(endpoint=name):
                response = self.call(self.client_as(None), method, url(), payload)
                self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_each_role_allowed_or_denied(self):
        for name, method, url, payload, allowed in self.cases():
            for role, user in self.users.items():
                with self.subTest(endpoint=name, role=role):
                    response = self.call(self.client_as(user), method, url(), payload)
                    if role in allowed:
                        self.assertLess(response.status_code, 300, response.content)
                    else:
                        self.assertEqual(
                            response.status_code,
                            status.HTTP_403_FORBIDDEN,
                            response.content,
                        )


class RequirementTransitionTests(DemandApiBase):
    """ISSUE-007 / v2.2 §8.2: status changes only through mark-ready and close; Closed is final."""

    def post(self, requirement, action):
        return self.client_as(self.analyst).post(
            f"{REQUIREMENTS}{requirement.pk}/{action}/", {}, format="json"
        )

    def test_allowed_path_is_audited_with_status_diff(self):
        requirement = self.make_requirement()
        self.assertEqual(
            self.post(requirement, "mark-ready").status_code, status.HTTP_200_OK
        )
        self.assertEqual(
            self.post(requirement, "close").status_code, status.HTTP_200_OK
        )
        requirement.refresh_from_db()
        self.assertEqual(
            (requirement.requirement_status, requirement.version),
            (RequirementStatus.CLOSED, 3),
        )
        ready = AuditEvent.objects.get(
            object_id=str(requirement.pk), action="mark_ready"
        )
        closed = AuditEvent.objects.get(object_id=str(requirement.pk), action="close")
        self.assertEqual(
            ready.changes["requirement_status"],
            {"before": "draft", "after": "ready_for_matching"},
        )
        self.assertEqual(
            closed.changes["requirement_status"],
            {"before": "ready_for_matching", "after": "closed"},
        )

    def test_disallowed_transitions_return_400_and_change_nothing(self):
        cases = [
            (RequirementStatus.DRAFT, "close"),
            (RequirementStatus.READY_FOR_MATCHING, "mark-ready"),
            (RequirementStatus.CLOSED, "mark-ready"),
            (RequirementStatus.CLOSED, "close"),
        ]
        for start, action in cases:
            with self.subTest(start=start, action=action):
                requirement = self.make_requirement(start)
                response = self.post(requirement, action)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "invalid_transition")
                requirement.refresh_from_db()
                self.assertEqual(
                    (requirement.requirement_status, requirement.version), (start, 1)
                )

    def test_status_cannot_change_by_patch(self):
        client = self.client_as(self.analyst)
        for start, target in (
            (RequirementStatus.CLOSED, "draft"),
            (RequirementStatus.CLOSED, "ready_for_matching"),
            (RequirementStatus.DRAFT, "closed"),
            (RequirementStatus.READY_FOR_MATCHING, "Draft"),
        ):
            with self.subTest(start=start, target=target):
                requirement = self.make_requirement(start)
                response = client.patch(
                    f"{REQUIREMENTS}{requirement.pk}/",
                    {"requirement_status": target},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "invalid_transition")
                requirement.refresh_from_db()
                self.assertEqual(requirement.requirement_status, start)

    def test_full_form_save_with_unchanged_status_is_accepted(self):
        requirement = self.make_requirement()
        response = self.client_as(self.analyst).patch(
            f"{REQUIREMENTS}{requirement.pk}/",
            {"requirement_status": "Draft", "requirement_notes": "Updated notes"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        requirement.refresh_from_db()
        self.assertEqual(
            (requirement.requirement_status, requirement.requirement_notes),
            ("draft", "Updated notes"),
        )

    def test_cannot_create_closed(self):
        payload = {**self.create_payload(), "requirement_status": "closed"}
        response = self.client_as(self.analyst).post(
            REQUIREMENTS, payload, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()["code"], "invalid_transition")


class RequirementVersionTests(DemandApiBase):
    """NEW-26 alignment: validated integer comparison; stale edits get 409."""

    def test_stale_and_decimal_versions(self):
        requirement = self.make_requirement()
        client = self.client_as(self.analyst)
        url = f"{REQUIREMENTS}{requirement.pk}/"
        self.assertEqual(
            client.patch(
                url, {"requirement_notes": "a", "version": "1.0"}, format="json"
            ).status_code,
            200,
        )
        stale = client.patch(
            url, {"requirement_notes": "b", "version": 1}, format="json"
        )
        self.assertEqual(stale.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            client.patch(
                url, {"requirement_notes": "c", "version": "abc"}, format="json"
            ).status_code,
            400,
        )
        requirement.refresh_from_db()
        self.assertEqual((requirement.requirement_notes, requirement.version), ("a", 2))


class RequirementAuditAtomicityTests(DemandApiBase):
    """ISSUE-006: a failed audit insert rolls the requirement change back."""

    def test_create_update_and_transition_roll_back(self):
        client = self.client_as(self.analyst)
        requirement = self.make_requirement()
        with patch.object(
            AuditEvent.objects,
            "create",
            side_effect=DatabaseError("synthetic audit failure"),
        ):
            created = client.post(REQUIREMENTS, self.create_payload(), format="json")
            updated = client.patch(
                f"{REQUIREMENTS}{requirement.pk}/",
                {"requirement_notes": "lost"},
                format="json",
            )
            ready = client.post(
                f"{REQUIREMENTS}{requirement.pk}/mark-ready/", {}, format="json"
            )
        for response in (created, updated, ready):
            self.assertEqual(
                response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        self.assertEqual(BuyerRequirement.objects.count(), 1)
        requirement.refresh_from_db()
        self.assertEqual(
            (
                requirement.requirement_notes,
                requirement.requirement_status,
                requirement.version,
            ),
            ("", "draft", 1),
        )
