"""Week 4 API acceptance checks: M4/M5 and v2.2 sections 6-8.

Run against config.settings with pytest-django. Users and records are synthetic;
each test gets a rolled-back database. Permissions follow APR-01/02. Legacy reference
values exercise compatibility and do not define approved category codes.
Product failures deliberately remain ordinary failing assertions.
"""

import copy
import secrets
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, ProductCategory
from apps.matching.services.supplier_selector import candidate_from_product
from apps.readiness.models import AssessmentEvidence, ReadinessAssessment
from apps.registry.models import EvidenceItem, Product, Supplier

pytestmark = pytest.mark.django_db
ASSESSMENTS = "/api/v1/assessments/"
REQUIREMENTS = "/api/v1/requirements/"
MANDATORY = ["CR-01", "CR-02", "CR-04", *[f"CR-{i:02d}" for i in range(6, 19)]]


@pytest.fixture
def records(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    users = {}
    for name, role in (
        ("analyst", Role.COMMERCIAL_ANALYST),
        ("reviewer", Role.REVIEWER),
        ("admin", Role.PLATFORM_ADMIN),
    ):
        users[name] = User.objects.create_user(
            email=f"qa-week4-{uuid.uuid4()}@example.test",
            password=secrets.token_urlsafe(32),
            role=role,
            is_verified=True,
        )
    supplier = Supplier.objects.create(
        legal_name="Synthetic Week 4 Supplier", country_of_registration="IN"
    )
    product = Product.objects.create(
        supplier=supplier,
        product_name="Synthetic Valve",
        product_category="Engineering Goods",
    )
    answers = {key: {"response": "Recorded synthetic response"} for key in MANDATORY}
    answers.update(
        {
            "CR-02": {"response": "MANUFACTURER"},
            "CR-04": {"response": "0123456789"},
            "CR-05": {"response": "None"},
            "CR-06": {"response": str(product.pk)},
            "CR-07": {"response": "ENG_COMPONENT"},
            "CR-08": {"response": "Yes"},
            "CR-09": {"response": "100 PIECE per month"},
            "CR-10": {"response": "MOQ 1 PIECE; lead time 10 days"},
            "CR-11": {"response": "10 USD per PIECE FOB"},
            "CR-13": {"response": "None"},
            "CR-14": {"response": "No"},
            "CR-18": {"response": "Confirmed", "is_limitation_declared": True},
        }
    )
    assessment = ReadinessAssessment.objects.create(
        supplier=supplier, answers=answers, created_by=users["analyst"]
    )
    assessment.linked_products.add(product)
    demand = BuyerRequirement.objects.create(
        buyer_organisation_name="Synthetic China Buyer",
        product_category=ProductCategory.ENGINEERING_GOODS,
        product_specifications="Valve; stainless steel; 40 mm",
        quantity_value="100.00",
        quantity_unit="PIECES",
        delivery_location="Shanghai, China",
        mandatory_criteria=[{"name": "40 mm valve", "type": "mandatory"}],
        preferred_criteria=[{"name": "Prior export experience", "type": "preferred"}],
        owner=users["analyst"],
        created_by=users["analyst"],
    )
    demand.refresh_from_db()
    return SimpleNamespace(
        users=users,
        supplier=supplier,
        product=product,
        assessment=assessment,
        demand=demand,
    )


def client_for(records, role="analyst", csrf=False):
    client = APIClient(enforce_csrf_checks=csrf)
    if role != "anonymous":
        client.force_login(records.users[role])
    return client


def event_for(obj, action):
    events = AuditEvent.objects.filter(object_id=str(obj.pk), action=action)
    assert events.count() == 1
    event = events.get()
    assert event.actor_id and event.reason and event.timestamp
    return event


@pytest.mark.parametrize("criterion", MANDATORY)
def test_m4_ac1_each_missing_submission_answer_is_rejected(records, criterion):
    assessment = records.assessment
    assessment.answers.pop(criterion)
    assessment.save()
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400
    assert criterion in str(response.json())
    assessment.refresh_from_db()
    assert assessment.workflow_state == "draft" and assessment.version == 1
    assert not AuditEvent.objects.filter(
        object_id=str(assessment.pk), action="submit"
    ).exists()


@pytest.mark.parametrize("response_value", ["", "   ", None])
def test_m4_ac1_blank_required_response_is_rejected(records, response_value):
    assessment = records.assessment
    assessment.answers["CR-01"] = {"response": response_value}
    assessment.save()
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400
    assert "CR-01" in str(response.json())


def test_m4_ac1_product_link_required(records):
    records.assessment.linked_products.clear()
    response = client_for(records).post(
        f"{ASSESSMENTS}{records.assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400
    assert "product" in str(response.json()).lower()


@pytest.mark.parametrize("confirmed", ["No", "Unknown", ""])
def test_m4_ac1_limitation_confirmation_required(records, confirmed):
    assessment = records.assessment
    assessment.answers["CR-18"] = {
        "response": confirmed,
        "is_limitation_declared": False,
    }
    assessment.save()
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400


@pytest.mark.parametrize("state", ["draft", "information_required"])
def test_m4_ac2_ac5_ac6_submit_persists_actor_version_and_audit(records, state):
    assessment = records.assessment
    assessment.workflow_state = state
    assessment.save()
    client = client_for(records)
    response = client.post(
        f"{ASSESSMENTS}{assessment.pk}/submit/",
        {"submission_notes": "Synthetic submission"},
        format="json",
    )
    assert response.status_code == 200
    assessment.refresh_from_db()
    assert assessment.workflow_state == "submitted"
    assert assessment.readiness_outcome is None
    assert assessment.submitted_by_id == records.users["analyst"].pk
    assert assessment.version == 2 and assessment.questionnaire_version == "2.2"
    assert (
        client.get(f"{ASSESSMENTS}{assessment.pk}/").json()["submission_notes"]
        == "Synthetic submission"
    )
    event_for(assessment, "submit")


@pytest.mark.parametrize(
    "state", ["submitted", "under_review", "review_complete", "archived"]
)
def test_m4_submit_rejects_invalid_source_states(records, state):
    assessment = records.assessment
    assessment.workflow_state = state
    assessment.save()
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400
    assessment.refresh_from_db()
    assert assessment.workflow_state == state and assessment.version == 1


@pytest.mark.parametrize("state", ["draft", "submitted", "review_complete", "archived"])
@pytest.mark.parametrize(
    "action,payload",
    [
        (
            "complete-review",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Synthetic reason",
            },
        ),
        ("request-information", {"request_notes": "Please clarify capacity"}),
    ],
)
def test_m4_review_actions_require_under_review_state(records, state, action, payload):
    assessment = records.assessment
    assessment.workflow_state = state
    assessment.save()
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/{action}/", payload, format="json"
    )
    assessment.refresh_from_db()
    assert response.status_code == 400, (
        f"Invalid {state} -> {action} returned {response.status_code}, expected 400"
    )
    assert response.json()["code"] == "invalid_transition"
    assert assessment.workflow_state == state and assessment.version == 1


