"""
M10 Audit history read API tests (IF-06 read side, Baseline v2.2 SCR-07; M10-AC2 to M10-AC4).

Role scoping (D-09, approved as built, APR-02): Platform Admin sees every event; Commercial Analyst and
Reviewer see only business-record events, never login / user / access_control events.

All users and records are synthetic.
"""

from datetime import UTC, datetime, timedelta

from django.apps import apps as django_apps
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.accounts.policy import BUSINESS_AUDIT_OBJECT_TYPES
from apps.audit.models import AuditEvent

LIST_URL = "/api/v1/audit/events/"
BUSINESS_TYPES = [
    "supplier",
    "product",
    "evidenceitem",
    "readinessassessment",
    "assessmentevidence",
    "buyerrequirement",
]
AUTH_TYPES = ["login", "user", "access_control"]
EXPECTED_FIELDS = {
    "id",
    "timestamp",
    "actor",
    "actor_email",
    "actor_role",
    "action",
    "object_type",
    "object_id",
    "outcome",
    "reason",
    "changes",
    "correlation_id",
    "user_email",
    "event_type",
    "summary",
}


class AuditApiTestBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="audit-admin@example.test",
            password="Synthetic-Pass-1!",
            role=Role.PLATFORM_ADMIN,
            is_verified=True,
        )
        self.reviewer = User.objects.create_user(
            email="audit-reviewer@example.test",
            password="Synthetic-Pass-2!",
            role=Role.REVIEWER,
            is_verified=True,
        )
        self.analyst = User.objects.create_user(
            email="audit-analyst@example.test",
            password="Synthetic-Pass-3!",
            role=Role.COMMERCIAL_ANALYST,
            is_verified=True,
        )
        self.base = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)

    def client_as(self, user):
        client = APIClient()
        client.force_login(user)
        return client

    def event(
        self,
        *,
        days=0,
        actor=None,
        action="update",
        object_type="supplier",
        object_id="obj-1",
        outcome="success",
        reason="Synthetic event",
        changes=None,
    ):
        return AuditEvent.objects.create(
            actor=actor,
            action=action,
            object_type=object_type,
            object_id=object_id,
            outcome=outcome,
            reason=reason,
            changes=changes or {},
            timestamp=self.base + timedelta(days=days),
        )

    def list_ids(self, query="", user=None):
        response = self.client_as(user or self.reviewer).get(f"{LIST_URL}{query}")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        return [row["id"] for row in response.json()["results"]]


class AuditAccessTests(AuditApiTestBase):
    def test_anonymous_gets_401(self):
        response = APIClient().get(LIST_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.json()["code"], "not_authenticated")

    def test_all_three_roles_get_200_on_business_events(self):
        event = self.event()
        for user in (self.admin, self.analyst, self.reviewer):
            with self.subTest(role=user.role):
                client = self.client_as(user)
                self.assertEqual(client.get(LIST_URL).status_code, status.HTTP_200_OK)
                self.assertEqual(
                    client.get(f"{LIST_URL}{event.pk}/").status_code, status.HTTP_200_OK
                )

    def test_write_methods_return_405_and_event_is_unchanged(self):
        # M10-AC2: no create, update or delete path through the API.
        event = self.event(reason="Original reason")
        client = self.client_as(self.admin)
        attempts = [
            ("post", LIST_URL),
            ("put", f"{LIST_URL}{event.pk}/"),
            ("patch", f"{LIST_URL}{event.pk}/"),
            ("delete", f"{LIST_URL}{event.pk}/"),
        ]
        for method, url in attempts:
            with self.subTest(method=method):
                response = getattr(client, method)(
                    url, {"reason": "Tampered"}, format="json"
                )
                self.assertEqual(
                    response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
                )
                self.assertEqual(response.json()["code"], "method_not_allowed")
        event.refresh_from_db()
        self.assertEqual(event.reason, "Original reason")
        self.assertEqual(AuditEvent.objects.filter(reason="Tampered").count(), 0)


