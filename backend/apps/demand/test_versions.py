"""Requirement version history (ISSUE-008, ISSUE-042)."""

from datetime import date, timedelta
from decimal import Decimal
from importlib import import_module
from unittest import skipUnless

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.demand.models import (
    VERSION_CONTENT_EXCLUDES,
    BuyerRequirement,
    BuyerRequirementVersion,
    RequirementStatus,
)
from apps.matching.models import MatchRun

ON_POSTGRESQL = connection.vendor == "postgresql"


def make_requirement(**overrides):
    values = {
        "buyer_organisation_name": "Synthetic Buyer",
        "requirement_title": "Synthetic cumin requirement",
        "product_category": "AGRICULTURE_FOOD",
        "product_type_code": "CUMIN_SEEDS",
        "product_specifications": "Synthetic specification",
        "quantity_value": Decimal("5.50"),
        "quantity_unit": "METRIC_TONNE",
        "delivery_window_start": date(2027, 1, 5),
        "mandatory_criteria": [{"criterion_id": "C1", "operator": "eq", "value": "A"}],
        "preferred_criteria": [{"criterion_id": "P1"}],
        "required_evidence": [
            {
                "evidence_type": "TEST",
                "verification": "presence",
                "declaration_permitted": False,
            }
        ],
        "buyer_preferences": {"language": "en"},
        "requirement_status": RequirementStatus.READY_FOR_MATCHING,
        **overrides,
    }
    return BuyerRequirement.objects.create(**values)


def make_run(requirement, **overrides):
    now = timezone.now()
    values = {
        "requirement": requirement,
        "requirement_version": requirement.version,
        "status": MatchRun.Status.COMPLETED,
        "engine": "synthetic",
        "rules_version": "synthetic",
        "evaluation_date": now.date(),
        "started_at": now,
        "finished_at": now,
        **overrides,
    }
    return MatchRun.objects.create(**values)