@pytest.mark.parametrize(
    "action,payload,expected",
    [
        (
            "complete-review",
            {
                "readiness_outcome": "information_required",
                "reviewer_notes": "Capacity needs clarification",
            },
            "review_complete",
        ),
        (
            "request-information",
            {"request_notes": "Please clarify capacity"},
            "information_required",
        ),
    ],
)
def test_m4_permitted_review_actions_persist(records, action, payload, expected):
    assessment = records.assessment
    assessment.workflow_state = "under_review"
    assessment.submitted_by = records.users["analyst"]
    assessment.save()
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/{action}/", payload, format="json"
    )
    assert response.status_code == 200
    assessment.refresh_from_db()
    assert assessment.workflow_state == expected and assessment.version == 2
    event_for(assessment, "review" if action == "complete-review" else "request_info")


@pytest.mark.parametrize("reason", ["", "   ", None])
@pytest.mark.parametrize(
    "action,reason_field",
    [("complete-review", "reviewer_notes"), ("request-information", "request_notes")],
)
def test_m4_ac3_reason_required(records, reason, action, reason_field):
    assessment = records.assessment
    assessment.workflow_state = "under_review"
    assessment.save()
    payload = {reason_field: reason}
    if action == "complete-review":
        payload["readiness_outcome"] = "ready_for_matching"
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/{action}/", payload, format="json"
    )
    assert response.status_code == 400
    assert reason_field in str(response.json())
    assessment.refresh_from_db()
    assert assessment.workflow_state == "under_review" and assessment.version == 1


def test_m4_ac3_self_review_denied(records):
    assessment = records.assessment
    assessment.workflow_state = "under_review"
    assessment.submitted_by = records.users["reviewer"]
    assessment.save()
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/complete-review/",
        {
            "readiness_outcome": "ready_for_matching",
            "reviewer_notes": "Synthetic reason",
        },
        format="json",
    )
    assert response.status_code == 403
    assessment.refresh_from_db()
    assert assessment.workflow_state == "under_review"


