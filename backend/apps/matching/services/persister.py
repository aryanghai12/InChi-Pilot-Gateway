import uuid

from django.core.exceptions import ValidationError
from django.db import models, transaction

from apps.demand.models import BuyerRequirementVersion
from apps.matching.models import MatchResult, MatchRun
from apps.matching.schemas.matching_request import CONTRACT_VERSION
from apps.matching.services.supplier_selector import evidence_item_snapshot
from apps.registry.models import EvidenceItem, ProductVersion, SupplierVersion


def _parse_uuid(value) -> uuid.UUID | None:
    if value is None:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


def requirement_snapshot_for(record):
    """
    The stored copy of the exact requirement version this run used (ISSUE-008, ISSUE-042), or
    None when that version was never recorded (data from before version history, or a test
    fixture). A version row is append-only and unique per requirement and version number, so
    the row with the run's version number is the content the engine evaluated, even if the
    requirement is edited while the run is in progress.
    """
    if _parse_uuid(record.requirement_id) is None:
        return None
    return BuyerRequirementVersion.objects.filter(
        requirement_id=record.requirement_id,
        version=record.requirement_version,
    ).first()


def _supplier_snapshots_for(results) -> dict[tuple[str, int], SupplierVersion]:
    pairs = {
        (uid, item.supplier_version)
        for item in results
        if item.supplier_version is not None
        and (uid := _parse_uuid(item.supplier_id)) is not None
    }
    if not pairs:
        return {}
    supplier_ids = {uid for uid, _ in pairs}
    versions = {version for _, version in pairs}
    return {
        (str(sv.supplier_id), sv.version): sv
        for sv in SupplierVersion.objects.filter(
            supplier_id__in=supplier_ids, version__in=versions
        )
    }


def _product_snapshots_for(results) -> dict[tuple[str, int], ProductVersion]:
    pairs = {
        (uid, item.product_version)
        for item in results
        if item.product_version is not None
        and (uid := _parse_uuid(item.candidate_id)) is not None
    }
    if not pairs:
        return {}
    product_ids = {uid for uid, _ in pairs}
    versions = {version for _, version in pairs}
    return {
        (str(pv.product_id), pv.version): pv
        for pv in ProductVersion.objects.filter(
            product_id__in=product_ids, version__in=versions
        )
    }


def _fallback_evidence_snapshots(
    results, requirement_id, provided_snapshots
) -> dict[tuple[str, str], list[dict]]:
    """
    Build evidence snapshots from current registry EvidenceItems when a caller
    (such as seed_demo) constructs MatchRunRecord without pre-captured evidence.
    """
    missing = [
        item for item in results if not provided_snapshots.get(str(item.candidate_id))
    ]
    if not missing:
        return {}
    product_ids = {
        uid for item in missing if (uid := _parse_uuid(item.candidate_id)) is not None
    }
    supplier_ids = {
        uid for item in missing if (uid := _parse_uuid(item.supplier_id)) is not None
    }
    if not product_ids and not supplier_ids:
        return {}

    query = models.Q()
    if product_ids:
        query |= models.Q(product_id__in=product_ids)
    if supplier_ids:
        query |= models.Q(supplier_id__in=supplier_ids)

    by_product: dict[str, list[EvidenceItem]] = {}
    by_supplier: dict[str, list[EvidenceItem]] = {}
    items = (
        EvidenceItem.objects.filter(query)
        .exclude(document_type="")
        .prefetch_related("confirmed_failures")
    )
    for ev in items:
        if ev.product_id is not None:
            by_product.setdefault(str(ev.product_id), []).append(ev)
        if ev.supplier_id is not None:
            by_supplier.setdefault(str(ev.supplier_id), []).append(ev)

    snapshots: dict[tuple[str, str], list[dict]] = {}
    for item in missing:
        cand_id = str(item.candidate_id)
        sup_id = str(item.supplier_id)
        combined = (*by_product.get(cand_id, ()), *by_supplier.get(sup_id, ()))
        snapshots[(cand_id, sup_id)] = [
            evidence_item_snapshot(ev, requirement_id) for ev in combined
        ]
    return snapshots


