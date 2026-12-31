import os
import unittest
from contextlib import contextmanager
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import (
    BuyerRequirement,
    BuyerRequirementVersion,
    RequirementStatus,
)
from apps.matching.models import MatchResult, MatchRun
from apps.matching.schemas.matching_response import MATCHING_RULES
from apps.matching.tests.test_api import ENGINE_FACTORY, RUNS
from apps.matching.tests.test_confirmed_failure_flow import (
    ENGINE_AVAILABLE,
    REQUIRE_ENGINE_TESTS,
    _InProcessRulesEngine,
)
from apps.readiness.models import (
    AssessmentEvidence,
    ReadinessAssessment,
    ReadinessOutcome,
    WorkflowState,
)
from apps.registry.models import (
    EvidenceItem,
    Product,
    ProductVersion,
    Supplier,
    SupplierVersion,
)


@contextmanager
def allow_legacy_matching_mutation():
    """
    Temporarily disable NEW-50 immutability triggers inside test setup ONLY so tests can
    simulate pre-NEW-50 legacy or tampered rows on PostgreSQL. Triggers are always re-enabled
    before the test assertion runs.
    """
    if connection.vendor != "postgresql":
        yield
        return
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        cursor.execute(
            "ALTER TABLE matching_matchrun DISABLE TRIGGER trg_match_run_immutability"
        )
        cursor.execute(
            "ALTER TABLE matching_matchresult DISABLE TRIGGER trg_match_result_immutability"
        )
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute(
                "ALTER TABLE matching_matchresult ENABLE TRIGGER trg_match_result_immutability"
            )
            cursor.execute(
                "ALTER TABLE matching_matchrun ENABLE TRIGGER trg_match_run_immutability"
            )