@pytest.mark.parametrize(
    "field,value",
    [
        ("readiness_outcome", "ready_for_matching"),
        ("outcome", "ready_for_matching"),
        ("workflow_state", "review_complete"),
        ("status", "review_complete"),
    ],
)
def test_m4_ac2_ac3_analyst_cannot_bypass_review_with_patch(records, field, value):
    assessment = records.assessment
    response = client_for(records).patch(
        f"{ASSESSMENTS}{assessment.pk}/", {field: value}, format="json"
    )
    assessment.refresh_from_db()
    assert assessment.readiness_outcome is None, (
        f"Unauthorized {field} persisted ({response.status_code})"
    )
    assert assessment.workflow_state == "draft", (
        f"Review bypass through {field} ({response.status_code})"
    )
    assert_protected_patch_is_noop(assessment, response, field)


def assert_protected_patch_is_noop(assessment, response, field):
    # Current contract: protected fields are read-only and silently ignored (200).
    # A PATCH carrying only protected fields changes nothing, so it must not bump
    # the concurrency version or write an audit event (W4-06 if it does).
    assert response.status_code == 200, (
        f"PATCH {field} returned {response.status_code}, expected 200 (ignored)"
    )
    assert assessment.version == 1, (
        f"No-op PATCH of protected {field} bumped version to {assessment.version} (W4-06)"
    )
    assert not AuditEvent.objects.filter(
        object_id=str(assessment.pk), action="update"
    ).exists(), f"No-op PATCH of protected {field} wrote an update audit event (W4-06)"


def test_m4_gate_requires_referenced_evidence_record(records):
    assessment = records.assessment
    assessment.answers["CR-13"] = {
        "response": "Synthetic report",
        "evidence_reference": "missing-report",
        "evidence_condition": "document_received_unverified",
    }
    assessment.save()
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == 400, (
        "Section 6.1: referenced document has no Evidence record"
    )
    assessment.refresh_from_db()
    assert assessment.workflow_state == "draft"


@pytest.mark.parametrize(
    "evidence_criterion,evidence_name,expected",
    [
        ("CR-13", "synthetic-report", 200),  # same evidence and criterion
        ("CR-12", "synthetic-report", 400),  # same evidence, different criterion
        ("CR-13", "other-report", 200),  # the name is only a label
    ],
)
def test_m4_gate_referenced_evidence_matching_rule(
    records, evidence_criterion, evidence_name, expected
):
    # APR-18 / NEW-36: evidence is matched by ID and criterion, never by document name.
    assessment = records.assessment
    evidence = EvidenceItem.objects.create(
        supplier=assessment.supplier,
        document_type="TEST_REPORT",
        evidence_reference="SYN-W4",
        document_name="synthetic-report",
    )
    assessment.answers["CR-13"] = {
        "response": "Synthetic report",
        "evidence_id": str(evidence.pk),
        "evidence_reference": "synthetic-report",
        "evidence_condition": "document_received_unverified",
    }
    assessment.save()
    AssessmentEvidence.objects.create(
        assessment=assessment,
        criterion_id=evidence_criterion,
        evidence_item=evidence,
        subject_type=evidence.subject_type,
        subject_id=evidence.subject_id,
        document_name=evidence_name,
    )
    response = client_for(records).post(
        f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json"
    )
    assert response.status_code == expected, response.json()
    assessment.refresh_from_db()
    assert assessment.workflow_state == ("submitted" if expected == 200 else "draft")


def test_m4_submit_start_review_complete_review_end_to_end(records):
    assessment = records.assessment
    analyst, reviewer = client_for(records), client_for(records, "reviewer")
    base = f"{ASSESSMENTS}{assessment.pk}"
    assert analyst.post(f"{base}/submit/", {}, format="json").status_code == 200
    response = reviewer.post(f"{base}/start-review/", {}, format="json")
    assert response.status_code == 200
    assessment.refresh_from_db()
    assert assessment.workflow_state == "under_review" and assessment.version == 3
    assert assessment.reviewer_id == records.users["reviewer"].pk
    event_for(assessment, "start_review")
    response = reviewer.post(
        f"{base}/complete-review/",
        {"readiness_outcome": "information_required", "reviewer_notes": "Synthetic"},
        format="json",
    )
    assert response.status_code == 200
    assessment.refresh_from_db()
    assert assessment.workflow_state == "review_complete" and assessment.version == 4
    assert assessment.readiness_outcome == "information_required"
    event_for(assessment, "review")


@pytest.mark.parametrize("role", ["analyst", "admin"])
def test_m4_current_policy_denies_start_review(records, role):
    assessment = records.assessment
    assessment.workflow_state = "submitted"
    assessment.save()
    response = client_for(records, role).post(
        f"{ASSESSMENTS}{assessment.pk}/start-review/", {}, format="json"
    )
    assert response.status_code == 403
    assessment.refresh_from_db()
    assert assessment.workflow_state == "submitted" and assessment.version == 1