def _validate_result_snapshots(result: MatchResult) -> None:
    """Enforce MatchResult.save() snapshot consistency checks before bulk_create()."""
    if result.supplier_snapshot_id is not None:
        if str(result.supplier_snapshot.supplier_id) != str(result.supplier_id) or (
            result.supplier_version is not None
            and result.supplier_snapshot.version != result.supplier_version
        ):
            raise ValidationError(
                "MatchResult.supplier_snapshot must match supplier_id and supplier_version.",
                code="supplier_snapshot_mismatch",
            )
    if result.product_snapshot_id is not None:
        if str(result.product_snapshot.product_id) != str(result.candidate_id) or (
            result.product_version is not None
            and result.product_snapshot.version != result.product_version
        ):
            raise ValidationError(
                "MatchResult.product_snapshot must match candidate_id and product_version.",
                code="product_snapshot_mismatch",
            )


class DjangoMatchRunPersister:
    """Persist matching service records without losing the input snapshot."""

    def save_run(self, record, *, run_id=None):
        if record.status == MatchRun.Status.FAILED and record.results:
            raise ValueError("A failed match run cannot contain eligibility results.")

        with transaction.atomic():
            run_values = {
                "requirement_id": record.requirement_id,
                "requirement_version": record.requirement_version,
                # Linked in the same transaction as the run, its results and (through
                # result_handler.persist_outcome) its audit event; completed and failed runs alike.
                "requirement_snapshot": requirement_snapshot_for(record),
                "status": record.status,
                "engine": record.engine,
                "rules_version": record.rules_version,
                "contract_version": (
                    getattr(record, "contract_version", "") or CONTRACT_VERSION
                ),
                "dictionary_version": getattr(record, "dictionary_version", ""),
                "evaluation_date": record.evaluation_date,
                "actor_id": record.actor_id,
                "correlation_id": record.correlation_id,
                "started_at": record.started_at,
                "finished_at": record.finished_at,
                "candidates_submitted": record.candidates_submitted,
                "candidates_eligible": record.candidates_eligible,
                "candidates_information_required": record.candidates_information_required,
                "candidates_not_eligible": record.candidates_not_eligible,
                "input_versions": list(record.input_versions),
                "error_code": record.error_code,
                "error_message": record.error_message,
                "error_reference": record.error_reference,
                "run_warnings": list(record.run_warnings),
                "excluded_candidates": list(record.excluded_candidates),
                "supplier_status_mapping_version": record.supplier_status_mapping_version,
            }
            if run_id is not None:
                run_values["id"] = run_id
            run = MatchRun.objects.create(**run_values)

            provided_evidence = getattr(record, "evidence_snapshots", None) or {}
            supplier_snapshots = _supplier_snapshots_for(record.results)
            product_snapshots = _product_snapshots_for(record.results)
            fallback_evidence = _fallback_evidence_snapshots(
                record.results, record.requirement_id, provided_evidence
            )

            result_objects = []
            for item in record.results:
                supplier_snapshot = (
                    supplier_snapshots.get(
                        (str(item.supplier_id), item.supplier_version)
                    )
                    if item.supplier_version is not None
                    else None
                )
                product_snapshot = (
                    product_snapshots.get(
                        (str(item.candidate_id), item.product_version)
                    )
                    if item.product_version is not None
                    else None
                )
                raw_evidence = provided_evidence.get(str(item.candidate_id))
                evidence_snapshot = (
                    list(raw_evidence)
                    if raw_evidence
                    else fallback_evidence.get(
                        (str(item.candidate_id), str(item.supplier_id)), []
                    )
                )
                result_obj = MatchResult(
                    run=run,
                    candidate_id=item.candidate_id,
                    supplier_id=item.supplier_id,
                    supplier_version=item.supplier_version,
                    supplier_snapshot=supplier_snapshot,
                    product_version=item.product_version,
                    product_snapshot=product_snapshot,
                    assessment_id=item.assessment_id,
                    assessment_version=item.assessment_version,
                    readiness_outcome=item.readiness_outcome,
                    eligibility_result=item.eligibility_result,
                    mandatory_findings=list(item.mandatory_findings),
                    preferences_evaluated=item.preferences_evaluated,
                    preference_findings=list(item.preference_findings),
                    preferences_met=item.preferences_met,
                    preferences_total=item.preferences_total,
                    explanation=list(item.explanation),
                    warnings=list(item.warnings),
                    evidence_snapshot=evidence_snapshot,
                )
                _validate_result_snapshots(result_obj)
                result_objects.append(result_obj)
            MatchResult.objects.bulk_create(result_objects)
        return run
