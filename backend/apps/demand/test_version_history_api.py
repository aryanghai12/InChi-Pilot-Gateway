"""Version history and Ready -> Draft through the API (ISSUE-008, ISSUE-042, M5-AC3)."""

import threading
from unittest import skipUnless
from unittest.mock import patch

from django.db import DatabaseError, connection
from django.test import TransactionTestCase
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, BuyerRequirementVersion
from apps.demand.test_api import REQUIREMENTS, DemandApiBase

# A new value for every field the API can edit. test_every_editable_field_is_covered fails
# when a field is added to the API and not here.
MATERIAL_EDITS = {
    "buyer_organisation_name": "Other synthetic buyer",
    "buyer_reference": "REF-2",
    "requirement_title": "Other title",
    "target_market": "CN",
    "product_category": "AGRICULTURE_FOOD",
    "product_type_code": "BLACK_PEPPER",
    "product_specifications": "Other specification",
    "quantity_value": "7.00",
    "quantity_unit": "KILOGRAM",
    "order_frequency": "monthly",
    "target_price_min": "1.00",
    "target_price_max": "9.00",
    "currency_code": "CNY",
    "price_basis": "CIF",
    "price_unit": "KILOGRAM",
    "delivery_location": "Ningbo",
    "delivery_window_start": "2027-01-01",
    "delivery_window_end": "2027-02-01",
    "required_lead_time_value": 9,
    "required_lead_time_unit": "WEEKS",
    "mandatory_criteria": [{"criterion_id": "C1", "value": 1}],
    "preferred_criteria": [{"criterion_id": "P1"}],
    "required_evidence": [
        {
            "evidence_type": "TEST",
            "verification": "source_check",
            "declaration_permitted": False,
        }
    ],
    "priority_weights": {"synthetic": 1},
    "buyer_preferences": {"language": "zh"},
}
NOT_EDITS = {
    "product_category_id",  # another name for product_category
    "requirement_status",  # changed only by mark-ready/ and close/
    "version",
    "owner",
    "requirement_notes",
}


