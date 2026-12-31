import uuid

from django.core.exceptions import ValidationError
from django.db import models, transaction

from apps.demand.models import BuyerRequirementVersion
from apps.matching.models import MatchResult, MatchRun
from apps.matching.schemas.matching_request import CONTRACT_VERSION
from apps.matching.services.supplier_selector import evidence_item_snapshot
from apps.registry.models import EvidenceItem, ProductVersion, SupplierVersion
from config.exceptions import ConflictError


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


def _version_rows(version_model, parent_field, pairs) -> dict[tuple[str, int], object]:
    """
    The stored version row for every (ID, version) pair, so no result is saved without a link
    to the exact content it used (NEW-50, APR-46).

    A version that was never stored is stored now, but only while the record still has that
    version number: every edit through the API raises the number, so the content is unchanged.
    Until the registry API records each edit itself, this covers records made or edited there.
    A version that is neither stored nor current cannot be recovered. The run is then refused,
    and the caller's transaction rolls back.
    """
    if any(uid is None or version is None for uid, version in pairs):
        raise ValidationError(
            f"A match result has no usable {parent_field} ID or version.",
            code=f"{parent_field}_version_unresolved",
        )

    def stored():
        rows = version_model.objects.filter(
            **{
                f"{parent_field}_id__in": {uid for uid, _ in pairs},
                "version__in": {version for _, version in pairs},
            }
        )
        return {(getattr(row, f"{parent_field}_id"), row.version): row for row in rows}

    found = stored()
    if not pairs <= found.keys():
        parent_model = version_model._meta.get_field(parent_field).related_model
        missing_ids = {uid for uid, version in pairs - found.keys()}
        # Lock the records, then look again: another run may have stored the same version.
        current = {
            record.pk: record
            for record in parent_model.objects.select_for_update()
            .filter(pk__in=missing_ids)
            .order_by("pk")
        }
        found = stored()
        new_rows = []
        for uid, version in sorted(pairs - found.keys()):
            record = current.get(uid)
            if record is None or record.version != version:
                raise ConflictError(
                    f"A {parent_field} changed while matching was running, so no run was "
                    "saved. Please run matching again."
                )
            new_rows.append(
                version_model(
                    **{parent_field: record},
                    version=version,
                    content=record.content(),
                )
            )
        version_model.objects.bulk_create(new_rows)
        found.update(
            {(getattr(row, f"{parent_field}_id"), row.version): row for row in new_rows}
        )
    return {(str(uid), version): row for (uid, version), row in found.items()}


def _supplier_snapshots_for(results) -> dict[tuple[str, int], SupplierVersion]:
    pairs = {(_parse_uuid(item.supplier_id), item.supplier_version) for item in results}
    return _version_rows(SupplierVersion, "supplier", pairs)


def _product_snapshots_for(results) -> dict[tuple[str, int], ProductVersion]:
    pairs = {(_parse_uuid(item.candidate_id), item.product_version) for item in results}
    return _version_rows(ProductVersion, "product", pairs)


def _fallback_evidence_snapshots(
    results, requirement_id, provided_snapshots
) -> dict[tuple[str, str], list[dict]]:
    """
    Build evidence snapshots from current registry EvidenceItems when a caller
    (such as seed_demo) constructs MatchRunRecord without pre-captured evidence.

    A captured empty list means "no evidence when it was evaluated" and is kept: evidence
    added later must never appear in an earlier result (APR-46).
    """
    missing = [
        item for item in results if str(item.candidate_id) not in provided_snapshots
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
    supplier, product = result.supplier_snapshot, result.product_snapshot
    if (str(supplier.supplier_id), supplier.version) != (
        str(result.supplier_id),
        result.supplier_version,
    ):
        raise ValidationError(
            "MatchResult.supplier_snapshot must match supplier_id and supplier_version.",
            code="supplier_snapshot_mismatch",
        )
    if (str(product.product_id), product.version) != (
        str(result.candidate_id),
        result.product_version,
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
                candidate_id, supplier_id = (
                    str(item.candidate_id),
                    str(item.supplier_id),
                )
                evidence_snapshot = (
                    list(provided_evidence[candidate_id])
                    if candidate_id in provided_evidence
                    else fallback_evidence.get((candidate_id, supplier_id), [])
                )
                result_obj = MatchResult(
                    run=run,
                    candidate_id=item.candidate_id,
                    supplier_id=item.supplier_id,
                    supplier_version=item.supplier_version,
                    supplier_snapshot=supplier_snapshots[
                        (supplier_id, item.supplier_version)
                    ],
                    product_version=item.product_version,
                    product_snapshot=product_snapshots[
                        (candidate_id, item.product_version)
                    ],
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