class SeedDemoCommandTests(TestCase):
    def test_seed_demo_creates_full_idempotent_issue_029_dataset(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
            self.assertEqual(Supplier.objects.count(), 3)
            self.assertEqual(Product.objects.count(), 6)
            self.assertEqual(
                set(Product.objects.values_list("product_category", flat=True)),
                {"AGRICULTURE_FOOD"},
            )
            self.assertEqual(
                {
                    str(product_id): code
                    for product_id, code in Product.objects.values_list(
                        "id",
                        "product_type_code",
                    )
                },
                {
                    "20000000-0000-4000-8000-000000000001": "CUMIN_SEEDS",
                    "20000000-0000-4000-8000-000000000002": "BLACK_PEPPER",
                    "20000000-0000-4000-8000-000000000003": "CUMIN_SEEDS",
                    "20000000-0000-4000-8000-000000000004": "BLACK_PEPPER",
                    "20000000-0000-4000-8000-000000000005": "CUMIN_SEEDS",
                    "20000000-0000-4000-8000-000000000006": "BLACK_PEPPER",
                },
            )
            self.assertEqual(BuyerRequirement.objects.count(), 3)
            self.assertEqual(
                {
                    str(requirement_id): code
                    for requirement_id, code in BuyerRequirement.objects.values_list(
                        "id",
                        "product_type_code",
                    )
                },
                {
                    "30000000-0000-4000-8000-000000000001": "CUMIN_SEEDS",
                    "30000000-0000-4000-8000-000000000002": "BLACK_PEPPER",
                    "30000000-0000-4000-8000-000000000003": "CUMIN_SEEDS",
                },
            )
            self.assertEqual(MatchRun.objects.count(), 7)
            self.assertEqual(MatchResult.objects.count(), 7)
            self.assertTrue(
                all(
                    "Synthetic fixture data; not a live matching evaluation."
                    in run.run_warnings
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
            mismatch_run = MatchRun.objects.get(
                pk="50000000-0000-4000-8000-000000000007",
            )
            mismatch_result = mismatch_run.results.get(
                candidate_id="20000000-0000-4000-8000-000000000006",
            )
            self.assertEqual(mismatch_run.requirement.product_type_code, "CUMIN_SEEDS")
            self.assertEqual(mismatch_result.eligibility_result, "NOT_ELIGIBLE")
            self.assertEqual(
                mismatch_result.mandatory_findings[0]["rule"],
                "PRODUCT_TYPE",
            )
            self.assertEqual(AuditEvent.objects.filter(action="match_run").count(), 7)
            self.assertEqual(AssessmentEvidence.objects.count(), 2)
            self.assertEqual(
                EvidenceItem.objects.filter(review_status="expired").count(), 1
            )
            self.assertEqual(
                EvidenceItem.objects.filter(review_status="discrepancy").count(), 1
            )

            supplier_one_cumin = Product.objects.get(
                pk="20000000-0000-4000-8000-000000000001"
            )
            supplier_one_pepper = Product.objects.get(
                pk="20000000-0000-4000-8000-000000000002"
            )
            self.assertEqual(
                supplier_one_cumin.supplier_id, supplier_one_pepper.supplier_id
            )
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

            no_assessment_run = MatchRun.objects.get(
                pk="50000000-0000-4000-8000-000000000001"
            )
            self.assertEqual(
                no_assessment_run.excluded_candidates[0]["reason_code"],
                "no_review_complete_assessment",
            )
            self.assertFalse(
                MatchResult.objects.filter(
                    candidate_id="20000000-0000-4000-8000-000000000007"
                ).exists()
            )
            final_demo_run = MatchRun.objects.get(
                pk="50000000-0000-4000-8000-000000000006"
            )
            self.assertEqual(final_demo_run.candidates_submitted, 1)
            self.assertEqual(final_demo_run.excluded_candidates, [])
            self.assertEqual(len(final_demo_run.input_versions), 1)

            role_accounts = User.objects.filter(email__startswith="demo-")
            self.assertEqual(role_accounts.count(), 3)
            self.assertEqual(
                set(role_accounts.values_list("role", flat=True)), set(Role.values)
            )
            self.assertTrue(
                all(
                    account.check_password("Synthetic-Demo-Pass-029!")
                    for account in role_accounts
                )
            )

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

    def test_seed_demo_removes_previous_phase_two_fixture_on_rerun(self):
        demo_password = "Synthetic-Demo-Pass-029!"
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": demo_password}):
            call_command("seed_demo", verbosity=0)

            supplier = Supplier.objects.get(pk="10000000-0000-4000-8000-000000000003")
            analyst = User.objects.get(email="demo-commercial-analyst@bncs.local")
            product = Product.objects.create(
                id="20000000-0000-4000-8000-000000000007",
                supplier=supplier,
                product_name="Synthetic Phase 2 candidate",
                product_category="Textiles",
                description="Synthetic product record for ISSUE-029 demonstration.",
                specifications="Synthetic Phase 2 candidate",
                origin="IN",
                price_min="800",
                price_max="1000",
                currency="USD",
                price_basis="FOB",
                price_unit="METRIC_TONNE",
                capacity_quantity="10",
                capacity_unit="MT",
                capacity_period="MONTH",
                lead_time_value=15,
                lead_time_unit="DAYS",
                version=1,
                created_by=analyst,
            )
            assessment = ReadinessAssessment.objects.create(
                id="40000000-0000-4000-8000-000000000006",
                supplier=supplier,
                workflow_state=WorkflowState.REVIEW_COMPLETE,
                readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
                submission_notes="Synthetic ISSUE-029 demo assessment.",
                reviewer_notes="Synthetic demo assessment; not a real supplier review.",
                version=1,
                created_by=analyst,
            )
            assessment.linked_products.set([product])

            run = MatchRun.objects.get(pk="50000000-0000-4000-8000-000000000006")
            legacy_input = {
                "candidate_id": str(product.id),
                "supplier_id": str(supplier.id),
                "supplier_version": supplier.version,
                "product_version": product.version,
                "assessment_id": str(assessment.id),
                "assessment_version": assessment.version,
            }
            with allow_legacy_matching_mutation():
                MatchRun.objects.filter(pk=run.pk).update(
                    input_versions=[*run.input_versions, legacy_input],
                    candidates_submitted=2,
                    excluded_candidates=[
                        {
                            "candidate_id": str(product.id),
                            "supplier_id": str(supplier.id),
                            "reason_code": "category_not_active",
                            "detail": "The product category is inactive for the MVP and was not evaluated.",
                        }
                    ],
                )

            if connection.vendor == "postgresql":
                with self.assertRaisesRegex(
                    CommandError, "matching_matchrun is immutable"
                ):
                    call_command("seed_demo", verbosity=0)
                return

            call_command("seed_demo", verbosity=0)

        self.assertFalse(Product.objects.filter(pk=product.id).exists())
        self.assertFalse(ReadinessAssessment.objects.filter(pk=assessment.id).exists())
        self.assertEqual(Product.objects.count(), 6)
        run.refresh_from_db()
        self.assertEqual(run.candidates_submitted, 1)
        self.assertEqual(run.excluded_candidates, [])
        self.assertEqual(
            [item["candidate_id"] for item in run.input_versions],
            ["20000000-0000-4000-8000-000000000006"],
        )

    def test_seed_demo_refuses_clearly_when_the_legacy_product_has_versions(self):
        """registry.0008 gives the legacy product a version row, so it can no longer be deleted."""
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
            supplier = Supplier.objects.get(pk="10000000-0000-4000-8000-000000000003")
            product = Product.objects.create(
                id="20000000-0000-4000-8000-000000000007",
                supplier=supplier,
                product_name="Synthetic Phase 2 candidate",
                product_category="Textiles",
                description="Synthetic product record for ISSUE-029 demonstration.",
                specifications="Synthetic Phase 2 candidate",
            )
            assessment = ReadinessAssessment.objects.create(
                id="40000000-0000-4000-8000-000000000006",
                supplier=supplier,
                workflow_state=WorkflowState.REVIEW_COMPLETE,
                readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
                submission_notes="Synthetic ISSUE-029 demo assessment.",
                reviewer_notes="Synthetic demo assessment; not a real supplier review.",
            )
            assessment.linked_products.add(product)
            ProductVersion.record(product)

            with self.assertRaisesRegex(CommandError, "Reset the demo database"):
                call_command("seed_demo", verbosity=0)

        self.assertTrue(Product.objects.filter(pk=product.pk).exists())
        self.assertTrue(ReadinessAssessment.objects.filter(pk=assessment.pk).exists())

    def test_seed_demo_upgrades_legacy_blank_types_without_changing_run_three(self):
        demo_password = "Synthetic-Demo-Pass-029!"
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": demo_password}):
            call_command("seed_demo", verbosity=0)

            legacy_run = MatchRun.objects.get(pk="50000000-0000-4000-8000-000000000003")
            legacy_result = legacy_run.results.get()
            self.assertEqual(
                legacy_result.candidate_id, "20000000-0000-4000-8000-000000000005"
            )
            self.assertEqual(
                legacy_result.mandatory_findings[0]["rule"], "COMMERCIAL_FIT"
            )

            Product.objects.update(product_type_code="")
            BuyerRequirement.objects.update(product_type_code="")

            call_command("seed_demo", verbosity=0)

        self.assertEqual(Product.objects.exclude(product_type_code="").count(), 6)
        self.assertEqual(
            BuyerRequirement.objects.exclude(product_type_code="").count(), 3
        )
        self.assertEqual(MatchRun.objects.count(), 7)
        self.assertEqual(MatchResult.objects.count(), 7)
        self.assertEqual(AuditEvent.objects.filter(action="match_run").count(), 7)

        legacy_run.refresh_from_db()
        legacy_result.refresh_from_db()
        self.assertEqual(
            legacy_result.candidate_id, "20000000-0000-4000-8000-000000000005"
        )
        self.assertEqual(legacy_result.mandatory_findings[0]["rule"], "COMMERCIAL_FIT")
        self.assertEqual(legacy_result.eligibility_result, "NOT_ELIGIBLE")

        mismatch_run = MatchRun.objects.get(pk="50000000-0000-4000-8000-000000000007")
        mismatch_result = mismatch_run.results.get()
        self.assertEqual(mismatch_run.requirement.product_type_code, "CUMIN_SEEDS")
        self.assertEqual(
            mismatch_result.candidate_id, "20000000-0000-4000-8000-000000000006"
        )
        self.assertEqual(mismatch_result.mandatory_findings[0]["rule"], "PRODUCT_TYPE")

    def test_seed_demo_keeps_version_history(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
            call_command("seed_demo", verbosity=0)
            requirement = BuyerRequirement.objects.get(
                pk="30000000-0000-4000-8000-000000000001"
            )
            self.assertEqual(
                list(requirement.versions.values_list("version", flat=True)), [1]
            )

            # A user edits the demo requirement, then the demo data is restored.
            requirement.requirement_title = "Edited"
            requirement.version = 2
            requirement.save()
            BuyerRequirementVersion.record(requirement)
            call_command("seed_demo", verbosity=0)

        requirement.refresh_from_db()
        self.assertEqual(requirement.version, 3)
        self.assertEqual(
            [row.content["requirement_title"] for row in requirement.versions.all()],
            [requirement.requirement_title, "Edited", requirement.requirement_title],
        )
        self.assertEqual(
            set(requirement.match_runs.values_list("requirement_version", flat=True)),
            {1},
        )

    def test_seed_demo_keeps_supplier_and_product_version_history(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)

            supplier = Supplier.objects.get(pk="10000000-0000-4000-8000-000000000001")
            original_supplier_name = supplier.legal_name
            product = Product.objects.get(pk="20000000-0000-4000-8000-000000000001")
            original_product_name = product.product_name

            # First edit + record (v2).
            supplier.legal_name = "First edit supplier"
            supplier.version += 1
            supplier.save(update_fields=["legal_name", "version", "updated_at"])
            SupplierVersion.record(supplier)

            product.product_name = "First edit product"
            product.version += 1
            product.save(update_fields=["product_name", "version", "updated_at"])
            ProductVersion.record(product)

            # Reseed restores demo content under a new version (v3), never resetting to v1.
            call_command("seed_demo", verbosity=0)
            supplier.refresh_from_db()
            product.refresh_from_db()
            self.assertEqual(supplier.version, 3)
            self.assertEqual(product.version, 3)

            # Second edit + record (v4) succeeds with no IntegrityError or collision.
            supplier.legal_name = "Second edit supplier"
            supplier.version += 1
            supplier.save(update_fields=["legal_name", "version", "updated_at"])
            SupplierVersion.record(supplier)

            product.product_name = "Second edit product"
            product.version += 1
            product.save(update_fields=["product_name", "version", "updated_at"])
            ProductVersion.record(product)

        self.assertEqual(
            [
                (row.version, row.content["legal_name"])
                for row in supplier.versions.all()
            ],
            [
                (1, original_supplier_name),
                (2, "First edit supplier"),
                (3, original_supplier_name),
                (4, "Second edit supplier"),
            ],
        )
        self.assertEqual(
            [
                (row.version, row.content["product_name"])
                for row in product.versions.all()
            ],
            [
                (1, original_product_name),
                (2, "First edit product"),
                (3, original_product_name),
                (4, "Second edit product"),
            ],
        )

    def test_seed_demo_uses_only_rule_codes_of_the_engine(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
        rules = {
            finding["rule"]
            for result in MatchResult.objects.all()
            for finding in result.mandatory_findings
        }
        self.assertLessEqual(rules, MATCHING_RULES)

    def test_seed_demo_corrects_the_old_product_type_rule_code(self):
        def stored():
            return list(MatchResult.objects.order_by("pk").values())

        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)
            current = stored()
            result = MatchResult.objects.get(
                run_id="50000000-0000-4000-8000-000000000007"
            )
            result.mandatory_findings[0]["rule"] = "PRODUCT_TYPE_MISMATCH"
            with allow_legacy_matching_mutation():
                MatchResult.objects.filter(pk=result.pk).update(
                    mandatory_findings=result.mandatory_findings
                )

            if connection.vendor == "postgresql":
                with self.assertRaisesRegex(
                    CommandError, "matching_matchresult is immutable"
                ):
                    call_command("seed_demo", verbosity=0)
                return

            call_command("seed_demo", verbosity=0)
            self.assertEqual(stored(), current)
            self.assertEqual(AuditEvent.objects.filter(action="match_run").count(), 7)

            # Any other difference is still refused, even together with the old code.
            with allow_legacy_matching_mutation():
                MatchResult.objects.filter(pk=result.pk).update(
                    mandatory_findings=result.mandatory_findings,
                    explanation=["Tampered synthetic result."],
                )
            with self.assertRaisesRegex(
                CommandError, "already exists with different data"
            ):
                call_command("seed_demo", verbosity=0)

    def test_seed_demo_rejects_mismatched_persisted_result(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}):
            call_command("seed_demo", verbosity=0)

        result = MatchResult.objects.get(
            run_id="50000000-0000-4000-8000-000000000001",
        )
        with allow_legacy_matching_mutation():
            MatchResult.objects.filter(pk=result.pk).update(
                explanation=["Tampered synthetic result."]
            )

        with (
            patch.dict(os.environ, {"DEMO_USER_PASSWORD": "Synthetic-Demo-Pass-029!"}),
            self.assertRaisesRegex(CommandError, "already exists with different data"),
        ):
            call_command("seed_demo", verbosity=0)

    def test_seed_demo_without_password_creates_accounts_that_cannot_log_in(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": ""}):
            warning = StringIO()
            call_command("seed_demo", verbosity=0, stderr=warning)

        self.assertIn("unusable passwords", warning.getvalue())
        self.assertEqual(MatchRun.objects.count(), 7)
        role_accounts = User.objects.filter(email__startswith="demo-")
        self.assertEqual(role_accounts.count(), 3)
        self.assertFalse(
            any(account.has_usable_password() for account in role_accounts)
        )


@unittest.skipUnless(
    ENGINE_AVAILABLE or REQUIRE_ENGINE_TESTS,
    "FastAPI engine dependencies are not installed.",
)
class SeededRequirementsUnknownHandlingTests(TestCase):
    """ISSUE-031 (v2.2 §9.3): the real rules engine, run on the seeded records, reports an
    unknown mandatory value as INFORMATION_REQUIRED. It never drops or fails the candidate."""

    CUMIN_REQUIREMENT = "30000000-0000-4000-8000-000000000001"
    PEPPER_REQUIREMENT = "30000000-0000-4000-8000-000000000002"
    EXPIRED_CERTIFICATE_PRODUCT = "20000000-0000-4000-8000-000000000003"
    DISCREPANT_CERTIFICATE_PRODUCT = "20000000-0000-4000-8000-000000000004"

    def setUp(self):
        with patch.dict(os.environ, {"DEMO_USER_PASSWORD": ""}):
            call_command("seed_demo", verbosity=0, stderr=StringIO())
        engine_patch = patch(ENGINE_FACTORY, side_effect=_InProcessRulesEngine)
        engine_patch.start()
        self.addCleanup(engine_patch.stop)

    def live_results(self, requirement_id):
        requirement = BuyerRequirement.objects.get(pk=requirement_id)
        client = APIClient()
        client.force_authenticate(
            User.objects.get(email="demo-commercial-analyst@bncs.local")
        )
        response = client.post(
            RUNS,
            {
                "requirement_id": requirement_id,
                "requirement_version": requirement.version,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.json())
        body = response.json()
        self.assertEqual(body["status"], MatchRun.Status.COMPLETED, body)
        self.assertNotEqual(body["engine"], "issue_029_synthetic_fixture")
        return {result["candidate_id"]: result for result in body["results"]}

    def assert_unknown_evidence(self, requirement_id, product_id, evidence_type):
        results = self.live_results(requirement_id)
        self.assertIn(
            product_id, results, "The candidate was dropped instead of reported."
        )
        result = results[product_id]
        self.assertEqual(result["eligibility_result"], "INFORMATION_REQUIRED", result)
        [finding] = [
            f
            for f in result["mandatory_findings"]
            if evidence_type in f["detail"].upper()
        ]
        self.assertEqual(finding["outcome"], "UNKNOWN", finding)

    def test_expired_mandatory_certificate_is_information_required(self):
        self.assert_unknown_evidence(
            self.CUMIN_REQUIREMENT,
            self.EXPIRED_CERTIFICATE_PRODUCT,
            "PHYTOSANITARY_CERTIFICATE",
        )

    def test_discrepant_mandatory_certificate_is_information_required(self):
        self.assert_unknown_evidence(
            self.PEPPER_REQUIREMENT,
            self.DISCREPANT_CERTIFICATE_PRODUCT,
            "QUALITY_CERTIFICATE",
        )

    def test_seeded_countries_use_one_code_format(self):
        self.assertEqual(
            set(Supplier.objects.values_list("country_of_registration", flat=True)),
            {"IN"},
        )
        self.assertEqual(set(Product.objects.values_list("origin", flat=True)), {"IN"})
        self.assertEqual(
            set(BuyerRequirement.objects.values_list("target_market", flat=True)),
            {"CN"},
        )
