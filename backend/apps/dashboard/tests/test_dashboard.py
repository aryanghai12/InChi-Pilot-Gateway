"""
M9 Dashboard summary API tests (IF-07, Baseline v2.2 SCR-01; M9-AC1 to M9-AC4).

All users and records are synthetic.
"""

import uuid
from collections import Counter
from datetime import timedelta
from decimal import Decimal

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.demand.models import BuyerRequirement, ProductCategory, RequirementStatus
from apps.matching.services.supplier_selector import latest_review_complete_assessment
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import Product, ProductStatus, Supplier, SupplierStatus

URL = "/api/v1/dashboard/summary/"
EXCLUDED_KEYS = {
    "average_readiness",
    "active_matches",
    "open_opportunities",
    "recent_matches",
}
QUEUE_ITEM_KEYS = {
    "record_id",
    "type",
    "title",
    "state",
    "state_display",
    "owner",
    "age_days",
    "updated_at",
    "action",
    "route",
}


class DashboardTestBase(TestCase):
    def setUp(self):
        self.users = {
            role: User.objects.create_user(
                email=f"dash-{role}@example.test",
                password="Synthetic-Pass-1!",
                role=role,
                is_verified=True,
            )
            for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER)
        }
        self.analyst = self.users[Role.COMMERCIAL_ANALYST]
        self.reviewer = self.users[Role.REVIEWER]
        self.last_created_at = timezone.now() - timedelta(days=1)

    def get_summary(self, role=Role.COMMERCIAL_ANALYST):
        client = APIClient()
        client.force_login(self.users[role])
        response = client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        return response.json()

    def make_supplier(self, name, record_status=SupplierStatus.DRAFT):
        return Supplier.objects.create(
            legal_name=name, country_of_registration="IN", record_status=record_status
        )

    def make_assessment(self, supplier, state, outcome=None, **kwargs):
        assessment = ReadinessAssessment.objects.create(
            supplier=supplier,
            workflow_state=state,
            readiness_outcome=outcome,
            created_by=self.analyst,
            **kwargs,
        )
        # Some clocks give two records made in a row the same time, so set the order here.
        self.last_created_at += timedelta(minutes=1)
        assessment.created_at = self.last_created_at
        ReadinessAssessment.objects.filter(pk=assessment.pk).update(
            created_at=assessment.created_at
        )
        return assessment

    def make_requirement(self, title, requirement_status):
        return BuyerRequirement.objects.create(
            buyer_organisation_name="Synthetic China Buyer",
            requirement_title=title,
            product_category=ProductCategory.ENGINEERING_GOODS,
            product_specifications="Synthetic specification",
            quantity_value=Decimal(10),
            quantity_unit="PIECES",
            delivery_location="Shanghai, China",
            requirement_status=requirement_status,
            owner=self.analyst,
            created_by=self.analyst,
        )

    @staticmethod
    def set_updated_at(obj, when):
        # updated_at is auto_now; a queryset update sets it without touching the model.
        type(obj).objects.filter(pk=obj.pk).update(updated_at=when)


class DashboardAccessTests(DashboardTestBase):
    def test_anonymous_gets_401(self):
        response = APIClient().get(URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json()["code"], "not_authenticated")

    def test_all_three_roles_get_200(self):
        for role in (Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER):
            with self.subTest(role=role):
                self.get_summary(role)

    def test_write_methods_return_405(self):
        client = APIClient()
        client.force_login(self.users[Role.PLATFORM_ADMIN])
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                response = getattr(client, method)(URL, {}, format="json")
                self.assertEqual(
                    response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
                )
                self.assertEqual(response.json()["code"], "method_not_allowed")


