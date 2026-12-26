from django.db import transaction

from apps.demand.models import BuyerRequirementVersion
from apps.matching.models import MatchResult, MatchRun


def requirement_snapshot_for(record):
    """
    The stored copy of the exact requirement version this run used (ISSUE-008, ISSUE-042), or
    None when that version was never recorded (data from before version history, or a test
    fixture). A version row is append-only and unique per requirement and version number, so
    the row with the run's version number is the content the engine evaluated, even if the
    requirement is edited while the run is in progress.
    """
    return BuyerRequirementVersion.objects.filter(
        requirement_id=record.requirement_id,
        version=record.requirement_version,
    ).first()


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
            MatchResult.objects.bulk_create(
                [
                    MatchResult(
                        run=run,
                        candidate_id=item.candidate_id,
                        supplier_id=item.supplier_id,
                        supplier_version=item.supplier_version,
                        product_version=item.product_version,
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
                    )
                    for item in record.results
                ]
            )
        return run
