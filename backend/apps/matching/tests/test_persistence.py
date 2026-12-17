import os
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.matching.models import MatchResult, MatchRun
from apps.readiness.models import AssessmentEvidence
from apps.registry.models import EvidenceItem, Product, Supplier


class SeedDemoCommandTests(TestCase):
    def test_seed_demo_creates_full_idempotent_issue_029_dataset(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
            self.assertEqual(Supplier.objects.count(), 3)
            self.assertEqual(Product.objects.count(), 7)
            self.assertEqual(BuyerRequirement.objects.count(), 3)
            self.assertEqual(MatchRun.objects.count(), 6)
            self.assertEqual(MatchResult.objects.count(), 6)
            self.assertTrue(
                all(
                    "Synthetic fixture data; not a live matching evaluation." in run.run_warnings
                    for run in MatchRun.objects.all()
                )
            )
            self.assertEqual(
                set(MatchRun.objects.values_list("engine", flat=True)),
                {"issue_029_synthetic_fixture"},
            )
            self.assertEqual(
                set(MatchRun.objects.values_list("rules_version", flat=True)),
                {"issue-029-fixture-v1"},
            )
            self.assertEqual(
                set(MatchResult.objects.values_list("eligibility_result", flat=True)),
                {"ELIGIBLE", "INFORMATION_REQUIRED", "NOT_ELIGIBLE"},
            )
            self.assertEqual(AuditEvent.objects.filter(action="match_run").count(), 6)
            self.assertEqual(AssessmentEvidence.objects.count(), 2)
            self.assertEqual(EvidenceItem.objects.filter(review_status="expired").count(), 1)
            self.assertEqual(EvidenceItem.objects.filter(review_status="discrepancy").count(), 1)

            supplier_one_cumin = Product.objects.get(pk="20000000-0000-4000-8000-000000000001")
            supplier_one_pepper = Product.objects.get(pk="20000000-0000-4000-8000-000000000002")
            self.assertEqual(supplier_one_cumin.supplier_id, supplier_one_pepper.supplier_id)
            self.assertTrue(supplier_one_cumin.readiness_assessments.exists())
            self.assertFalse(supplier_one_pepper.readiness_assessments.exists())

            incomplete = BuyerRequirement.objects.get(
                pk="30000000-0000-4000-8000-000000000003",
            )
            is_complete, reasons = incomplete.evaluate_readiness()
            self.assertTrue(is_complete)
            self.assertEqual(reasons, [])
            self.assertEqual(incomplete.requirement_status, RequirementStatus.DRAFT)
            self.assertFalse(incomplete.match_runs.exists())

            no_assessment_run = MatchRun.objects.get(pk="50000000-0000-4000-8000-000000000001")
            phase_two_run = MatchRun.objects.get(pk="50000000-0000-4000-8000-000000000006")
            self.assertEqual(no_assessment_run.excluded_candidates[0]["reason_code"], "no_review_complete_assessment")
            self.assertEqual(phase_two_run.excluded_candidates[0]["reason_code"], "category_not_active")
            self.assertFalse(
                MatchResult.objects.filter(candidate_id="20000000-0000-4000-8000-000000000007").exists()
            )

            role_accounts = User.objects.filter(email__startswith="demo-")
            self.assertEqual(role_accounts.count(), 3)
            self.assertEqual(set(role_accounts.values_list("role", flat=True)), set(Role.values))
            self.assertTrue(all(account.check_password("Synthetic-Demo-Pass-029!") for account in role_accounts))

            initial_counts = (
                Supplier.objects.count(),
                Product.objects.count(),
                BuyerRequirement.objects.count(),
                MatchRun.objects.count(),
                MatchResult.objects.count(),
                AuditEvent.objects.filter(action="match_run").count(),
            )
            call_command("seed_demo", verbosity=0)
            self.assertEqual(
                initial_counts,
                (
                    Supplier.objects.count(),
                    Product.objects.count(),
                    BuyerRequirement.objects.count(),
                    MatchRun.objects.count(),
                    MatchResult.objects.count(),
                    AuditEvent.objects.filter(action="match_run").count(),
                ),
            )

    def test_seed_demo_rejects_mismatched_persisted_result(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)

        result = MatchResult.objects.get(
            run_id="50000000-0000-4000-8000-000000000001",
        )
        result.explanation = ["Tampered synthetic result."]
        result.save(update_fields=["explanation"])

        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            with self.assertRaisesRegex(CommandError, "already exists with different data"):
                call_command("seed_demo", verbosity=0)

    def test_seed_demo_without_password_creates_accounts_that_cannot_log_in(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": ""}):
            warning = StringIO()
            call_command("seed_demo", verbosity=0, stderr=warning)

        self.assertIn("unusable passwords", warning.getvalue())
        self.assertEqual(MatchRun.objects.count(), 6)
        role_accounts = User.objects.filter(email__startswith="demo-")
        self.assertEqual(role_accounts.count(), 3)
        self.assertFalse(any(account.has_usable_password() for account in role_accounts))
