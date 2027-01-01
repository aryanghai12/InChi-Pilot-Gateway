"""
Two people change the same record at the same time (PostgreSQL row locks, M2-AC7).

Each test leaves one change uncommitted, sends a second one through the API, waits until
PostgreSQL reports the second as blocked, then commits the first. The order is therefore
always the same. The second request must see the first change and never overwrite it.
All data is synthetic.
"""

import queue
import threading
import time
from contextlib import contextmanager
from unittest import skipUnless

from django.db import connection, transaction
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.matching.models import MatchDisposition, MatchResult, MatchRun
from apps.readiness.models import ReadinessAssessment, WorkflowState
from apps.registry.models import EvidenceItem, Product, Supplier, SupplierStatus

API = "/api/v1"


@skipUnless(connection.vendor == "postgresql", "Row locks need PostgreSQL.")
class SimultaneousChangeTests(TransactionTestCase):
    def setUp(self):
        self.analyst, self.reviewer = (
            User.objects.create_user(
                email=f"simultaneous-{role}@example.test",
                password="Synthetic-Pass-8!",
                role=role,
                is_verified=True,
            )
            for role in (Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        )
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Exports",
            country_of_registration="IN",
            supplier_type="manufacturer",
        )

    def make_requirement(self, **values):
        return BuyerRequirement.objects.create(
            **{
                "buyer_organisation_name": "Synthetic buyer",
                "target_market": "CN",
                "product_category": "AGRICULTURE_FOOD",
                "product_type_code": "CUMIN_SEEDS",
                "product_specifications": "Synthetic specification",
                "quantity_value": "5.00",
                "quantity_unit": "METRIC_TONNE",
                "delivery_location": "Shanghai",
                **values,
            }
        )

    @contextmanager
    def second_request(self, method, path, payload=None, user=None):
        """Commit the block's change only once the API request is waiting for it."""
        client = APIClient()
        client.force_login(user or self.analyst)
        responses, connection_ids = [], queue.Queue()

        def send():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_backend_pid()")
                    connection_ids.put(cursor.fetchone()[0])
                responses.append(
                    getattr(client, method)(
                        f"{API}/{path}", payload or {}, format="json"
                    )
                )
            finally:
                connection.close()

        thread = threading.Thread(target=send)
        with transaction.atomic():
            yield responses
            thread.start()
            self.wait_until_blocked(connection_ids.get(timeout=15))
        thread.join(timeout=30)
        self.assertEqual(len(responses), 1, "The second request did not finish.")

    def wait_until_blocked(self, connection_id):
        """Wait until this test blocks that connection. Other locks do not count."""
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_backend_pid() = ANY(pg_blocking_pids(%s))",
                    [connection_id],
                )
                if cursor.fetchone()[0]:
                    return
            time.sleep(0.02)
        self.fail("The second request never waited for the first change.")

    def test_supplier_edit_does_not_overwrite_another_edit(self):
        path = f"suppliers/{self.supplier.pk}/"
        with self.second_request(
            "patch", path, {"trade_name": "Second", "version": 1}
        ) as responses:
            Supplier.objects.update(trade_name="First", version=2)
        self.assertEqual(responses[0].status_code, 409, responses[0].content)
        self.supplier.refresh_from_db()
        self.assertEqual(
            (self.supplier.trade_name, self.supplier.version), ("First", 2)
        )

    def test_supplier_complete_and_archive_keep_version_numbers_unique(self):
        for action, expected in (
            ("complete", SupplierStatus.COMPLETE),
            ("archive", SupplierStatus.ARCHIVED),
        ):
            with self.subTest(action=action):
                # A new supplier each time: stored versions are append-only (NEW-50), so a
                # version number cannot be used twice.
                supplier = Supplier.objects.create(
                    legal_name=f"Synthetic {action}",
                    country_of_registration="IN",
                    supplier_type="manufacturer",
                )
                path = f"suppliers/{supplier.pk}/{action}/"
                with self.second_request("post", path) as responses:
                    Supplier.objects.filter(pk=supplier.pk).update(
                        trade_name="First", version=2
                    )
                self.assertEqual(responses[0].status_code, 200, responses[0].content)
                supplier.refresh_from_db()
                self.assertEqual(
                    (supplier.record_status, supplier.version), (expected, 3)
                )

    def test_supplier_complete_checks_the_latest_values(self):
        path = f"suppliers/{self.supplier.pk}/complete/"
        with self.second_request("post", path) as responses:
            Supplier.objects.update(legal_name="", version=2)
        self.assertEqual(responses[0].status_code, 400, responses[0].content)
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.record_status, SupplierStatus.DRAFT)

    def test_product_edit_does_not_overwrite_another_edit(self):
        product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic cumin",
            product_category="AGRICULTURE_FOOD",
            product_type_code="CUMIN_SEEDS",
        )
        with self.second_request(
            "patch", f"products/{product.pk}/", {"description": "Second", "version": 1}
        ) as responses:
            Product.objects.update(description="First", version=2)
        self.assertEqual(responses[0].status_code, 409, responses[0].content)
        product.refresh_from_db()
        self.assertEqual((product.description, product.version), ("First", 2))

    def test_evidence_edit_does_not_undo_a_review(self):
        evidence = EvidenceItem.objects.create(
            supplier=self.supplier,
            document_type="TEST_REPORT",
            evidence_reference="SYNTHETIC-1",
        )
        with self.second_request(
            "patch", f"evidence/{evidence.pk}/", {"document_name": "Renamed"}
        ) as responses:
            EvidenceItem.objects.update(review_status="official_source_checked")
        self.assertEqual(responses[0].status_code, 200, responses[0].content)
        evidence.refresh_from_db()
        self.assertEqual(
            (evidence.document_name, evidence.review_status),
            ("Renamed", "official_source_checked"),
        )

    def test_requirement_is_not_marked_ready_after_becoming_incomplete(self):
        requirement = self.make_requirement()
        with self.second_request(
            "post", f"requirements/{requirement.pk}/mark-ready/"
        ) as responses:
            BuyerRequirement.objects.update(product_specifications="", version=2)
        self.assertEqual(responses[0].status_code, 400, responses[0].content)
        requirement.refresh_from_db()
        self.assertEqual(
            (requirement.requirement_status, requirement.version),
            (RequirementStatus.DRAFT, 2),
        )

    def test_requirement_edit_does_not_reopen_a_closed_requirement(self):
        requirement = self.make_requirement(
            requirement_status=RequirementStatus.READY_FOR_MATCHING
        )
        with self.second_request(
            "patch", f"requirements/{requirement.pk}/", {"quantity_value": "9.00"}
        ) as responses:
            BuyerRequirement.objects.update(
                requirement_status=RequirementStatus.CLOSED, version=2
            )
        requirement.refresh_from_db()
        self.assertEqual(requirement.requirement_status, RequirementStatus.CLOSED)
        # Whether a Closed requirement may be edited at all is an open question for Adrika.
        self.assertEqual(responses[0].json()["version"], 3)

    def test_assessment_cannot_be_edited_after_it_is_submitted(self):
        assessment = ReadinessAssessment.objects.create(
            supplier=self.supplier,
            created_by=self.analyst,
            assigned_analyst=self.analyst,
            workflow_state=WorkflowState.DRAFT,
        )
        with self.second_request(
            "patch", f"assessments/{assessment.pk}/", {"submission_notes": "Late"}
        ) as responses:
            ReadinessAssessment.objects.update(workflow_state=WorkflowState.SUBMITTED)
        self.assertEqual(responses[0].status_code, 400, responses[0].content)
        self.assertEqual(responses[0].json()["code"], "invalid_transition")
        assessment.refresh_from_db()
        self.assertEqual(assessment.workflow_state, WorkflowState.SUBMITTED)

    def test_two_dispositions_get_consecutive_versions(self):
        requirement = self.make_requirement()
        now = timezone.now()
        run = MatchRun.objects.create(
            requirement=requirement,
            requirement_version=1,
            status=MatchRun.Status.COMPLETED,
            engine="synthetic",
            rules_version="synthetic",
            evaluation_date=now.date(),
            started_at=now,
            finished_at=now,
        )
        result = MatchResult.objects.create(
            run=run,
            candidate_id="synthetic-product",
            supplier_id="synthetic-supplier",
            eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
        )
        payload = {
            "match_result": str(result.pk),
            "outcome": MatchDisposition.Outcome.REJECT,
            "reason": "Second synthetic decision",
        }
        with self.second_request(
            "post", "matching/dispositions/", payload, user=self.reviewer
        ) as responses:
            locked = MatchResult.objects.select_for_update().get(pk=result.pk)
            first = MatchDisposition.objects.create(
                match_result=locked,
                outcome=MatchDisposition.Outcome.HOLD_FOR_INFORMATION,
                reason="First synthetic decision",
                actor=self.reviewer,
            )
        self.assertEqual(responses[0].status_code, 201, responses[0].content)
        second = result.dispositions.get(version=2)
        self.assertEqual(second.supersedes, first)