class RequirementVersionTests(TestCase):
    def setUp(self):
        self.requirement = make_requirement()
        self.first = BuyerRequirementVersion.record(self.requirement)

    def edit(self, **values):
        BuyerRequirement.objects.filter(pk=self.requirement.pk).update(
            version=self.requirement.version + 1, **values
        )
        self.requirement.refresh_from_db()
        return BuyerRequirementVersion.record(self.requirement)

    def test_old_content_is_retrievable_after_an_edit(self):
        second = self.edit(
            quantity_value=Decimal("9.00"),
            mandatory_criteria=[],
            requirement_status=RequirementStatus.DRAFT,
        )

        self.first.refresh_from_db()
        self.assertEqual((self.first.version, second.version), (1, 2))
        self.assertEqual(self.first.content["quantity_value"], "5.50")
        self.assertEqual(
            self.first.content["mandatory_criteria"][0]["criterion_id"], "C1"
        )
        self.assertEqual(self.first.content["requirement_status"], "ready_for_matching")
        self.assertEqual(second.content["quantity_value"], "9.00")
        self.assertEqual(second.content["mandatory_criteria"], [])

    def test_content_holds_every_field(self):
        expected = {
            field.attname
            for field in BuyerRequirement._meta.concrete_fields
            if field.name not in VERSION_CONTENT_EXCLUDES
        }
        self.assertEqual(set(self.first.content), expected)
        self.assertEqual(self.first.content["delivery_window_start"], "2027-01-05")

    def test_copy_is_taken_from_the_saved_row(self):
        self.requirement.requirement_title = "Never saved"
        self.requirement.version = 7
        row = BuyerRequirementVersion.objects.get(pk=self.first.pk)
        self.assertEqual(row.version, 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            BuyerRequirementVersion.record(self.requirement)

    def test_model_refuses_update_and_delete(self):
        with self.assertRaises(ValidationError):
            self.first.save()
        with self.assertRaises(ValidationError):
            self.first.delete()

    @skipUnless(ON_POSTGRESQL, "The trigger exists on PostgreSQL only.")
    def test_database_refuses_update_and_delete(self):
        rows = BuyerRequirementVersion.objects.filter(pk=self.first.pk)
        attempts = {
            "bulk update": lambda: rows.update(version=9),
            "sql delete": lambda: self.execute(
                "DELETE FROM demand_buyerrequirementversion"
            ),
            "sql update": lambda: self.execute(
                "UPDATE demand_buyerrequirementversion SET content = '{}'"
            ),
        }
        for name, attempt in attempts.items():
            with (
                self.subTest(name),
                self.assertRaisesRegex(DatabaseError, "prohibited"),
                transaction.atomic(),
            ):
                attempt()
        self.assertEqual(rows.get().content, self.first.content)

    def execute(self, sql):
        with connection.cursor() as cursor:
            cursor.execute(sql)

    def test_requirement_with_history_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.requirement.delete()

    def test_run_keeps_the_version_it_used_after_an_edit(self):
        run = make_run(self.requirement, requirement_snapshot=self.first)
        self.edit(requirement_status=RequirementStatus.DRAFT, quantity_value=Decimal(1))

        run.refresh_from_db()
        self.assertEqual(run.requirement_snapshot, self.first)
        self.assertEqual(run.requirement_snapshot.content["quantity_value"], "5.50")

    def test_run_refuses_a_snapshot_of_another_version_or_requirement(self):
        other = BuyerRequirementVersion.record(make_requirement())
        with self.assertRaises(ValidationError):
            make_run(self.requirement, requirement_snapshot=other)
        with self.assertRaises(ValidationError):
            make_run(
                self.requirement, requirement_version=2, requirement_snapshot=self.first
            )

    def test_run_without_a_snapshot_is_still_accepted(self):
        self.assertIsNone(make_run(self.requirement).requirement_snapshot)


class SameTransactionTests(TransactionTestCase):
    def test_version_row_is_rolled_back_with_the_change(self):
        with self.assertRaises(RuntimeError), transaction.atomic():
            BuyerRequirementVersion.record(make_requirement())
            raise RuntimeError("synthetic failure")
        self.assertFalse(BuyerRequirement.objects.exists())
        self.assertFalse(BuyerRequirementVersion.objects.exists())

    @skipUnless(ON_POSTGRESQL, "SQLite has no row locks.")
    def test_recording_outside_a_transaction_is_refused(self):
        requirement = make_requirement()
        with self.assertRaises(transaction.TransactionManagementError):
            BuyerRequirementVersion.record(requirement)


@skipUnless(ON_POSTGRESQL, "The application and CI use PostgreSQL.")
class BackfillTests(TestCase):
    """The data steps of demand.0006 and matching.0004, run on existing records."""

    def backfill(self):
        with connection.schema_editor() as editor:
            import_module(
                "apps.demand.migrations.0006_backfill_requirement_versions"
            ).copy_current_versions(apps, editor)
            # Historically matching.0004 ran before matching.0006 installed the NEW-50 trigger.
            with connection.cursor() as cursor:
                cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
                cursor.execute(
                    "ALTER TABLE matching_matchrun DISABLE TRIGGER trg_match_run_immutability"
                )
            try:
                import_module(
                    "apps.matching.migrations.0004_link_runs_to_requirement_versions"
                ).link_runs(apps, editor)
            finally:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "ALTER TABLE matching_matchrun ENABLE TRIGGER trg_match_run_immutability"
                    )

    def test_current_version_is_copied_and_only_certain_runs_are_linked(self):
        requirement = make_requirement(version=3)
        before_last_save = requirement.updated_at - timedelta(minutes=1)
        current = make_run(requirement)
        older_version = make_run(requirement, requirement_version=2)
        changed_since = make_run(requirement, started_at=before_last_save)

        self.backfill()

        row = requirement.versions.get()
        requirement.refresh_from_db()
        self.assertEqual((row.version, row.backfilled), (3, True))
        self.assertEqual(row.content, requirement.content())
        for run in (current, older_version, changed_since):
            run.refresh_from_db()
        self.assertEqual(current.requirement_snapshot, row)
        self.assertIsNone(older_version.requirement_snapshot)
        self.assertIsNone(changed_since.requirement_snapshot)