class DashboardSummaryTests(DashboardTestBase):
    def test_empty_database_returns_zeros_and_empty_queue(self):
        data = self.get_summary()
        for key in (
            "total_suppliers",
            "total_products",
            "assessments_needing_review",
            "open_requirements",
        ):
            self.assertEqual(data[key], 0, key)
        self.assertEqual(
            data["suppliers_by_status"], {"draft": 0, "complete": 0, "archived": 0}
        )
        self.assertEqual(
            data["assessments_by_state"], dict.fromkeys(WorkflowState.values, 0)
        )
        self.assertEqual(
            data["readiness_outcomes"], dict.fromkeys(ReadinessOutcome.values, 0)
        )
        self.assertEqual(
            data["requirements_by_status"],
            {"draft": 0, "ready_for_matching": 0, "closed": 0},
        )
        self.assertEqual(data["work_queue"], [])

    def test_scr01_exclusions_are_absent(self):
        self.make_assessment(
            self.make_supplier("S"),
            WorkflowState.REVIEW_COMPLETE,
            ReadinessOutcome.READY_FOR_MATCHING,
        )
        data = self.get_summary()
        self.assertFalse(
            EXCLUDED_KEYS & set(data), "SCR-01 excluded metrics must not be returned"
        )
        # Categorical counts only: every count is an integer, never a float or percentage.
        for group in (
            "suppliers_by_status",
            "assessments_by_state",
            "readiness_outcomes",
            "readiness_outcomes_history",
            "requirements_by_status",
        ):
            for value in data[group].values():
                self.assertIsInstance(value, int)

    def test_populated_counts_match_direct_queries(self):
        draft = self.make_supplier("Draft Supplier", SupplierStatus.DRAFT)
        complete = self.make_supplier("Complete Supplier", SupplierStatus.COMPLETE)
        archived = self.make_supplier("Archived Supplier", SupplierStatus.ARCHIVED)
        for supplier, count in ((draft, 2), (complete, 1), (archived, 3)):
            for i in range(count):
                product = Product.objects.create(
                    supplier=supplier,
                    product_name=f"P{i}",
                    product_category="Engineering Goods",
                )
            if supplier is complete:
                reviewed_product = product

        for state in (
            WorkflowState.DRAFT,
            WorkflowState.SUBMITTED,
            WorkflowState.UNDER_REVIEW,
            WorkflowState.UNDER_REVIEW,
            WorkflowState.INFORMATION_REQUIRED,
            WorkflowState.ARCHIVED,
        ):
            self.make_assessment(draft, state)
        # The same product reviewed twice: only the later outcome counts (APR-17).
        for outcome in (
            ReadinessOutcome.READY_FOR_MATCHING,
            ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE,
        ):
            self.make_assessment(
                complete, WorkflowState.REVIEW_COMPLETE, outcome
            ).linked_products.add(reviewed_product)

        self.make_requirement("Draft req", RequirementStatus.DRAFT)
        self.make_requirement("Ready req", RequirementStatus.READY_FOR_MATCHING)
        self.make_requirement("Closed req", RequirementStatus.CLOSED)

        data = self.get_summary()
        self.assertEqual(data["total_suppliers"], 2)  # archived excluded
        self.assertEqual(
            data["suppliers_by_status"], {"draft": 1, "complete": 1, "archived": 1}
        )
        self.assertEqual(
            data["total_products"], 3
        )  # products of the archived supplier excluded
        self.assertEqual(
            data["assessments_needing_review"], 3
        )  # submitted + 2 under_review
        self.assertEqual(
            data["assessments_by_state"],
            {
                "draft": 1,
                "submitted": 1,
                "under_review": 2,
                "information_required": 1,
                "review_complete": 2,
                "archived": 1,
            },
        )
        self.assertEqual(
            data["readiness_outcomes"],
            {
                "ready_for_matching": 0,
                "information_required": 0,
                "not_currently_eligible": 1,
            },
        )
        self.assertEqual(data["open_requirements"], 2)
        self.assertEqual(
            data["requirements_by_status"],
            {"draft": 1, "ready_for_matching": 1, "closed": 1},
        )

    def test_work_queue_items_order_and_actions(self):
        now = timezone.now()
        supplier = self.make_supplier("Queue Supplier")
        submitted = self.make_assessment(
            supplier, WorkflowState.SUBMITTED, submitted_by=self.analyst
        )
        under_review = self.make_assessment(
            supplier, WorkflowState.UNDER_REVIEW, reviewer=self.reviewer
        )
        info_required = self.make_assessment(
            supplier, WorkflowState.INFORMATION_REQUIRED, assigned_analyst=self.analyst
        )
        self.make_assessment(supplier, WorkflowState.DRAFT)  # not queued
        self.make_assessment(
            supplier, WorkflowState.REVIEW_COMPLETE, ReadinessOutcome.READY_FOR_MATCHING
        )  # not queued
        draft_req = self.make_requirement("Draft req", RequirementStatus.DRAFT)
        ready_req = self.make_requirement(
            "Ready req", RequirementStatus.READY_FOR_MATCHING
        )
        self.make_requirement("Closed req", RequirementStatus.CLOSED)  # not queued

        ages = {
            submitted: 5,
            under_review: 1,
            info_required: 3,
            draft_req: 4,
            ready_req: 0,
        }
        for obj, days in ages.items():
            self.set_updated_at(obj, now - timedelta(days=days, minutes=1))

        queue = self.get_summary()["work_queue"]
        self.assertEqual(
            [item["record_id"] for item in queue],
            [
                str(o.pk)
                for o in (ready_req, under_review, info_required, draft_req, submitted)
            ],
        )
        for item in queue:
            self.assertEqual(set(item), QUEUE_ITEM_KEYS)

        by_id = {item["record_id"]: item for item in queue}
        expectations = {
            submitted: (
                "readiness_assessment",
                "submitted",
                "start_review",
                "/readiness",
                5,
            ),
            under_review: (
                "readiness_assessment",
                "under_review",
                "complete_review",
                "/readiness",
                1,
            ),
            info_required: (
                "readiness_assessment",
                "information_required",
                "submit_assessment",
                "/readiness",
                3,
            ),
            draft_req: ("buyer_requirement", "draft", "mark_ready", "/requirements", 4),
            ready_req: (
                "buyer_requirement",
                "ready_for_matching",
                "ready_for_matching",
                "/requirements",
                0,
            ),
        }
        for obj, (record_type, state, action, route, age) in expectations.items():
            item = by_id[str(obj.pk)]
            self.assertEqual(
                (
                    item["type"],
                    item["state"],
                    item["action"],
                    item["route"],
                    item["age_days"],
                ),
                (record_type, state, action, route, age),
            )
        self.assertEqual(by_id[str(under_review.pk)]["owner"], self.reviewer.email)
        self.assertEqual(by_id[str(info_required.pk)]["owner"], self.analyst.email)
        self.assertEqual(
            by_id[str(ready_req.pk)]["state_display"], "Ready for matching"
        )
        self.assertEqual(by_id[str(ready_req.pk)]["title"], "Ready req")

    def test_work_queue_is_bounded_to_twenty(self):
        supplier = self.make_supplier("Bulk Supplier")
        for _ in range(15):
            self.make_assessment(supplier, WorkflowState.SUBMITTED)
        for i in range(15):
            self.make_requirement(f"Req {i}", RequirementStatus.DRAFT)
        data = self.get_summary()
        self.assertEqual(len(data["work_queue"]), 20)
        self.assertEqual(data["assessments_needing_review"], 15)
        self.assertEqual(data["open_requirements"], 15)

    def test_query_count_does_not_grow_with_queue_size(self):
        supplier = self.make_supplier("Query Supplier")
        self.make_assessment(supplier, WorkflowState.SUBMITTED)
        self.make_requirement("One", RequirementStatus.DRAFT)
        client = APIClient()
        client.force_login(self.analyst)

        with CaptureQueriesContext(connection) as small:
            client.get(URL)
        for i in range(10):
            self.make_assessment(
                supplier, WorkflowState.UNDER_REVIEW, reviewer=self.reviewer
            )
            self.make_requirement(f"More {i}", RequirementStatus.READY_FOR_MATCHING)
        with CaptureQueriesContext(connection) as large:
            client.get(URL)
        self.assertEqual(len(small.captured_queries), len(large.captured_queries))