@pytest.mark.parametrize("condition", ["expired", "discrepancy"])
@pytest.mark.skip(
    reason="Blocked: no agreed API field/contract identifies mandatory assessment evidence; free-text fixture labels do not prove applicability (W4-04, NEW-45)"
)
def test_m4_ac07_ac08_unresolved_mandatory_evidence_blocks_ready(records, condition):
    assessment = records.assessment
    assessment.workflow_state = "under_review"
    assessment.answers["CR-13"] = {
        "response": "Required current test report",
        "evidence_reference": "synthetic-report",
        "evidence_condition": condition,
    }
    assessment.answers["CR-14"] = {
        "response": "Yes",
        "notes": "Mandatory report issue remains unresolved",
    }
    assessment.save()
    AssessmentEvidence.objects.create(
        assessment=assessment,
        criterion_id="CR-13",
        document_name="synthetic-report",
        evidence_condition=condition,
    )
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/complete-review/",
        {
            "readiness_outcome": "ready_for_matching",
            "reviewer_notes": "Issue remains unresolved; no exception or resolution",
        },
        format="json",
    )
    assert response.status_code == 400, (
        "Unresolved mandatory evidence accepted as Ready for Matching"
    )
    assessment.refresh_from_db()
    assert assessment.readiness_outcome is None


def test_m4_ac05_evidence_defaults_unverified(records):
    client = client_for(records)
    response = client.post(
        "/api/v1/assessment-evidence/",
        {
            "assessment": str(records.assessment.pk),
            "criterion_id": "CR-13",
            "document_name": "Synthetic report",
        },
        format="json",
    )
    assert response.status_code == 201
    evidence = AssessmentEvidence.objects.get(pk=response.json()["id"])
    assert evidence.evidence_condition == "document_received_unverified"
    assert (
        client.get(f"/api/v1/assessment-evidence/{evidence.pk}/").json()[
            "document_name"
        ]
        == "Synthetic report"
    )
    event_for(evidence, "create")


@pytest.mark.parametrize("condition", ["verified", "approved", "", None])
def test_m4_evidence_rejects_invalid_condition(records, condition):
    response = client_for(records).post(
        "/api/v1/assessment-evidence/",
        {
            "assessment": str(records.assessment.pk),
            "criterion_id": "CR-13",
            "document_name": "Synthetic report",
            "evidence_condition": condition,
        },
        format="json",
    )
    assert response.status_code == 400
    assert "evidence_condition" in response.json()["field_errors"]
    assert not AssessmentEvidence.objects.filter(assessment=records.assessment).exists()


def test_m4_create_requires_supplier(records):
    response = client_for(records).post(ASSESSMENTS, {}, format="json")
    assert response.status_code == 400
    assert "supplier" in response.json()["field_errors"]


@pytest.mark.parametrize("field", ["submitted_by", "reviewer"])
def test_m4_ac5_analyst_cannot_forge_workflow_actors(records, field):
    assessment = records.assessment
    response = client_for(records).patch(
        f"{ASSESSMENTS}{assessment.pk}/",
        {
            field: records.users["reviewer"].pk,
        },
        format="json",
    )
    assessment.refresh_from_db()
    assert getattr(assessment, f"{field}_id") is None, (
        f"Forged {field} accepted ({response.status_code})"
    )
    assert_protected_patch_is_noop(assessment, response, field)


@pytest.mark.parametrize(
    "resource,action",
    [("assessment", "submit"), ("demand", "mark-ready"), ("demand", "close")],
)
def test_m4_m5_anonymous_mutation_denied(records, resource, action):
    obj = getattr(records, resource)
    base = ASSESSMENTS if resource == "assessment" else REQUIREMENTS
    response = APIClient().post(f"{base}{obj.pk}/{action}/", {}, format="json")
    assert response.status_code == 401
    obj.refresh_from_db()
    assert obj.version == 1


@pytest.mark.parametrize("action", ["mark-ready", "close"])
def test_m5_current_policy_reviewer_lifecycle_denied(records, action):
    # APR-02: only the Commercial Analyst can change a requirement's status.
    response = client_for(records, "reviewer").post(
        f"{REQUIREMENTS}{records.demand.pk}/{action}/", {}, format="json"
    )
    assert response.status_code == 403
    records.demand.refresh_from_db()
    assert records.demand.requirement_status == "draft" and records.demand.version == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("buyer_organisation_name", " "),
        ("quantity_value", "0"),
        ("quantity_value", "-0.01"),
        ("quantity_value", "0.001"),
        ("quantity_value", "1000000000000.00"),
        ("target_price_min", "0"),
        ("target_price_max", "-1"),
        ("delivery_window_end", "not-a-date"),
    ],
)
def test_m5_ac2_invalid_patch_is_field_specific_and_atomic(records, field, value):
    demand = records.demand
    original = getattr(demand, field)
    response = client_for(records).patch(
        f"{REQUIREMENTS}{demand.pk}/", {field: value}, format="json"
    )
    assert response.status_code == 400
    assert field in str(response.json())
    demand.refresh_from_db()
    assert getattr(demand, field) == original and demand.version == 1