class AuditListTests(AuditApiTestBase):
    def test_newest_first_and_paginated_25(self):
        events = [self.event(days=-i, object_id=f"obj-{i}") for i in range(30)]
        response = self.client_as(self.reviewer).get(LIST_URL)
        body = response.json()
        self.assertEqual(body["count"], 30)
        self.assertEqual(len(body["results"]), 25)
        self.assertIsNotNone(body["next"])
        self.assertEqual(body["results"][0]["id"], str(events[0].pk))  # newest
        timestamps = [row["timestamp"] for row in body["results"]]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))

        page2 = self.client_as(self.reviewer).get(f"{LIST_URL}?page=2").json()
        self.assertEqual(len(page2["results"]), 5)
        self.assertEqual(page2["results"][-1]["id"], str(events[-1].pk))  # oldest

    def test_exact_filters(self):
        # record_event() always stores object_type lower-cased; the query parameter is case-insensitive.
        target = self.event(
            action="Verify",
            object_type="evidenceitem",
            object_id="ev-9",
            outcome="success",
        )
        self.event(
            action="update", object_type="supplier", object_id="ev-9", outcome="failure"
        )
        self.event(
            action="verify",
            object_type="evidenceitem",
            object_id="other",
            outcome="denied",
        )

        self.assertEqual(
            self.list_ids("?object_id=ev-9&object_type=EvidenceItem"), [str(target.pk)]
        )
        self.assertEqual(len(self.list_ids("?action=VERIFY")), 2)
        self.assertEqual(len(self.list_ids("?outcome=Failure")), 1)
        self.assertEqual(len(self.list_ids("?object_type=SUPPLIER")), 1)
        self.assertEqual(self.list_ids("?object_id=missing"), [])

    def test_actor_filter_by_uuid_and_email(self):
        mine = self.event(actor=self.admin)
        self.event(actor=self.reviewer)
        self.event(actor=None, action="login", outcome="failure")
        self.assertEqual(self.list_ids(f"?actor={self.admin.pk}"), [str(mine.pk)])
        self.assertEqual(
            self.list_ids("?actor=AUDIT-ADMIN@example.test"), [str(mine.pk)]
        )
        self.assertEqual(self.list_ids("?actor=nobody@example.test"), [])

    def test_date_range_filters(self):
        early = self.event(days=-5)
        middle = self.event(days=0)
        late = self.event(days=5)
        self.assertEqual(
            self.list_ids("?date_from=2026-11-20"), [str(late.pk), str(middle.pk)]
        )
        self.assertEqual(
            self.list_ids("?date_to=2026-11-20"), [str(middle.pk), str(early.pk)]
        )
        self.assertEqual(
            self.list_ids("?date_from=2026-11-20&date_to=2026-11-20"), [str(middle.pk)]
        )
        # Datetime bounds (naive values are UTC).
        self.assertEqual(
            self.list_ids("?date_from=2026-11-20T12:00:01"), [str(late.pk)]
        )
        self.assertEqual(
            self.list_ids("?date_to=2026-11-20T12:00:00Z"),
            [str(middle.pk), str(early.pk)],
        )

    def test_invalid_dates_return_400(self):
        client = self.client_as(self.reviewer)
        cases = [
            ("?date_from=not-a-date", "date_from"),
            ("?date_to=2026-13-01", "date_to"),
            ("?date_from=2026-02-30", "date_from"),
            ("?date_from=2026-11-21&date_to=2026-11-20", "date_to"),
        ]
        for query, field in cases:
            with self.subTest(query=query):
                response = client.get(f"{LIST_URL}{query}")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(response.json()["code"], "validation_error")
                self.assertIn(field, response.json()["field_errors"])

    def test_search(self):
        hit = self.event(reason="Reviewer requested CR-09 clarification")
        self.event(reason="Supplier record updated.")
        by_actor = self.event(actor=self.admin, reason="Unrelated")
        self.assertEqual(self.list_ids("?search=clarification"), [str(hit.pk)])
        self.assertEqual(self.list_ids("?search=audit-admin"), [str(by_actor.pk)])


