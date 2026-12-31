"""Week 6 QA: feature-set regression and defect retest.

Owner: Harish Pal (QA). Runs through real Django URLs, middleware, session
authentication and CSRF (DRF APIClient), against a disposable test database.

Coverage, derived from what exists on main (not from the full M1-M11 plan):
* the implemented priority journey: sign-in -> supplier -> product -> readiness
  submit/review -> buyer requirement ready -> stored records through the real
  matching engine -> dashboard reconciliation -> audit trace -> sign-out;
* role permissions (three-role policy, D-22 and D-09), denied paths with
  unchanged state and a preserved session;
* validation, error envelopes, optimistic concurrency and data consistency;
* retests of previously reported defects (QA-00x, ISSUES.md) as ordinary
  assertions of the documented expected behaviour.

Matching and disposition use the persisted API with in-process engine transport.
The three pilot roles follow APR-01 and APR-02. M8 is Phase 2 (D-24).
"""

from __future__ import annotations

import secrets
import uuid
from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from rest_framework.test import APIClient
from test_week5_matching import InProcessEngineClient

from ai_matching.core.constants import RULES_VERSION
from ai_matching.main import app as engine_app
from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement
from apps.matching.integrations.ai_engine_client import AIEngineClient
from apps.matching.models import MatchDisposition, MatchResult, MatchRun
from apps.readiness.models import ReadinessAssessment
from apps.registry.models import EvidenceItem, Product, Supplier

pytestmark = pytest.mark.django_db