@pytest.mark.parametrize("quantity", ["0.01", "999999999999.99"])
def test_m5_quantity_valid_decimal_boundaries_persist(records, quantity):
    client = client_for(records)
    response = client.patch(
        f"{REQUIREMENTS}{records.demand.pk}/",
        {"quantity_value": quantity},
        format="json",
    )
    assert response.status_code == 200
    assert (
        client.get(f"{REQUIREMENTS}{records.demand.pk}/").json()["quantity_value"]
        == quantity
    )


@pytest.mark.parametrize(
    "low,high,expected", [("1", "2", 200), ("2", "2", 200), ("3", "2", 400)]
)
def test_m5_price_bounds(records, low, high, expected):
    response = client_for(records).patch(
        f"{REQUIREMENTS}{records.demand.pk}/",
        {"target_price_min": low, "target_price_max": high},
        format="json",
    )
    assert response.status_code == expected
    if expected == 400:
        assert "target_price_max" in str(response.json())


@pytest.mark.parametrize(
    "start,end,expected",
    [
        ("2026-11-20", "2026-11-21", 200),
        ("2026-11-20", "2026-11-20", 200),
        ("2026-11-21", "2026-11-20", 400),
    ],
)
def test_m5_delivery_window_bounds(records, start, end, expected):
    response = client_for(records).patch(
        f"{REQUIREMENTS}{records.demand.pk}/",
        {"delivery_window_start": start, "delivery_window_end": end},
        format="json",
    )
    assert response.status_code == expected


@pytest.mark.parametrize(
    "field",
    [
        "quantity_value",
        "quantity_unit",
        "target_market",
        "delivery_location",
        "product_specifications",
    ],
)
@pytest.mark.parametrize("route", ["action", "patch"])
def test_m5_ac2_ready_gate_cannot_be_bypassed(records, field, route):
    demand = records.demand
    setattr(demand, field, None if field == "quantity_value" else "")
    demand.save()
    client = client_for(records)
    if route == "action":
        response = client.post(
            f"{REQUIREMENTS}{demand.pk}/mark-ready/", {}, format="json"
        )
    else:
        response = client.patch(
            f"{REQUIREMENTS}{demand.pk}/",
            {"requirement_status": "ready_for_matching"},
            format="json",
        )
    assert response.status_code == 400, (
        f"Missing {field} bypassed readiness via {route}"
    )
    demand.refresh_from_db()
    assert demand.requirement_status == "draft" and demand.version == 1


def requirement_payload():
    return {
        "buyer_organisation_name": "Synthetic workflow buyer",
        "product_category": "Agriculture and Food",
        "product_type_code": "CUMIN_SEEDS",
        "product_specifications": "Cumin seeds; whole; machine cleaned",
        "quantity_value": "100.00",
        "quantity_unit": "MT",
        "delivery_location": "Shanghai, China",
        "mandatory_criteria": [{"name": "Purity 99%", "type": "mandatory"}],
        "preferred_criteria": [{"name": "Export experience", "type": "preferred"}],
    }


def test_m5_ac1_ac5_create_ready_close_persists_and_audits(records):
    client = client_for(records)
    response = client.post(REQUIREMENTS, requirement_payload(), format="json")
    assert response.status_code == 201
    demand = BuyerRequirement.objects.get(pk=response.json()["id"])
    assert demand.mandatory_criteria != demand.preferred_criteria
    assert demand.owner_id == records.users["analyst"].pk
    event_for(demand, "create")
    for action, state, version in (
        ("mark-ready", "ready_for_matching", 2),
        ("close", "closed", 3),
    ):
        assert (
            client.post(
                f"{REQUIREMENTS}{demand.pk}/{action}/", {}, format="json"
            ).status_code
            == 200
        )
        data = client.get(f"{REQUIREMENTS}{demand.pk}/").json()
        assert data["requirement_status"] == state and data["version"] == version
        event_for(demand, "mark_ready" if action == "mark-ready" else "close")
    assert (
        client.post(
            f"{REQUIREMENTS}{demand.pk}/mark-ready/", {}, format="json"
        ).status_code
        == 400
    )


