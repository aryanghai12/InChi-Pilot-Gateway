"""
Readiness review-gate controls and evidence warnings (Baseline v2.2 §6–7, AC-07, AC-08; APR-47).

Submission gate (v2.2 §6.1, APR-07) still permits CR-05 to stay blank at submit/.
Transitioning to Ready for Matching via complete-review/ enforces:
  * CR-05 must be answered ("None" is valid) — NEW-44;
  * CR-14 ("Are any required documents expired, inconsistent or limited in scope?") evidence that
    is missing, expired or in discrepancy blocks Ready for Matching whatever the answer, and "Yes"
    also needs a resolution with a recorded reason and audit event — NEW-49 (Baseline v2.2).
    An answer that names a record not linked to CR-14 on this assessment is refused.

Optional or unmapped expired/discrepant AssessmentEvidence records are flagged in
``evidence_warnings`` without inventing unapproved commodity mandatory-evidence mappings
(BNCS 30 Dec 2026 APR-14 boundary).
"""

import uuid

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
    # AC-07: Not Applicable, recorded on the link or through verify/, ends the expiry problem.
    if evidence.evidence_condition == EvidenceCondition.NOT_APPLICABLE or (
        evidence.evidence_item_id
        and evidence.evidence_item is not None
        and str(evidence.evidence_item.review_status).strip().lower()
        == EvidenceCondition.NOT_APPLICABLE
    ):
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
    Warnings for expired or discrepant linked AssessmentEvidence records (APR-47 / AC-07).

    A warning never blocks by itself. When the CR-14 gate blocks on the same record, the message
    says so. Evaluates expiry dates against the readiness-check date (``today``), and keeps
    explicitly optional evidence (``CR-01``, ``CR-05``) distinct from unmapped criteria whose
    mandatory applicability remains undetermined pending ``APR-14``.
    """
    check_date = today or timezone.localdate()
    blocking_ids = {
        ev.pk
        for ev in _cr14_open_defects(
            assessment, assessment.get_normalized_answers(), check_date
        )
    }
    warnings = []
    for ev in assessment.evidence_items.all():
        is_optional = ev.criterion_id in OPTIONAL_EVIDENCE_CRITERIA
        mandatory = False if is_optional else None
        mandatory_status = "optional" if is_optional else "undetermined_pending_apr14"
        effect = (
            "blocks Ready for Matching until it is resolved (CR-14)"
            if ev.pk in blocking_ids
            else "flagged; mandatory applicability undetermined pending APR-14"
        )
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
                        f"({effect})."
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
                        f"unresolved discrepancy ({effect})."
                    ),
                }
            )
    return warnings


def _cr14_reference(answers: dict) -> tuple[str, str]:
    """
    (key, value) of the record the CR-14 answer names; the value is empty when it names none.

    ``assessment_evidence_id`` wins over ``evidence_id``. "none" and "null" mean no reference,
    as in the submission gate.
    """
    cr14 = answers.get("CR-14")
    if isinstance(cr14, dict):
        for key in ("assessment_evidence_id", "evidence_id"):
            value = str(cr14.get(key) or "").strip().lower()
            if value not in ("", "none", "null"):
                try:
                    return key, str(uuid.UUID(value))
                except ValueError:
                    return key, value
    return "", ""


def _cr14_evidence(assessment, answers: dict) -> tuple[list, list]:
    """
    Return (evidence linked to CR-14, the part of it that the CR-14 answer names).

    Only records linked to CR-14 on this assessment count. A record of another criterion never
    stands in for CR-14 evidence, even when the answer names it (NEW-49, PR #202 review).
    """
    linked = [
        ev for ev in assessment.evidence_items.all() if ev.criterion_id == "CR-14"
    ]
    key, value = _cr14_reference(answers)
    if not value:
        return linked, []
    field = "pk" if key == "assessment_evidence_id" else "evidence_item_id"
    return linked, [ev for ev in linked if str(getattr(ev, field)) == value]


def _cr14_open_defects(assessment, answers: dict, today) -> list:
    """
    CR-14 evidence that blocks Ready for Matching now, whatever the CR-14 answer is.

    A discrepancy blocks until it is resolved on its own record: naming another record in the
    answer is not a recorded resolution (AC-08). A missing or expired document can be replaced,
    because a renewed document is a new evidence record, so there the named record decides.
    """
    linked, named = _cr14_evidence(assessment, answers)
    defects = [
        ev
        for ev in named or linked
        if _is_evidence_expired(ev, today) or _is_evidence_missing(ev)
    ]
    return defects + [
        ev
        for ev in {ev.pk: ev for ev in [*linked, *named]}.values()
        if ev not in defects and _is_evidence_discrepant(ev)
    ]


def _has_audited_cr14_resolution(assessment, answers: dict) -> bool:
    """
    True when an audit event with a reason resolved the problem that a CR-14 "Yes" reports.

    Counts ``assessment-evidence`` updates and ``evidence/{id}/verify/`` on the CR-14 evidence.
    A record counts once it was in ``discrepancy`` or ``expired``; its last move out of a
    blocking condition must end in an acceptable one. ``not_provided`` alone never counts: a
    first check of a new document resolves nothing.
    """
    linked, named = _cr14_evidence(assessment, answers)
    responsible = named or linked
    events = (
        AuditEvent.objects.filter(outcome="success")
        .filter(
            Q(
                object_type="assessmentevidence",
                object_id__in=[str(ev.pk) for ev in responsible],
                action="update",
            )
            | Q(
                object_type="evidenceitem",
                object_id__in=[
                    str(ev.evidence_item_id)
                    for ev in responsible
                    if ev.evidence_item_id
                ],
                action="verify",
            )
        )
        .order_by("timestamp", "id")
    )

    reported = set()
    resolved: dict[tuple[str, str], bool] = {}
    for event in events:
        field = (
            "evidence_condition"
            if event.object_type == "assessmentevidence"
            else "review_status"
        )
        change = (event.changes or {}).get(field)
        if not isinstance(change, dict):
            continue
        before = str(change.get("before") or "").strip().lower()
        after = str(change.get("after") or "").strip().lower()
        record = (event.object_type, event.object_id)
        if before in (EvidenceCondition.DISCREPANCY, EvidenceCondition.EXPIRED):
            reported.add(record)
        if before in _UNRESOLVED_CR14_CONDITIONS:
            resolved[record] = (
                bool((event.reason or "").strip())
                and after not in _UNRESOLVED_CR14_CONDITIONS
            )
    return bool(reported) and all(resolved[record] for record in reported)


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

    if _cr14_reference(answers)[1] and not _cr14_evidence(assessment, answers)[1]:
        errors["CR-14"] = [
            (
                "The evidence named in the CR-14 answer is not linked to this assessment for "
                "CR-14. Evidence of another criterion does not count. Request information so "
                "that the reference can be corrected, or select Not Currently Eligible."
            )
        ]
    elif _cr14_open_defects(assessment, answers, check_date):
        errors["CR-14"] = [
            (
                "CR-14 evidence is missing, expired or has an unresolved discrepancy. "
                "Select Information Required or Not Currently Eligible, or resolve the "
                "issue with a recorded reason and audit event before marking Ready for "
                "Matching."
            )
        ]
    elif _normalised_text_answer(
        answers, "CR-14"
    ) == "yes" and not _has_audited_cr14_resolution(assessment, answers):
        errors["CR-14"] = [
            (
                "CR-14 reports expired, inconsistent or scope-limited required "
                "documents. Select Information Required or Not Currently Eligible, "
                "or resolve the issue with a recorded reason and audit event before "
                "marking Ready for Matching."
            )
        ]

    return errors