class VersionHistoryApiTests(DemandApiBase):
    def setUp(self):
        super().setUp()
        self.client = self.client_as(self.analyst)

    def ready(self, **payload):
        created = self.client.post(
            REQUIREMENTS,
            {
                **self.create_payload(),
                "requirement_status": "Ready",
                "target_market": "China",
                **payload,
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.content)
        return created.json()

    def patch(self, requirement, payload):
        response = self.client.patch(
            f"{REQUIREMENTS}{requirement['id']}/", payload, format="json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def statuses(self, requirement):
        rows = BuyerRequirementVersion.objects.filter(requirement=requirement["id"])
        return [(row.version, row.content["requirement_status"]) for row in rows]

    def test_every_change_is_kept_and_the_ready_version_survives(self):
        draft = self.client.post(
            REQUIREMENTS, self.create_payload(), format="json"
        ).json()
        url = f"{REQUIREMENTS}{draft['id']}/"
        self.client.post(f"{url}mark-ready/")
        self.patch(draft, {"quantity_value": "250.00"})
        self.client.post(f"{url}mark-ready/")
        self.client.post(f"{url}close/")

        self.assertEqual(
            self.statuses(draft),
            [
                (1, "draft"),
                (2, "ready_for_matching"),
                (3, "draft"),
                (4, "ready_for_matching"),
                (5, "closed"),
            ],
        )
        quantities = [
            row.content["quantity_value"]
            for row in BuyerRequirementVersion.objects.filter(requirement=draft["id"])
        ]
        self.assertEqual(quantities, ["100.00", "100.00", "250.00", "250.00", "250.00"])

    def test_every_editable_field_is_covered(self):
        from apps.demand.serializers import BuyerRequirementSerializer

        editable = {
            name
            for name, field in BuyerRequirementSerializer().fields.items()
            if not field.read_only
        }
        self.assertEqual(editable, set(MATERIAL_EDITS) | NOT_EDITS)

    def test_each_material_edit_returns_to_draft_and_is_audited(self):
        for field, value in MATERIAL_EDITS.items():
            with self.subTest(field=field):
                requirement = self.ready()
                edited = self.patch(requirement, {field: value})
                self.assertEqual(
                    (
                        edited["requirement_status"],
                        edited["matching_ready"],
                        edited["version"],
                    ),
                    ("draft", False, 2),
                )
                self.assertEqual(
                    self.statuses(requirement),
                    [(1, "ready_for_matching"), (2, "draft")],
                )
                event = AuditEvent.objects.get(
                    object_id=requirement["id"], action="update"
                )
                self.assertEqual(
                    event.changes["requirement_status"],
                    {"before": "ready_for_matching", "after": "draft"},
                )
                self.assertIn(field, event.changes)

    def test_owner_and_notes_keep_ready_but_are_recorded(self):
        for field, value in (
            ("owner", self.users[Role.REVIEWER].pk),
            ("requirement_notes", "Internal note"),
        ):
            with self.subTest(field=field):
                requirement = self.ready()
                edited = self.patch(requirement, {field: value})
                self.assertEqual(edited["requirement_status"], "ready_for_matching")
                self.assertEqual(
                    self.statuses(requirement),
                    [(1, "ready_for_matching"), (2, "ready_for_matching")],
                )
                event = AuditEvent.objects.get(
                    object_id=requirement["id"], action="update"
                )
                self.assertEqual(set(event.changes), {field})

    def test_saving_the_same_values_again_keeps_ready(self):
        requirement = self.ready(
            mandatory_criteria=[{"criterion_id": "C1", "value": 1}]
        )
        payload = {
            key: value
            for key, value in requirement.items()
            if key in {*MATERIAL_EDITS, "version"}
        }
        self.assertEqual(
            self.patch(requirement, payload)["requirement_status"], "ready_for_matching"
        )

    def test_true_and_one_are_different_criterion_values(self):
        requirement = self.ready(
            mandatory_criteria=[{"criterion_id": "C1", "value": 1}]
        )
        edited = self.patch(
            requirement, {"mandatory_criteria": [{"criterion_id": "C1", "value": True}]}
        )
        self.assertEqual(edited["requirement_status"], "draft")

    def test_gate_breaking_edit_saves_as_draft_keeps_history_and_blocks_matching(self):
        """NEW-46: an edit that fails the Ready gate saves as Draft, keeps v1, writes audit, and blocks matching."""
        cases = (
            ("blank delivery location", {"delivery_location": ""}),
            ("blank specifications", {"product_specifications": "   "}),
            ("cleared quantity", {"quantity_value": None}),
            ("inactive category", {"product_category": "Chemicals"}),
            (
                "missing evidence assurance level",
                {"required_evidence": [{"document_name": "Lab report"}]},
            ),
        )
        for case_name, payload in cases:
            with self.subTest(case=case_name):
                requirement = self.ready(
                    delivery_location="Shanghai, China",
                    product_specifications="Whole dried cumin seeds",
                )
                edited = self.patch(requirement, payload)
                self.assertEqual(edited["requirement_status"], "draft")
                self.assertFalse(edited["matching_ready"])
                self.assertEqual(edited["completeness_status"], "Incomplete")
                self.assertEqual(edited["version"], 2)

                self.assertEqual(
                    self.statuses(requirement),
                    [(1, "ready_for_matching"), (2, "draft")],
                )
                v1 = BuyerRequirementVersion.objects.get(
                    requirement=requirement["id"], version=1
                )
                self.assertEqual(v1.content["delivery_location"], "Shanghai, China")

                event = AuditEvent.objects.get(
                    object_id=requirement["id"], action="update"
                )
                self.assertEqual(event.actor, self.analyst)
                self.assertTrue(event.timestamp)
                self.assertEqual(
                    event.changes["requirement_status"],
                    {"before": "ready_for_matching", "after": "draft"},
                )

                mark_ready = self.client.post(
                    f"{REQUIREMENTS}{requirement['id']}/mark-ready/", {}, format="json"
                )
                self.assertEqual(mark_ready.status_code, 400)

                match_run = self.client.post(
                    "/api/v1/matching/runs/",
                    {"requirement_id": requirement["id"]},
                    format="json",
                )
                self.assertEqual(match_run.status_code, 400)

    def test_failed_version_write_rolls_the_change_back(self):
        requirement = self.ready()
        url = f"{REQUIREMENTS}{requirement['id']}/"
        with patch.object(
            BuyerRequirementVersion, "record", side_effect=DatabaseError("synthetic")
        ):
            responses = (
                self.client.post(REQUIREMENTS, self.create_payload(), format="json"),
                self.client.patch(url, {"requirement_title": "lost"}, format="json"),
                self.client.post(f"{url}close/"),
            )
        self.assertEqual([r.status_code for r in responses], [500, 500, 500])
        saved = BuyerRequirement.objects.get()
        self.assertEqual(
            (saved.requirement_title, saved.requirement_status, saved.version),
            ("", "ready_for_matching", 1),
        )
        self.assertFalse(
            AuditEvent.objects.filter(action__in=("update", "close")).exists()
        )


@skipUnless(connection.vendor == "postgresql", "SQLite has no row locks.")
class SimultaneousEditTests(TransactionTestCase):
    def test_one_edit_wins_and_the_other_gets_409(self):
        analyst = User.objects.create_user(
            email="versions-analyst@example.test",
            password="Synthetic-Pass-8!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        requirement = BuyerRequirement.objects.create(
            buyer_organisation_name="Synthetic buyer",
            product_category="AGRICULTURE_FOOD",
        )
        clients = [APIClient(), APIClient()]
        for client in clients:
            client.force_login(analyst)
        barrier = threading.Barrier(2)
        codes = []

        def edit(client, title):
            try:
                barrier.wait(timeout=10)
                codes.append(
                    client.patch(
                        f"{REQUIREMENTS}{requirement.pk}/",
                        {"requirement_title": title, "version": 1},
                        format="json",
                    ).status_code
                )
            finally:
                connection.close()

        threads = [
            threading.Thread(target=edit, args=(client, f"Edit {number}"))
            for number, client in enumerate(clients)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        self.assertEqual(sorted(codes), [200, 409])
        self.assertEqual(requirement.versions.count(), 1)