@pytest.mark.parametrize("resource", ["assessment", "demand"])
def test_m4_m5_stale_patch_returns_409_without_mutation(records, resource):
    obj = getattr(records, resource)
    base = ASSESSMENTS if resource == "assessment" else REQUIREMENTS
    field = "submission_notes" if resource == "assessment" else "requirement_notes"
    client = client_for(records)
    assert (
        client.patch(
            f"{base}{obj.pk}/", {field: "First edit", "version": 1}, format="json"
        ).status_code
        == 200
    )
    response = client.patch(
        f"{base}{obj.pk}/", {field: "Stale edit", "version": 1}, format="json"
    )
    assert response.status_code == 409
    obj.refresh_from_db()
    assert getattr(obj, field) == "First edit" and obj.version == 2


@pytest.mark.parametrize(
    "base", [ASSESSMENTS, REQUIREMENTS, "/api/v1/assessment-evidence/"]
)
def test_m4_m5_anonymous_read_denied(base):
    response = APIClient().get(base)
    assert (
        response.status_code == 401 and response.json()["code"] == "not_authenticated"
    )


@pytest.mark.parametrize("role", ["reviewer", "admin"])
@pytest.mark.parametrize("resource", ["assessment", "demand"])
def test_m4_m5_current_policy_denies_source_edits(records, role, resource):
    # APR-01/02: source edits are reserved for the Commercial Analyst.
    obj = getattr(records, resource)
    base = ASSESSMENTS if resource == "assessment" else REQUIREMENTS
    field = "submission_notes" if resource == "assessment" else "requirement_notes"
    response = client_for(records, role).patch(
        f"{base}{obj.pk}/", {field: "Unauthorized edit"}, format="json"
    )
    assert response.status_code == 403
    obj.refresh_from_db()
    assert getattr(obj, field) == "" and obj.version == 1


@pytest.mark.parametrize("role", ["analyst", "admin"])
@pytest.mark.parametrize(
    "action,payload",
    [
        (
            "complete-review",
            {
                "readiness_outcome": "ready_for_matching",
                "reviewer_notes": "Synthetic reason",
            },
        ),
        ("request-information", {"request_notes": "Synthetic reason"}),
    ],
)
def test_m4_current_policy_denies_review_actions(records, role, action, payload):
    response = client_for(records, role).post(
        f"{ASSESSMENTS}{records.assessment.pk}/{action}/", payload, format="json"
    )
    assert response.status_code == 403
    records.assessment.refresh_from_db()
    assert records.assessment.workflow_state == "draft"


@pytest.mark.parametrize(
    "resource,action", [("assessment", "submit"), ("demand", "mark-ready")]
)
def test_m4_m5_session_mutations_require_csrf(records, resource, action):
    obj = getattr(records, resource)
    base = ASSESSMENTS if resource == "assessment" else REQUIREMENTS
    response = client_for(records, csrf=True).post(
        f"{base}{obj.pk}/{action}/", {}, format="json"
    )
    assert response.status_code == 403
    obj.refresh_from_db()
    assert obj.version == 1


def test_m4_request_information_resubmit_preserves_reviewer_notes(records):
    assessment = records.assessment
    assessment.workflow_state = "under_review"
    assessment.save()
    response = client_for(records, "reviewer").post(
        f"{ASSESSMENTS}{assessment.pk}/request-information/",
        {"request_notes": "Clarify capacity period"},
        format="json",
    )
    assert response.status_code == 200
    original_answers = copy.deepcopy(assessment.answers)
    assert (
        client_for(records)
        .post(f"{ASSESSMENTS}{assessment.pk}/submit/", {}, format="json")
        .status_code
        == 200
    )
    assessment.refresh_from_db()
    assert assessment.answers == original_answers
    assert assessment.information_request_notes == "Clarify capacity period"
    assert assessment.workflow_state == "submitted" and assessment.version == 3


@pytest.mark.parametrize(
    "role, expected", [("analyst", 200), ("admin", 200), ("reviewer", 403)]
)
def test_sec02_explicit_evidence_condition_by_pilot_role(records, role, expected):
    evidence = EvidenceItem.objects.create(
        supplier=records.supplier,
        document_type="test_report",
        document_name="Synthetic report",
        evidence_reference="SYN-SEC02",
        review_status="unreviewed",
    )
    payload = {
        "reason": "Synthetic source checked",
        "condition": "official_source_checked",
    }
    response = client_for(records, role).post(
        f"/api/v1/evidence/{evidence.pk}/verify/", payload, format="json"
    )
    assert response.status_code == expected
    evidence.refresh_from_db()
    if expected == 403:
        assert evidence.review_status == "unreviewed"
        assert not AuditEvent.objects.filter(
            object_id=str(evidence.pk), action="verify", outcome="success"
        ).exists()
    else:
        assert evidence.review_status == payload["condition"]
        event = event_for(evidence, "verify")
        assert (
            event.actor_id == records.users[role].pk
            and event.reason == payload["reason"]
        )