class DashboardArchivedSupplierTests(DashboardTestBase):
    """PR #110 review: assessments of archived suppliers are excluded like their suppliers and products."""

    def test_archived_supplier_assessments_excluded_everywhere(self):
        active = self.make_supplier("Active Supplier", SupplierStatus.COMPLETE)
        archived = self.make_supplier("Archived Supplier", SupplierStatus.ARCHIVED)

        kept = {
            WorkflowState.SUBMITTED: self.make_assessment(
                active, WorkflowState.SUBMITTED
            ),
            WorkflowState.REVIEW_COMPLETE: self.make_assessment(
                active,
                WorkflowState.REVIEW_COMPLETE,
                ReadinessOutcome.READY_FOR_MATCHING,
            ),
        }
        hidden = [
            self.make_assessment(archived, WorkflowState.SUBMITTED),
            self.make_assessment(
                archived, WorkflowState.UNDER_REVIEW, reviewer=self.reviewer
            ),
            self.make_assessment(archived, WorkflowState.INFORMATION_REQUIRED),
            self.make_assessment(
                archived,
                WorkflowState.REVIEW_COMPLETE,
                ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE,
            ),
            self.make_assessment(
                archived,
                WorkflowState.REVIEW_COMPLETE,
                ReadinessOutcome.READY_FOR_MATCHING,
            ),
        ]

        for supplier, reviewed in ((active, list(kept.values())), (archived, hidden)):
            product = Product.objects.create(
                supplier=supplier,
                product_name="Synthetic product",
                product_category="AGRICULTURE_FOOD",
            )
            for assessment in reviewed:
                assessment.linked_products.add(product)

        data = self.get_summary()
        self.assertEqual(data["assessments_needing_review"], 1)
        self.assertEqual(
            data["assessments_by_state"],
            {
                **dict.fromkeys(WorkflowState.values, 0),
                "submitted": 1,
                "review_complete": 1,
            },
        )
        self.assertEqual(
            data["readiness_outcomes"],
            {
                "ready_for_matching": 1,
                "information_required": 0,
                "not_currently_eligible": 0,
            },
        )
        queue_ids = {item["record_id"] for item in data["work_queue"]}
        self.assertEqual(queue_ids, {str(kept[WorkflowState.SUBMITTED].pk)})
        self.assertFalse(queue_ids & {str(a.pk) for a in hidden})
        # Supplier figures stay consistent: archived is reported only in suppliers_by_status.
        self.assertEqual(data["total_suppliers"], 1)
        self.assertEqual(data["suppliers_by_status"]["archived"], 1)