class AuditDetailTests(AuditApiTestBase):
    def test_detail_fields_and_frontend_aliases(self):
        event = self.event(
            actor=self.reviewer,
            action="verify",
            object_type="evidenceitem",
            object_id="ev-1",
            reason="Checked official source",
            changes={
                "review_status": {
                    "before": "unreviewed",
                    "after": "official_source_checked",
                }
            },
        )
        body = self.client_as(self.admin).get(f"{LIST_URL}{event.pk}/").json()
        self.assertEqual(set(body), EXPECTED_FIELDS)
        self.assertEqual(body["actor"], str(self.reviewer.pk))
        self.assertEqual(body["actor_email"], self.reviewer.email)
        self.assertEqual(body["actor_role"], Role.REVIEWER)
        self.assertEqual(body["user_email"], self.reviewer.email)
        self.assertEqual(body["event_type"], "evidenceitem.verify")
        self.assertEqual(body["summary"], "Checked official source")
        self.assertEqual(
            body["changes"]["review_status"]["after"], "official_source_checked"
        )

    def test_system_event_without_actor(self):
        event = self.event(
            actor=None,
            action="login",
            object_type="login",
            object_id="unknown",
            outcome="failure",
        )
        body = self.client_as(self.admin).get(f"{LIST_URL}{event.pk}/").json()
        self.assertIsNone(body["actor"])
        self.assertIsNone(body["actor_email"])
        self.assertIsNone(body["actor_role"])
        self.assertIsNone(body["user_email"])
        self.assertEqual(body["event_type"], "login.login")

    def test_no_account_secrets_exposed(self):
        # M10-AC3: only id, email and role of the actor are serialised.
        event = self.event(actor=self.admin)
        body = self.client_as(self.reviewer).get(f"{LIST_URL}{event.pk}/").json()
        serialized = str(body)
        self.assertNotIn(self.admin.password, serialized)
        for key in ("password", "verification_token", "is_superuser", "last_login"):
            self.assertNotIn(key, serialized)

    def test_unknown_id_returns_404(self):
        response = self.client_as(self.reviewer).get(
            f"{LIST_URL}00000000-0000-0000-0000-000000000000/"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AuditRoleScopingTests(AuditApiTestBase):
    """Review items 2 and 3 (PR #110): non-admins see business-record history only."""

    def setUp(self):
        super().setUp()
        self.business = {
            object_type: self.event(
                object_type=object_type, object_id=f"{object_type}-1", days=-i
            )
            for i, object_type in enumerate(BUSINESS_TYPES)
        }
        self.auth = {
            "login": self.event(
                object_type="login",
                object_id="someone@example.test",
                action="login",
                outcome="failure",
                changes={"attempted_email": "someone@example.test"},
                days=1,
            ),
            "user": self.event(
                object_type="user",
                object_id=str(self.analyst.pk),
                action="admin_update",
                days=2,
            ),
            "access_control": self.event(
                object_type="access_control",
                object_id="/api/v1/auth/users/",
                action="denied",
                outcome="denied",
                days=3,
            ),
        }

    def assert_business_only(self, user):
        client = self.client_as(user)
        body = client.get(LIST_URL).json()
        self.assertEqual(body["count"], len(BUSINESS_TYPES))
        self.assertEqual(
            {row["object_type"] for row in body["results"]}, set(BUSINESS_TYPES)
        )
        for object_type, event in self.business.items():
            with self.subTest(role=user.role, visible=object_type):
                self.assertEqual(
                    client.get(f"{LIST_URL}{event.pk}/").status_code, status.HTTP_200_OK
                )
        for object_type, event in self.auth.items():
            with self.subTest(role=user.role, hidden=object_type):
                filtered = client.get(f"{LIST_URL}?object_type={object_type}")
                self.assertEqual(filtered.status_code, status.HTTP_200_OK)
                self.assertEqual(filtered.json()["count"], 0)
                self.assertEqual(filtered.json()["results"], [])
                self.assertEqual(
                    client.get(f"{LIST_URL}{event.pk}/").status_code,
                    status.HTTP_404_NOT_FOUND,
                )
        # Hidden events cannot leak through search, actor or outcome filters either.
        for query in (
            "?search=someone",
            "?outcome=denied",
            "?action=login",
            "?object_id=/api/v1/auth/users/",
        ):
            with self.subTest(role=user.role, query=query):
                self.assertEqual(client.get(f"{LIST_URL}{query}").json()["count"], 0)

    def test_commercial_analyst_sees_business_events_only(self):
        self.assert_business_only(self.analyst)

    def test_reviewer_sees_business_events_only(self):
        self.assert_business_only(self.reviewer)

    def test_platform_admin_sees_all_events(self):
        client = self.client_as(self.admin)
        body = client.get(LIST_URL).json()
        self.assertEqual(body["count"], len(BUSINESS_TYPES) + len(AUTH_TYPES))
        self.assertEqual(
            {row["object_type"] for row in body["results"]},
            set(BUSINESS_TYPES) | set(AUTH_TYPES),
        )
        for object_type, event in self.auth.items():
            with self.subTest(visible=object_type):
                self.assertEqual(
                    client.get(f"{LIST_URL}?object_type={object_type}").json()["count"],
                    1,
                )
                detail = client.get(f"{LIST_URL}{event.pk}/")
                self.assertEqual(detail.status_code, status.HTTP_200_OK)
                self.assertEqual(detail.json()["object_type"], object_type)

    def test_allowlist_covers_every_business_model(self):
        # Guard against drift: every model in the business apps must be in the allowlist,
        # using the object_type record_event() writes (lower-cased class name).
        for label in ("registry", "readiness", "demand"):
            for model in django_apps.get_app_config(label).get_models():
                with self.subTest(model=model.__name__):
                    self.assertIn(model.__name__.lower(), BUSINESS_AUDIT_OBJECT_TYPES)
        self.assertFalse(set(AUTH_TYPES) & set(BUSINESS_AUDIT_OBJECT_TYPES))


class AuditPaginationStabilityTests(AuditApiTestBase):
    def test_identical_timestamps_are_ordered_by_id_across_pages(self):
        events = [
            self.event(object_id=f"same-{i}") for i in range(27)
        ]  # all at self.base
        expected = sorted((str(e.pk) for e in events), reverse=True)
        client = self.client_as(self.reviewer)
        page1 = [row["id"] for row in client.get(LIST_URL).json()["results"]]
        page2 = [
            row["id"] for row in client.get(f"{LIST_URL}?page=2").json()["results"]
        ]
        self.assertEqual(len(page1), 25)
        self.assertEqual(len(page2), 2)
        self.assertFalse(set(page1) & set(page2))
        self.assertEqual(page1 + page2, expected)
        # Repeated requests return the same order.
        self.assertEqual(
            [row["id"] for row in client.get(LIST_URL).json()["results"]], page1
        )
