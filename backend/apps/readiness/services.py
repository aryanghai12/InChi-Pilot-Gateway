"""
Readiness review-gate controls and evidence warnings (Baseline v2.2 §6–7, AC-07, AC-08; APR-47).

Submission gate (v2.2 §6.1, APR-07) still permits CR-05 to stay blank at submit/.
Transitioning to Ready for Matching via complete-review/ enforces:
  * CR-05 must be answered ("None" is valid) — NEW-44;
  * CR-14 ("Are any required documents expired, inconsistent or limited in scope?") == "Yes"
    blocks Ready for Matching unless no linked expired/discrepant evidence remains and a
    discrepancy resolution with a recorded reason and audit event exists — NEW-49 (Baseline v2.2).

Optional or unmapped expired/discrepant AssessmentEvidence records are flagged in
``evidence_warnings`` without inventing unapproved commodity mandatory-evidence mappings
(BNCS 30 Dec 2026 APR-14 boundary).
"""

from django.db.models import Q
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.readiness.models import EvidenceCondition

# Criteria whose supporting documents are explicitly optional under Baseline v2.2 §6 / NEW-45.
OPTIONAL_EVIDENCE_CRITERIA = frozenset({"CR-01", "CR-05"})

# Conditions that cannot satisfy a CR-14 required-evidence resolution (APR-47, v2.2 §7).
_UNRESOLVED_CR14_CONDITIONS = frozenset(
    {
        EvidenceCondition.DISCREPANCY,
        EvidenceCondition.EXPIRED,
        EvidenceCondition.NOT_PROVIDED,
        "",
    }
)


def _extract_response(answers: dict, criterion_id: str):
    val = answers.get(criterion_id)
    if isinstance(val, dict):
        return val["response"] if "response" in val else val.get("value")
    return val


def is_criterion_answered(answers: dict, criterion_id: str) -> bool:
    """True when the criterion has a non-empty answer (explicit 'None' counts as answered)."""
    resp = _extract_response(answers, criterion_id)
    if resp is None:
        return False
    if isinstance(resp, list):
        return any(str(item).strip() for item in resp)
    return bool(str(resp).strip())


def _normalised_text_answer(answers: dict, criterion_id: str) -> str:
    resp = _extract_response(answers, criterion_id)
    if resp is None or isinstance(resp, list):
        return ""
    return str(resp).strip().lower()


def _effective_expiry_date(evidence):
    if evidence.expiry_date is not None:
        return evidence.expiry_date
    if evidence.evidence_item_id and evidence.evidence_item is not None:
        return evidence.evidence_item.expiry_date
    return None


def _is_evidence_expired(evidence, today) -> bool:
    if evidence.evidence_condition == EvidenceCondition.EXPIRED:
        return True
    if (
        evidence.evidence_item_id
        and evidence.evidence_item is not None
        and str(evidence.evidence_item.review_status).strip().lower()
        == EvidenceCondition.EXPIRED
    ):
        return True
    if evidence.evidence_condition == EvidenceCondition.NOT_APPLICABLE:
        return False
    expiry = _effective_expiry_date(evidence)
    return expiry is not None and expiry < today


def _is_evidence_discrepant(evidence) -> bool:
    if evidence.evidence_condition == EvidenceCondition.DISCREPANCY:
        return True
    return (
        evidence.evidence_item_id is not None
        and evidence.evidence_item is not None
        and str(evidence.evidence_item.review_status).strip().lower()
        == EvidenceCondition.DISCREPANCY
    )


def _is_evidence_missing(evidence) -> bool:
    if evidence.evidence_condition == EvidenceCondition.NOT_PROVIDED:
        return True
    return (
        evidence.evidence_item_id is not None
        and evidence.evidence_item is not None
        and str(evidence.evidence_item.review_status).strip().lower()
        == EvidenceCondition.NOT_PROVIDED
    )


def evidence_warnings_for_assessment(assessment, *, today=None) -> list[dict]:
    """
    Non-blocking warnings for expired or discrepant linked AssessmentEvidence records (APR-47 / AC-07).

    Evaluates expiry dates against the readiness-check date (``today``), and keeps
    explicitly optional evidence (``CR-01``, ``CR-05``) distinct from unmapped criteria whose
    mandatory applicability remains undetermined pending ``APR-14``.
    """
    check_date = today or timezone.localdate()
    warnings = []
    for ev in assessment.evidence_items.all():
        is_optional = ev.criterion_id in OPTIONAL_EVIDENCE_CRITERIA
        mandatory = False if is_optional else None
        mandatory_status = "optional" if is_optional else "undetermined_pending_apr14"
        if _is_evidence_expired(ev, check_date):
            warnings.append(
                {
                    "assessment_evidence_id": str(ev.pk),
                    "criterion_id": ev.criterion_id,
                    "document_name": ev.document_name,
                    "flag": "expired_evidence",
                    "mandatory": mandatory,
                    "mandatory_status": mandatory_status,
                    "message": (
                        f"Optional evidence '{ev.document_name}' on {ev.criterion_id} is expired "
                        "(flagged without blocking)."
                        if is_optional
                        else f"Evidence '{ev.document_name}' on {ev.criterion_id} is expired "
                        "(flagged; mandatory applicability undetermined pending APR-14)."
                    ),
                }
            )
        if _is_evidence_discrepant(ev):
            warnings.append(
                {
                    "assessment_evidence_id": str(ev.pk),
                    "criterion_id": ev.criterion_id,
                    "document_name": ev.document_name,
                    "flag": "evidence_discrepancy",
                    "mandatory": mandatory,
                    "mandatory_status": mandatory_status,
                    "message": (
                        f"Optional evidence '{ev.document_name}' on {ev.criterion_id} has an "
                        "unresolved discrepancy (flagged without blocking)."
                        if is_optional
                        else f"Evidence '{ev.document_name}' on {ev.criterion_id} has an "
                        "unresolved discrepancy (flagged; mandatory applicability undetermined "
                        "pending APR-14)."
                    ),
                }
            )
    return warnings