API = "/api/v1"
MANDATORY = ["CR-01", "CR-02", "CR-04", *[f"CR-{i:02d}" for i in range(6, 19)]]
ENVELOPE = {"code", "message"}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def people(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    users = {}
    for name, role in (
        ("analyst", Role.COMMERCIAL_ANALYST),
        ("reviewer", Role.REVIEWER),
        ("admin", Role.PLATFORM_ADMIN),
    ):
        password = secrets.token_urlsafe(24)
        user = User.objects.create_user(
            email=f"qa-w6-{name}-{uuid.uuid4().hex[:8]}@example.test",
            password=password,
            role=role,
            is_verified=True,
        )
        user.raw_password = password
        users[name] = user
    return users


def as_user(user, csrf=False):
    client = APIClient(enforce_csrf_checks=csrf)
    if user is not None:
        client.force_login(user)
    return client


def real_login(user):
    """Sign in through the real CSRF + login endpoints (no force_login)."""
    client = APIClient(enforce_csrf_checks=True)
    assert client.get(f"{API}/auth/csrf/").status_code == 200
    token = client.cookies["csrftoken"].value
    response = client.post(
        f"{API}/auth/login/",
        {"email": user.email, "password": user.raw_password},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 200, response.content
    client.credentials(HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
    return client


def answers():
    data = {key: {"response": "Synthetic response"} for key in MANDATORY}
    data["CR-05"] = {"response": "None"}
    data["CR-18"] = {"response": "Confirmed", "is_limitation_declared": True}
    return data


@pytest.fixture
def seeded(people):
    supplier = Supplier.objects.create(
        legal_name="Synthetic W6 Supplier",
        country_of_registration="IN",
        created_by=people["analyst"],
    )
    product = Product.objects.create(
        supplier=supplier,
        product_name="Synthetic W6 Valve",
        product_category="Engineering Goods",
        price_min=Decimal(10),
        price_max=Decimal(20),
        currency="USD",
    )
    return supplier, product


@pytest.fixture
def engine_client():
    with TestClient(engine_app, raise_server_exceptions=False) as client:
        yield InProcessEngineClient(client)


# ---------------------------------------------------------------------------
# R1. Priority journey regression (M1-M5, M6 engine integration, M9, M10)
# ---------------------------------------------------------------------------


def test_w6_r1_priority_journey_end_to_end(people, engine_client):
    analyst = real_login(people["analyst"])
    reviewer = real_login(people["reviewer"])
    admin = real_login(people["admin"])
    assert analyst.get(f"{API}/auth/me/").json()["role"] == Role.COMMERCIAL_ANALYST

    # Supplier: draft -> complete (M2)
    created = analyst.post(
        f"{API}/suppliers/",
        {
            "legal_name": "Synthetic Journey Exports",
            "country_of_registration": "IN",
            "supplier_type": "manufacturer",
        },
        format="json",
    )
    assert created.status_code == 201, created.content
    supplier_id = created.json()["id"]
    completed = analyst.post(
        f"{API}/suppliers/{supplier_id}/complete/", {}, format="json"
    )
    assert completed.status_code == 200, completed.content
    assert completed.json()["supplier"]["record_status"] == "complete"

    # Product linked to the supplier (M3)
    product = analyst.post(
        f"{API}/products/",
        {
            "supplier": supplier_id,
            "product_name": "Synthetic food ingredient",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "description": "Synthetic food ingredient description",
            "origin": "IN",
            "moq_value": "100.00",
            "moq_unit": "PIECES",
            "capacity_quantity": "2000",
            "capacity_unit": "PIECES",
            "capacity_period": "MONTH",
            "price_min": "10.00",
            "price_max": "20.00",
            "currency": "USD",
            "lead_time_value": 30,
            "lead_time_unit": "DAYS",
        },
        format="json",
    )
    assert product.status_code == 201, product.content
    product_id = product.json()["id"]

    # Readiness: create -> submit -> start-review -> complete-review (M4)
    assessment = analyst.post(
        f"{API}/assessments/",
        {
            "supplier": supplier_id,
            "linked_products": [product_id],
            "answers": answers(),
        },
        format="json",
    )
    assert assessment.status_code == 201, assessment.content
    assessment_id = assessment.json()["id"]
    assert (
        analyst.post(
            f"{API}/assessments/{assessment_id}/submit/", {}, format="json"
        ).status_code
        == 200
    )
    assert (
        reviewer.post(
            f"{API}/assessments/{assessment_id}/start-review/", {}, format="json"
        ).status_code
        == 200
    )
    reviewed = reviewer.post(
        f"{API}/assessments/{assessment_id}/complete-review/",
        {
            "readiness_outcome": "ready_for_matching",
            "reviewer_notes": "Synthetic review note.",
        },
        format="json",
    )
    assert reviewed.status_code == 200, reviewed.content
    assert reviewed.json()["workflow_state"] == "review_complete"

    # Buyer requirement: draft -> ready for matching (M5)
    requirement = analyst.post(
        f"{API}/requirements/",
        {
            "buyer_organisation_name": "Synthetic Journey Buyer",
            "requirement_title": "Synthetic food ingredients",
            "target_market": "CN",
            "product_category": "Agriculture and Food",
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "Synthetic food ingredient specification",
            "quantity_value": "1000",
            "quantity_unit": "PIECES",
            "delivery_location": "Shanghai, China",
            "mandatory_criteria": [
                {
                    "criterion_key": "moq",
                    "operator": "lte",
                    "value": {"value": 500, "unit": "PIECES"},
                },
            ],
            "preferred_criteria": [],
        },
        format="json",
    )
    assert requirement.status_code == 201, requirement.content
    requirement_id = requirement.json()["id"]
    ready = analyst.post(
        f"{API}/requirements/{requirement_id}/mark-ready/", {}, format="json"
    )
    assert ready.status_code == 200, ready.content

    # M6/M7 via authenticated HTTP, with the real engine in process.
    assessment_record = ReadinessAssessment.objects.get(pk=assessment_id)
    requirement_record = BuyerRequirement.objects.get(pk=requirement_id)
    with patch.object(AIEngineClient, "from_environment", return_value=engine_client):
        response = analyst.post(
            f"{API}/matching/runs/", {"requirement_id": requirement_id}, format="json"
        )
    assert response.status_code == 201, response.content
    run = MatchRun.objects.get(pk=response.json()["id"])
    assert run.status == "completed"
    result = run.results.get()
    assert result.candidate_id == product_id
    assert result.eligibility_result == "INFORMATION_REQUIRED"
    findings = {
        item["criterion_key"]: item["outcome"] for item in result.mandatory_findings
    }
    assert findings["specification_text"] == "UNKNOWN"
    assert findings["requested_quantity_vs_capacity"] == "PASS"
    assert findings["moq"] == "PASS"
    assert result.assessment_id == assessment_id
    assert result.assessment_version == assessment_record.version
    assert result.readiness_outcome == "ready_for_matching"
    assert run.rules_version == RULES_VERSION
    assert run.requirement_version == requirement_record.version

    # M7 requires a human decision and prevents acceptance with missing information.
    assert not MatchDisposition.objects.exists()
    url = f"{API}/matching/dispositions/"
    payload = {
        "match_result": str(result.pk),
        "outcome": "ACCEPT_FOR_FOLLOW_UP",
        "reason": "Synthetic specifications need clarification",
    }
    assert reviewer.post(url, payload, format="json").status_code == 400
    payload["outcome"] = "HOLD_FOR_INFORMATION"
    assert analyst.post(url, payload, format="json").status_code == 403
    assert not MatchDisposition.objects.exists()
    held = reviewer.post(url, payload, format="json")
    assert held.status_code == 201, held.content
    decision = MatchDisposition.objects.get()
    assert decision.match_result == result and decision.actor == people["reviewer"]
    assert (
        decision.outcome == payload["outcome"] and decision.reason == payload["reason"]
    )
    assert AuditEvent.objects.filter(
        object_type="matchdisposition",
        object_id=str(decision.pk),
        actor=decision.actor,
        reason=decision.reason,
    ).exists()

    # Dashboard reconciles with the database (M9-AC1/AC3)
    summary = analyst.get(f"{API}/dashboard/summary/")
    assert summary.status_code == 200
    body = summary.json()
    assert (
        body["total_suppliers"]
        == Supplier.objects.exclude(record_status="archived").count()
    )
    assert (
        body["total_products"]
        == Product.objects.exclude(supplier__record_status="archived").count()
    )
    assert (
        body["open_requirements"]
        == BuyerRequirement.objects.filter(
            requirement_status__in=["draft", "ready_for_matching"]
        ).count()
    )
    assert body["assessments_by_state"]["review_complete"] == 1
    assert body["readiness_outcomes"]["ready_for_matching"] == 1

    # Audit trace of every material step (M10-AC1)
    trail = {
        (e["object_id"], e["action"])
        for e in analyst.get(f"{API}/audit/events/", {"page_size": 100}).json()[
            "results"
        ]
    }
    for expected in (
        (supplier_id, "create"),
        (supplier_id, "complete"),
        (product_id, "create"),
        (assessment_id, "submit"),
        (assessment_id, "start_review"),
        (assessment_id, "review"),
        (requirement_id, "mark_ready"),
        (str(run.pk), "match_run"),
    ):
        assert expected in trail, expected
    # The three real sign-ins are auditable by the Platform Admin only (M10-AC3/AC4).
    admin_logins = admin.get(f"{API}/audit/events/", {"action": "login"}).json()[
        "results"
    ]
    assert len(admin_logins) >= 3
    assert (
        analyst.get(f"{API}/audit/events/", {"action": "login"}).json()["results"] == []
    )

    # Sign-out ends the session (M1-AC2)
    assert analyst.post(f"{API}/auth/logout/", {}, format="json").status_code in (
        200,
        204,
    )
    assert analyst.get(f"{API}/auth/me/").status_code == 401


# ---------------------------------------------------------------------------
# R2. Role permissions: denied paths change nothing and keep the session
# ---------------------------------------------------------------------------


def test_w6_r2_pilot_roles(people):
    assert set(Role.values) == {
        Role.COMMERCIAL_ANALYST,
        Role.REVIEWER,
        Role.PLATFORM_ADMIN,
    }
    assert {user.role for user in people.values()} == set(Role.values)


DENIED_WRITES = [
    (
        "reviewer",
        "post",
        "/suppliers/",
        {"legal_name": "X", "country_of_registration": "IN"},
        Supplier,
    ),
    (
        "admin",
        "post",
        "/suppliers/",
        {"legal_name": "X", "country_of_registration": "IN"},
        Supplier,
    ),
    (
        "reviewer",
        "post",
        "/requirements/",
        {"buyer_organisation_name": "X"},
        BuyerRequirement,
    ),
    (
        "admin",
        "post",
        "/requirements/",
        {"buyer_organisation_name": "X"},
        BuyerRequirement,
    ),
    ("reviewer", "post", "/evidence/", {"document_type": "X"}, EvidenceItem),
    ("reviewer", "post", "/assessments/", {"answers": {}}, ReadinessAssessment),
]


@pytest.mark.parametrize("role, method, path, payload, model", DENIED_WRITES)
def test_w6_r2_role_denied_write_is_403_unchanged_and_session_kept(
    people, seeded, role, method, path, payload, model
):
    supplier, _product = seeded
    payload = {**payload}
    if model in (EvidenceItem, ReadinessAssessment):
        payload["supplier"] = str(supplier.pk)
    before = model.objects.count()
    client = as_user(people[role])
    response = getattr(client, method)(f"{API}{path}", payload, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"
    assert model.objects.count() == before
    assert client.get(f"{API}/auth/me/").status_code == 200


@pytest.mark.parametrize(
    "role, path, expected",
    [
        ("analyst", "/dashboard/summary/", 200),
        ("reviewer", "/dashboard/summary/", 200),
        ("admin", "/dashboard/summary/", 200),
        (None, "/dashboard/summary/", 401),
        ("analyst", "/audit/events/", 200),
        ("reviewer", "/audit/events/", 200),
        ("admin", "/audit/events/", 200),
        (None, "/audit/events/", 401),
        (None, "/suppliers/", 401),
        (None, "/requirements/", 401),
        (None, "/assessments/", 401),
        ("analyst", "/auth/users/", 403),
        ("reviewer", "/auth/users/", 403),
        ("admin", "/auth/users/", 200),
    ],
)
def test_w6_r2_read_access_matrix(people, role, path, expected):
    client = as_user(people[role] if role else None)
    response = client.get(f"{API}{path}")
    assert response.status_code == expected
    if expected >= 400:
        assert ENVELOPE <= set(response.json())


def test_w6_r2_reviewer_cannot_review_own_submission(people, seeded):
    supplier, product = seeded
    assessment = ReadinessAssessment.objects.create(
        supplier=supplier,
        answers=answers(),
        created_by=people["reviewer"],
        workflow_state="submitted",
        submitted_by=people["reviewer"],
    )
    assessment.linked_products.add(product)
    response = as_user(people["reviewer"]).post(
        f"{API}/assessments/{assessment.pk}/start-review/", {}, format="json"
    )
    assert response.status_code in (400, 403)
    assessment.refresh_from_db()
    assert assessment.workflow_state == "submitted"


# ---------------------------------------------------------------------------
# R3. Audit history: role scoping and immutability (M10)
# ---------------------------------------------------------------------------


def test_w6_r3_login_events_hidden_from_non_admin_list_and_detail(people):
    real_login(people["analyst"])
    event = AuditEvent.objects.filter(action="login", object_type="user").latest(
        "timestamp"
    )
    analyst = as_user(people["analyst"])
    listed = analyst.get(f"{API}/audit/events/", {"action": "login"}).json()["results"]
    assert listed == []
    assert analyst.get(f"{API}/audit/events/{event.pk}/").status_code == 404
    admin_view = as_user(people["admin"]).get(f"{API}/audit/events/{event.pk}/")
    assert admin_view.status_code == 200
    assert people["analyst"].raw_password not in str(admin_view.json())


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_w6_r3_audit_api_is_read_only(people, seeded, method):
    supplier, _ = seeded
    event = AuditEvent.objects.create(
        action="create", object_type="supplier", object_id=str(supplier.pk)
    )
    url = (
        f"{API}/audit/events/"
        if method == "post"
        else f"{API}/audit/events/{event.pk}/"
    )
    response = getattr(as_user(people["admin"]), method)(
        url, {"action": "tampered"}, format="json"
    )
    assert response.status_code == 405
    event.refresh_from_db()
    assert event.action == "create"


def test_w6_r3_audit_date_filter_validation(people):
    client = as_user(people["admin"])
    assert (
        client.get(f"{API}/audit/events/", {"date_from": "not-a-date"}).status_code
        == 400
    )
    assert (
        client.get(
            f"{API}/audit/events/", {"date_from": "2026-12-02", "date_to": "2026-12-01"}
        ).status_code
        == 400
    )


# ---------------------------------------------------------------------------
# R4. Dashboard: definitions, archived exclusion, no forbidden metrics (M9)
# ---------------------------------------------------------------------------


def test_w6_r4_dashboard_excludes_archived_supplier_everywhere(people, seeded):
    supplier, _product = seeded
    assessment = ReadinessAssessment.objects.create(
        supplier=supplier,
        answers=answers(),
        created_by=people["analyst"],
        workflow_state="submitted",
    )
    client = as_user(people["analyst"])
    before = client.get(f"{API}/dashboard/summary/").json()
    assert before["total_products"] == 1 and before["assessments_needing_review"] == 1
    assert (
        client.post(
            f"{API}/suppliers/{supplier.pk}/archive/", {}, format="json"
        ).status_code
        == 200
    )
    after = client.get(f"{API}/dashboard/summary/").json()
    assert after["total_suppliers"] == before["total_suppliers"] - 1
    assert after["total_products"] == 0
    assert after["assessments_needing_review"] == 0
    assert after["suppliers_by_status"]["archived"] == 1
    assert str(assessment.pk) not in {str(i["record_id"]) for i in after["work_queue"]}


def test_w6_r4_dashboard_has_no_scores_percentages_or_opportunity_counts(people):
    body = as_user(people["reviewer"]).get(f"{API}/dashboard/summary/").json()
    flat = str(sorted(body)).lower()
    for forbidden in ("percent", "score", "average", "opportunit", "match"):
        assert forbidden not in flat, forbidden


def test_w6_r4_dashboard_is_read_only(people):
    response = as_user(people["admin"]).post(
        f"{API}/dashboard/summary/", {}, format="json"
    )
    assert response.status_code == 405


# ---------------------------------------------------------------------------
# R5. Validation, envelopes and concurrency (M2/M3/M5 consistency)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "payload, field",
    [
        ({"price_min": "-1", "price_max": "5", "currency": "USD"}, "price_min"),
        ({"price_min": "9", "price_max": "5", "currency": "USD"}, "price_max"),
        ({"moq_value": "0", "moq_unit": "PIECES"}, "moq_value"),
        ({"currency": "XYZ"}, "currency"),
        # v2.2 AC-03: negative capacity and negative lead time block the save.
        (
            {
                "capacity_quantity": "-5",
                "capacity_unit": "PIECES",
                "capacity_period": "MONTH",
            },
            "capacity_quantity",
        ),
        ({"lead_time_value": -3, "lead_time_unit": "DAYS"}, "lead_time_value"),
    ],
)
def test_w6_r5_product_validation_is_field_specific(people, seeded, payload, field):
    supplier, _ = seeded
    before = Product.objects.count()
    response = as_user(people["analyst"]).post(
        f"{API}/products/",
        {
            "supplier": str(supplier.pk),
            "product_name": "Synthetic",
            "product_category": "Chemicals",
            "product_type_code": "CUMIN_SEEDS",
            **payload,
        },
        format="json",
    )
    assert response.status_code == 400
    assert field in response.json()["field_errors"]
    assert Product.objects.count() == before


def test_w6_issue029_backend_seed_demo_runs_and_is_idempotent(db):
    """ISSUE-029 acceptance: `manage.py seed_demo` runs on an empty database and is
    idempotent, with the v2.2 §3.2 minimums the issue lists (>=3 suppliers x 2 products,
    >=3 requirements). The command is expected in backend/ (Vishal)."""
    from django.core.management import call_command
    from django.core.management.base import CommandError

    try:
        call_command("seed_demo", verbosity=0)
    except CommandError as exc:
        pytest.fail(f"ISSUE-029: backend has no seed_demo command ({exc})")
    counts = (
        Supplier.objects.count(),
        Product.objects.count(),
        BuyerRequirement.objects.count(),
    )
    assert counts[0] >= 3 and counts[1] >= 6 and counts[2] >= 3, counts
    # AC-25 covers stored examples. These do not certify a live Eligible result.
    assert set(MatchResult.objects.values_list("eligibility_result", flat=True)) == {
        "ELIGIBLE",
        "INFORMATION_REQUIRED",
        "NOT_ELIGIBLE",
    }
    call_command("seed_demo", verbosity=0)
    assert (
        Supplier.objects.count(),
        Product.objects.count(),
        BuyerRequirement.objects.count(),
    ) == counts


@pytest.mark.parametrize("resource", ["suppliers", "products", "requirements"])
def test_w6_r5_issue043_every_record_reachable_through_api_pages(people, resource):
    """ISSUE-043 (API half): with 30 records, following `next` reaches all 30 exactly once."""
    supplier = Supplier.objects.create(
        legal_name="Synthetic page parent", country_of_registration="IN"
    )
    for i in range(30 - (1 if resource == "suppliers" else 0)):
        if resource == "suppliers":
            Supplier.objects.create(
                legal_name=f"Synthetic paged {i}", country_of_registration="IN"
            )
        elif resource == "products":
            Product.objects.create(
                supplier=supplier,
                product_name=f"Synthetic paged {i}",
                product_category="Chemicals",
            )
        else:
            BuyerRequirement.objects.create(
                buyer_organisation_name=f"Synthetic paged {i}",
                created_by=people["analyst"],
                owner=people["analyst"],
            )
    client = as_user(people["analyst"])
    url, seen = f"{API}/{resource}/", []
    while url:
        body = client.get(url).json()
        seen += [row["id"] for row in body["results"]]
        url = body["next"]
    assert body["count"] == 30
    assert len(seen) == len(set(seen)) == 30


def test_w6_r5_supplier_invalid_email_is_field_specific(people):
    """v2.2 AC-03: an invalid email blocks the save with a field-level error."""
    before = Supplier.objects.count()
    response = as_user(people["analyst"]).post(
        f"{API}/suppliers/",
        {
            "legal_name": "Synthetic email check",
            "country_of_registration": "IN",
            "contact_email": "not-an-email",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "contact_email" in response.json()["field_errors"]
    assert Supplier.objects.count() == before


@pytest.mark.parametrize("resource", ["suppliers", "products", "requirements"])
def test_w6_r5_stale_version_returns_409_without_mutation(people, seeded, resource):
    supplier, product = seeded
    requirement = BuyerRequirement.objects.create(
        buyer_organisation_name="Synthetic W6 Buyer",
        product_category="Chemicals",
        created_by=people["analyst"],
        owner=people["analyst"],
    )
    # Unpriced product: the priced-product PATCH failure is ISSUE-009, retested separately.
    product = Product.objects.create(
        supplier=supplier,
        product_name="Synthetic unpriced",
        product_category="Chemicals",
    )
    obj, field = {
        "suppliers": (supplier, "trade_name"),
        "products": (product, "description"),
        "requirements": (requirement, "requirement_notes"),
    }[resource]
    client = as_user(people["analyst"])
    ok = client.patch(
        f"{API}/{resource}/{obj.pk}/", {field: "first", "version": 1}, format="json"
    )
    assert ok.status_code == 200, ok.content
    stale = client.patch(
        f"{API}/{resource}/{obj.pk}/", {field: "second", "version": 1}, format="json"
    )
    assert stale.status_code == 409
    obj.refresh_from_db()
    assert getattr(obj, field) == "first" and obj.version == 2


def test_w6_r5_malformed_json_body_returns_400_envelope(people):
    response = as_user(people["analyst"]).generic(
        "POST", f"{API}/suppliers/", "{bad json", content_type="application/json"
    )
    assert response.status_code == 400
    assert ENVELOPE <= set(response.json())


def test_w6_r5_product_cannot_be_moved_to_archived_supplier(people, seeded):
    _supplier, _product = seeded
    archived = Supplier.objects.create(
        legal_name="Synthetic archived",
        country_of_registration="IN",
        record_status="archived",
    )
    response = as_user(people["analyst"]).post(
        f"{API}/products/",
        {
            "supplier": str(archived.pk),
            "product_name": "X",
            "product_category": "Chemicals",
        },
        format="json",
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# R6. Retests of previously reported defects (expected behaviour asserted)
# ---------------------------------------------------------------------------


def test_w6_retest_qa003_priced_product_without_currency_rejected(people, seeded):
    supplier, _ = seeded
    response = as_user(people["analyst"]).post(
        f"{API}/products/",
        {
            "supplier": str(supplier.pk),
            "product_name": "Synthetic",
            "product_category": "Chemicals",
            "product_type_code": "CUMIN_SEEDS",
            "price_min": "5",
            "price_max": "9",
        },
        format="json",
    )
    assert response.status_code == 400
    assert "currency" in response.json()["field_errors"]


def test_w6_retest_issue009_partial_update_of_priced_product(people, seeded):
    _, product = seeded
    response = as_user(people["analyst"]).patch(
        f"{API}/products/{product.pk}/",
        {"product_name": "Synthetic renamed"},
        format="json",
    )
    assert response.status_code == 200, response.content


def test_w6_retest_qa005_login_without_csrf_is_json_csrf_failed(people):
    client = APIClient(enforce_csrf_checks=True)
    response = client.post(
        f"{API}/auth/login/",
        {"email": people["analyst"].email, "password": people["analyst"].raw_password},
        format="json",
    )
    assert response.status_code == 403
    assert response["Content-Type"].startswith("application/json")
    assert response.json()["code"] == "csrf_failed"
    assert "sessionid" not in client.cookies


def test_w6_retest_issue011_authenticated_post_without_csrf_is_csrf_failed(people):
    client = as_user(people["analyst"], csrf=True)
    response = client.post(
        f"{API}/suppliers/",
        {"legal_name": "X", "country_of_registration": "IN"},
        format="json",
    )
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"


def test_w6_retest_qa006_unknown_api_path_is_django_json_404(people):
    response = as_user(people["analyst"]).get(f"{API}/qa-no-such-endpoint/")
    assert response.status_code == 404
    assert response["Content-Type"].startswith("application/json")


def test_w6_retest_issue007_closed_requirement_cannot_reopen(people):
    requirement = BuyerRequirement.objects.create(
        buyer_organisation_name="Synthetic closed buyer",
        requirement_status="closed",
        created_by=people["analyst"],
        owner=people["analyst"],
    )
    response = as_user(people["analyst"]).patch(
        f"{API}/requirements/{requirement.pk}/",
        {"requirement_status": "draft"},
        format="json",
    )
    requirement.refresh_from_db()
    assert requirement.requirement_status == "closed", (
        f"HTTP {response.status_code}: closed requirement reopened"
    )


@pytest.mark.parametrize("state", ["submitted", "under_review", "review_complete"])
def test_w6_retest_new24_locked_assessment_cannot_be_edited(people, seeded, state):
    supplier, product = seeded
    assessment = ReadinessAssessment.objects.create(
        supplier=supplier,
        answers=answers(),
        created_by=people["analyst"],
        workflow_state=state,
    )
    assessment.linked_products.add(product)
    new_answers = {**answers(), "CR-01": {"response": "Changed after lock"}}
    response = as_user(people["analyst"]).patch(
        f"{API}/assessments/{assessment.pk}/", {"answers": new_answers}, format="json"
    )
    assessment.refresh_from_db()
    assert assessment.answers["CR-01"]["response"] == "Synthetic response", (
        f"HTTP {response.status_code}: {state} assessment answers were changed"
    )


def test_w6_retest_new26_decimal_string_version_is_not_500(people, seeded):
    supplier, _product = seeded
    assessment = ReadinessAssessment.objects.create(
        supplier=supplier, answers=answers(), created_by=people["analyst"]
    )
    response = as_user(people["analyst"]).patch(
        f"{API}/assessments/{assessment.pk}/",
        {"version": "1.0", "notes": "x"},
        format="json",
    )
    assert response.status_code != 500


def test_w6_retest_issue016_orphan_evidence_rejected(people):
    before = EvidenceItem.objects.count()
    response = as_user(people["analyst"]).post(
        f"{API}/evidence/",
        {"document_type": "X", "evidence_reference": "SYN-W6"},
        format="json",
    )
    assert response.status_code == 400
    assert EvidenceItem.objects.count() == before


# ---------------------------------------------------------------------------
# R7. Unmounted routes and remaining coverage gaps
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    ["/opportunities/", "/match-runs/", "/dispositions/"],
)
def test_w6_r7_unmounted_routes_return_json_404(people, path):
    response = as_user(people["analyst"]).get(f"{API}{path}")
    assert response.status_code == 404
    assert response["Content-Type"].startswith("application/json")


def test_w6_dashboard_volume_reconciles_with_seed_and_extra_records(people):
    """M9. Keep the larger M11 volume check separate from seed_demo minimums."""
    from django.core.management import call_command

    call_command("seed_demo", verbosity=0)
    for number in range(15):
        supplier = Supplier.objects.create(
            legal_name=f"QA volume {number}", country_of_registration="IN"
        )
        for label in ("A", "B"):
            Product.objects.create(
                supplier=supplier,
                product_name=f"QA {number} {label}",
                product_category="AGRICULTURE_FOOD",
            )
    active = Supplier.objects.exclude(record_status="archived")
    products = Product.objects.filter(supplier__in=active)
    assert active.count() >= 15 and products.count() >= 30
    response = as_user(people["reviewer"]).get(f"{API}/dashboard/summary/")
    assert response.status_code == 200
    assert response.json()["total_suppliers"] == active.count()
    assert response.json()["total_products"] == products.count()