@pytest.mark.parametrize(
    "reason",
    [
        "M4-AC4 AC-10: immutable submission/history API absent; counter increment is not snapshot evidence",
        "M4 v2.2 8.1: assignment/reassessment/archive action contracts absent",
        "M5-AC4 D-23: approved reference/criteria-version API absent",
    ],
)
def test_week4_blocked_contracts(reason):
    pytest.skip("Blocked: " + reason)


@pytest.mark.parametrize(
    "level, declaration, expected",
    [
        ("presence", True, 200),
        ("presence", False, 200),
        ("source_check", False, 200),
        ("source_check", True, 400),
        (None, True, 400),
        (None, False, 400),
        ("presence", None, 400),
    ],
)
def test_new34_ready_requires_independent_evidence_inputs(
    records, level, declaration, expected
):
    criterion = {"evidence_type": "TEST_REPORT"}
    if level is not None:
        criterion["verification"] = level
    if declaration is not None:
        criterion["declaration_permitted"] = declaration
    client = client_for(records)
    created = client.post(
        REQUIREMENTS,
        {**requirement_payload(), "required_evidence": [criterion]},
        format="json",
    )
    assert created.status_code == 201, created.content
    item = BuyerRequirement.objects.get(pk=created.json()["id"])
    response = client.post(f"{REQUIREMENTS}{item.pk}/mark-ready/")
    assert response.status_code == expected, response.content
    item.refresh_from_db()
    assert item.required_evidence == [criterion]
    if expected == 400:
        assert "required_evidence" in str(response.json())
        assert (item.requirement_status, item.version, item.versions.count()) == (
            "draft",
            1,
            1,
        )
    else:
        assert (item.requirement_status, item.version) == ("ready_for_matching", 2)


def test_new35_only_latest_completed_review_per_active_product(records):
    from datetime import timedelta

    from django.utils import timezone

    now = timezone.now()
    for offset, (state, outcome) in enumerate(
        [
            ("review_complete", "information_required"),
            ("review_complete", "ready_for_matching"),
            ("submitted", ""),
        ]
    ):
        row = ReadinessAssessment.objects.create(
            supplier=records.supplier,
            created_by=records.users["analyst"],
            workflow_state=state,
            readiness_outcome=outcome,
        )
        row.linked_products.add(records.product)
        ReadinessAssessment.objects.filter(pk=row.pk).update(
            created_at=now - timedelta(days=3 - offset)
        )
    client = client_for(records, "reviewer")

    def counts():
        response = client.get("/api/v1/dashboard/summary/")
        assert response.status_code == 200
        body = response.json()
        return body["readiness_outcomes"], body["readiness_outcomes_history"]

    current, history = counts()
    assert current["ready_for_matching"] == 1 and sum(current.values()) == 1
    assert history["information_required"] == 1 and sum(history.values()) == 1
    records.supplier.record_status = "archived"
    records.supplier.save()
    current, history = counts()
    assert sum(current.values()) == 0
    assert sum(history.values()) == 0


def report(records, ref):
    return EvidenceItem.objects.create(
        product=records.product,
        document_type="TEST_REPORT",
        document_name="Same report",
        evidence_reference=ref,
    )


def test_new36_same_name_cannot_substitute_for_linked_record(records):
    client = client_for(records)
    first, other = report(records, "QA-A"), report(records, "QA-B")
    assessment = records.assessment
    link = client.post(
        "/api/v1/assessment-evidence/",
        {
            "assessment": str(assessment.pk),
            "criterion_id": "CR-13",
            "evidence_item": str(first.pk),
            "document_name": first.document_name,
        },
        format="json",
    )
    assert link.status_code == 201, link.content
    url = f"{ASSESSMENTS}{assessment.pk}/"
    for item, expected in [(other, 400), (first, 200)]:
        answers = {
            **assessment.answers,
            "CR-13": {
                "response": "Report available",
                "evidence_id": str(item.pk),
                "evidence_reference": item.document_name,
            },
        }
        assert client.patch(url, {"answers": answers}, format="json").status_code == 200
        response = client.post(url + "submit/")
        assert response.status_code == expected, response.content
        if expected == 400:
            assert "CR-13" in str(response.json()["blocking_reasons"])
            assessment.refresh_from_db()
            assert assessment.workflow_state == "draft"


@pytest.mark.parametrize("fields", [{}, {"condition": ""}, {"condition": None}])
def test_new37_missing_condition_preserves_prior_review(records, fields):
    item = report(records, "QA-C")
    client = client_for(records)
    url = f"/api/v1/evidence/{item.pk}/verify/"
    valid = {"reason": "Synthetic review", "condition": "official_source_checked"}
    assert client.post(url, valid, format="json").status_code == 200
    event = event_for(item, "verify")
    response = client.post(url, {"reason": "Second review", **fields}, format="json")
    assert response.status_code == 400, response.content
    assert "condition" in str(response.json()).lower()
    item.refresh_from_db()
    assert item.review_status == valid["condition"]
    assert event_for(item, "verify").pk == event.pk