class CurrentReadinessPerProductTests(DashboardTestBase):
    """APR-17 / NEW-35: each product counts once, by its latest Review Complete assessment."""

    def setUp(self):
        super().setUp()
        self.supplier = self.make_supplier("Reviewed Supplier", SupplierStatus.COMPLETE)
        self.a, self.b = (
            Product.objects.create(
                supplier=self.supplier,
                product_name=name,
                product_category="AGRICULTURE_FOOD",
            )
            for name in ("Product A", "Product B")
        )

    def review(self, outcome, *products, state=WorkflowState.REVIEW_COMPLETE):
        assessment = self.make_assessment(self.supplier, state, outcome)
        assessment.linked_products.set(products)
        return assessment

    def assert_outcomes(self, **expected):
        outcomes = self.get_summary()["readiness_outcomes"]
        self.assertEqual(
            outcomes, {**dict.fromkeys(ReadinessOutcome.values, 0), **expected}
        )
        # Matching must read the same current outcome for each product.
        used = Counter()
        for product in Product.objects.all():
            latest = latest_review_complete_assessment(
                product.readiness_assessments.all(), product.pk
            )
            if latest:
                used[latest.readiness_outcome] += 1
        self.assertEqual(used, Counter({k: v for k, v in expected.items() if v}))

    def test_each_product_counts_once_by_its_latest_completed_review(self):
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a, self.b)
        self.assert_outcomes(ready_for_matching=2)

        self.review(ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE, self.a)
        self.assert_outcomes(ready_for_matching=1, not_currently_eligible=1)

        # Newer work that is not a completed review changes nothing.
        self.review(None, self.a, state=WorkflowState.DRAFT)
        self.review(None, self.b, state=WorkflowState.UNDER_REVIEW)
        self.assert_outcomes(ready_for_matching=1, not_currently_eligible=1)

    def test_the_newest_created_review_wins_even_if_an_older_one_was_edited_later(self):
        older = self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        older.reviewer_notes = "Edited later"
        older.save()
        self.assert_outcomes(ready_for_matching=1)

    def test_a_review_without_products_is_not_counted(self):
        self.review(ReadinessOutcome.READY_FOR_MATCHING)
        self.assert_outcomes()
        self.assert_history()

    def assert_history(self, **expected):
        self.assertEqual(
            self.get_summary()["readiness_outcomes_history"],
            {**dict.fromkeys(ReadinessOutcome.values, 0), **expected},
        )

    def test_history_counts_only_the_reviews_before_the_latest_one(self):
        self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a, self.b)
        self.assert_history()

        self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.assert_history(information_required=1)

        # One earlier review of two products counts for each; B still has only its latest.
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        self.assert_history(information_required=2)
        self.assert_outcomes(ready_for_matching=1, information_required=1)

        # Work that is not a completed review is neither current status nor history. An
        # archived assessment keeps its outcome but is no longer Review Complete.
        self.review(
            ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE,
            self.a,
            state=WorkflowState.ARCHIVED,
        )
        self.review(None, self.a, state=WorkflowState.DRAFT)
        self.review(None, self.b, state=WorkflowState.UNDER_REVIEW)
        self.assert_history(information_required=2)

    def test_history_keeps_each_earlier_outcome_under_its_own_name(self):
        for outcome in ReadinessOutcome.values:
            with self.subTest(outcome=outcome):
                product = Product.objects.create(
                    supplier=self.supplier,
                    product_name=f"Product {outcome}",
                    product_category="AGRICULTURE_FOOD",
                )
                before = self.get_summary()["readiness_outcomes_history"]
                self.review(outcome, product)
                self.review(ReadinessOutcome.READY_FOR_MATCHING, product)
                self.assert_history(**{**before, outcome: before[outcome] + 1})

    def test_history_counts_a_mix_of_outcomes(self):
        self.review(ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE, self.a, self.b)
        self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a, self.b)
        self.review(ReadinessOutcome.NOT_CURRENTLY_ELIGIBLE, self.a)
        self.assert_history(
            ready_for_matching=1, information_required=1, not_currently_eligible=2
        )
        self.assert_outcomes(ready_for_matching=1, not_currently_eligible=1)

    def test_an_older_review_edited_later_stays_in_history(self):
        older = self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        older.reviewer_notes = "Edited later"
        older.save()
        self.assert_history(information_required=1)
        self.assert_outcomes(ready_for_matching=1)

    def test_the_higher_version_is_current_when_created_at_is_equal(self):
        higher = self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        lower = self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        for assessment, version in ((higher, 3), (lower, 2)):
            ReadinessAssessment.objects.filter(pk=assessment.pk).update(
                created_at=higher.created_at, version=version
            )
        self.assert_history(information_required=1)
        self.assert_outcomes(ready_for_matching=1)

    def test_a_full_tie_gives_the_same_answer_whatever_was_saved_first(self):
        low, high = uuid.UUID(int=1), uuid.UUID(int=2)
        outcomes = {
            low: ReadinessOutcome.INFORMATION_REQUIRED,
            high: ReadinessOutcome.READY_FOR_MATCHING,
        }
        for saved_first, saved_second in ((low, high), (high, low)):
            with self.subTest(saved_first=saved_first):
                ReadinessAssessment.objects.all().delete()
                for pk in (saved_first, saved_second):
                    self.make_assessment(
                        self.supplier,
                        WorkflowState.REVIEW_COMPLETE,
                        outcomes[pk],
                        id=pk,
                    ).linked_products.add(self.a)
                ReadinessAssessment.objects.update(created_at=timezone.now(), version=1)
                self.assert_outcomes(ready_for_matching=1)
                self.assert_history(information_required=1)

    def test_history_excludes_archived_suppliers(self):
        self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        self.assert_history(information_required=1)
        self.supplier.record_status = SupplierStatus.ARCHIVED
        self.supplier.save()
        self.assert_history()

    def test_archived_product_is_excluded_from_readiness_and_history(self):
        self.review(ReadinessOutcome.INFORMATION_REQUIRED, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.a)
        self.review(ReadinessOutcome.READY_FOR_MATCHING, self.b)

        before = self.get_summary()
        self.assertEqual(before["readiness_outcomes"]["ready_for_matching"], 2)
        self.assertEqual(
            before["readiness_outcomes_history"]["information_required"], 1
        )

        self.a.record_status = ProductStatus.ARCHIVED
        self.a.save()

        after = self.get_summary()
        self.assertEqual(
            after["readiness_outcomes"],
            {
                "ready_for_matching": 1,
                "information_required": 0,
                "not_currently_eligible": 0,
            },
        )
        self.assertEqual(
            after["readiness_outcomes_history"],
            dict.fromkeys(ReadinessOutcome.values, 0),
        )