def _cr14_responsible_evidence(assessment, answers: dict) -> list:
    """
    Identify the AssessmentEvidence record(s) responsible for a ``CR-14`` discrepancy.

    Optional criteria (``CR-01``, ``CR-05``) are excluded. If ``answers["CR-14"]`` names a
    specific ``assessment_evidence_id`` or ``evidence_id``, scope strictly to that record;
    otherwise require ``criterion_id == "CR-14"`` so unrelated criteria cannot clear CR-14.
    """
    non_optional = [
        ev
        for ev in assessment.evidence_items.all()
        if ev.criterion_id not in OPTIONAL_EVIDENCE_CRITERIA
    ]
    cr14 = answers.get("CR-14")
    if isinstance(cr14, dict):
        target_ev_id = str(cr14.get("assessment_evidence_id") or "").strip()
        if target_ev_id:
            return [ev for ev in non_optional if str(ev.pk) == target_ev_id]
        target_item_id = str(cr14.get("evidence_id") or "").strip()
        if target_item_id:
            linked_item = [
                ev
                for ev in non_optional
                if ev.evidence_item_id and str(ev.evidence_item_id) == target_item_id
            ]
            cr14_linked = [ev for ev in linked_item if ev.criterion_id == "CR-14"]
            return cr14_linked or linked_item
    return [ev for ev in non_optional if ev.criterion_id == "CR-14"]


def _has_resolved_discrepancy_audit(
    assessment, answers: dict, *, responsible: list | None = None
) -> bool:
    """
    True when the CR-14 evidence record(s) have a reasoned audit resolution off
    ``discrepancy`` via either ``assessment-evidence`` updates or ``evidence/{id}/verify/``.
    """
    if responsible is None:
        responsible = _cr14_responsible_evidence(assessment, answers)
    ev_ids = [str(ev.pk) for ev in responsible]
    if not ev_ids:
        return False

    item_ids = [str(ev.evidence_item_id) for ev in responsible if ev.evidence_item_id]
    scope_filter = Q(
        object_type="assessmentevidence",
        object_id__in=ev_ids,
        action="update",
    )
    if item_ids:
        scope_filter |= Q(
            object_type="evidenceitem",
            object_id__in=item_ids,
            action="verify",
        )

    events = (
        AuditEvent.objects.filter(outcome="success")
        .filter(scope_filter)
        .order_by("timestamp", "id")
    )

    latest_from_discrepancy: dict[tuple[str, str], tuple[str, str]] = {}
    for event in events:
        changes = event.changes or {}
        if event.object_type == "assessmentevidence":
            cond = changes.get("evidence_condition")
        else:
            cond = changes.get("review_status")
        if not isinstance(cond, dict):
            continue
        before = str(cond.get("before") or "").strip().lower()
        if before == EvidenceCondition.DISCREPANCY:
            after = str(cond.get("after") or "").strip().lower()
            latest_from_discrepancy[(event.object_type, event.object_id)] = (
                after,
                (event.reason or "").strip(),
            )

    if not latest_from_discrepancy:
        return False
    return all(
        bool(reason) and after not in _UNRESOLVED_CR14_CONDITIONS
        for after, reason in latest_from_discrepancy.values()
    )


def ready_for_matching_errors(assessment, *, today=None) -> dict[str, list[str]]:
    """
    Field errors blocking transition to ``ready_for_matching`` on ``complete-review/`` (APR-47).

    Returns an empty dict when transition to Ready for Matching is permitted.
    """
    check_date = today or timezone.localdate()
    answers = assessment.get_normalized_answers()
    errors: dict[str, list[str]] = {}

    if not is_criterion_answered(answers, "CR-05"):
        errors["CR-05"] = [
            (
                "CR-05 (export history) must be answered before marking an assessment "
                "Ready for Matching ('None' is valid). Select Information Required "
                "while CR-05 is blank."
            )
        ]

    responsible = _cr14_responsible_evidence(assessment, answers)
    has_expired = any(_is_evidence_expired(ev, check_date) for ev in responsible)
    has_discrepancy = any(_is_evidence_discrepant(ev) for ev in responsible)
    has_missing = any(_is_evidence_missing(ev) for ev in responsible)
    cr14_is_yes = _normalised_text_answer(answers, "CR-14") == "yes"

    if has_expired or has_discrepancy or has_missing:
        errors["CR-14"] = [
            (
                "CR-14 evidence is missing, expired or has an unresolved discrepancy. "
                "Select Information Required or Not Currently Eligible, or resolve the "
                "issue with a recorded reason and audit event before marking Ready for "
                "Matching."
            )
        ]
    elif cr14_is_yes and not _has_resolved_discrepancy_audit(
        assessment, answers, responsible=responsible
    ):
        errors["CR-14"] = [
            (
                "CR-14 reports expired, inconsistent or scope-limited required "
                "documents. Select Information Required or Not Currently Eligible, "
                "or resolve the issue with a recorded reason and audit event before "
                "marking Ready for Matching."
            )
        ]

    return errors