def test_new39_confirmation_stays_with_named_requirement_and_record(records):
    first, renewal = report(records, "QA-OLD"), report(records, "QA-NEW")
    client = client_for(records, "reviewer")
    url = f"/api/v1/evidence/{first.pk}/confirm-failure/"
    payload = {
        "criterion_id": "BUY-022",
        "reason": "Synthetic issuer revoked this document",
    }
    assert client.post(url, payload, format="json").status_code == 400
    assert (
        client.post(
            url, {**payload, "requirement_id": str(records.demand.pk)}, format="json"
        ).status_code
        == 400
    )
    assert not first.confirmed_failures.exists()
    records.demand.required_evidence = [
        {
            "evidence_type": "TEST_REPORT",
            "verification": "source_check",
            "declaration_permitted": False,
        }
    ]
    records.demand.save()
    response = client.post(
        url, {**payload, "requirement_id": str(records.demand.pk)}, format="json"
    )
    assert response.status_code == 201, response.content
    other = BuyerRequirement.objects.create(
        buyer_organisation_name="Second buyer",
        required_evidence=records.demand.required_evidence,
        product_category=records.demand.product_category,
    )
    for expiry in (date(2001, 1, 1), date(2099, 1, 1)):
        first.expiry_date = expiry
        first.save()
        for requirement, count in [(records.demand, 1), (other, 0)]:
            candidate = candidate_from_product(
                records.product, requirement_id=requirement.pk
            )
            assert len(candidate.evidence) == 2
            failures = [e for e in candidate.evidence if e.reviewer_confirmed_failure]
            assert len(failures) == count
            if count:
                assert failures[0].expiry_date == expiry.isoformat()
                assert (
                    failures[0].reviewer_confirmed_failure.reason == payload["reason"]
                )
    assert not renewal.confirmed_failures.exists()


@pytest.mark.parametrize("blank, expected", [("CR-05", 200), ("CR-11", 400)])
def test_new43_submission_gate_distinguishes_optional_response(
    records, blank, expected
):
    item = records.assessment
    item.answers[blank] = {"response": "   "}
    item.save()
    response = client_for(records).post(f"{ASSESSMENTS}{item.pk}/submit/")
    assert response.status_code == expected, response.content
    item.refresh_from_db()
    if expected == 400:
        assert blank in str(response.json())
        assert item.workflow_state == "draft"
    else:
        assert item.workflow_state == "submitted"


def test_requirement_history_stale_edit_does_not_create_snapshot(records):
    client = client_for(records)
    created = client.post(REQUIREMENTS, requirement_payload(), format="json")
    assert created.status_code == 201
    item = BuyerRequirement.objects.get(pk=created.json()["id"])
    url = f"{REQUIREMENTS}{item.pk}/"
    assert client.post(url + "mark-ready/").status_code == 200
    assert (
        client.patch(
            url, {"quantity_value": "101.00", "version": 2}, format="json"
        ).status_code
        == 200
    )
    stale = client.patch(url, {"quantity_value": "102.00", "version": 2}, format="json")
    assert stale.status_code == 409
    item.refresh_from_db()
    assert (item.version, item.requirement_status, str(item.quantity_value)) == (
        3,
        "draft",
        "101.00",
    )
    assert [
        (v.version, v.content["requirement_status"], v.content["quantity_value"])
        for v in item.versions.order_by("version")
    ] == [
        (1, "draft", "100.00"),
        (2, "ready_for_matching", "100.00"),
        (3, "draft", "101.00"),
    ]


@pytest.mark.parametrize("role", ["reviewer", "admin"])
def test_sec03_readable_requirements_remain_read_only_for_non_writers(records, role):
    # APR-02 applies by role across business records. There is no per-owner ACL.
    analyst = client_for(records)
    viewer = client_for(records, role)
    for title in ("First QA request", "Second QA request"):
        created = analyst.post(
            REQUIREMENTS,
            {**requirement_payload(), "requirement_title": title},
            format="json",
        )
        assert created.status_code == 201
        row = BuyerRequirement.objects.get(pk=created.json()["id"])
        url = f"{REQUIREMENTS}{row.pk}/"
        assert viewer.get(url).status_code == 200
        denied = viewer.patch(url, {"requirement_title": "Changed"}, format="json")
        assert (
            denied.status_code == 403 and denied.json()["code"] == "permission_denied"
        )
        row.refresh_from_db()
        assert (row.requirement_title, row.version, row.versions.count()) == (
            title,
            1,
            1,
        )
