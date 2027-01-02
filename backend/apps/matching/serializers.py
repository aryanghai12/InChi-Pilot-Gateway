"""
M6 match-run API serializers (IF-08).

Match runs are immutable snapshots (v2.2 AC-18, AC-21): every output field is read-only, and
the only inputs are the requirement to run and an optional optimistic-concurrency version.
Result and finding codes are the engine's canonical values (D-21): ELIGIBLE,
INFORMATION_REQUIRED, NOT_ELIGIBLE and PASS / UNKNOWN / FAIL. There are no scores or ranks.

M7 dispositions (DEP-04): a Reviewer's human decision on one evaluated candidate. History is
append-only (v2.2 AC-21): a change is a new version that supersedes the previous one. The
outcome codes are decided (D-06); only the Reviewer records one (APR-03), and
ACCEPT_FOR_FOLLOW_UP requires an ELIGIBLE result from a current evaluation (APR-20).
"""

import uuid

from django.db.models import Q
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.audit.models import AuditEvent
from apps.demand.models import RequirementStatus
from apps.matching.models import MatchDisposition, MatchResult, MatchRun
from apps.matching.schemas.matching_request import CONTRACT_VERSION, RULES_VERSION
from apps.matching.services.supplier_selector import (
    SUPPLIER_STATUS_MAPPING_VERSION,
    latest_review_complete_assessment,
    supplier_is_active,
)
from apps.readiness.models import AssessmentEvidence, ReadinessOutcome
from apps.registry.dictionary_attributes import active_dictionary_version
from apps.registry.models import (
    ConfirmedEvidenceFailure,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductStatus,
    Supplier,
)


class MandatoryFindingSerializer(serializers.Serializer):
    """One mandatory-rule finding (v2.2 §9.2): PASS, UNKNOWN or FAIL with its explanation."""

    rule = serializers.CharField(read_only=True)
    criterion_key = serializers.CharField(read_only=True)
    outcome = serializers.CharField(read_only=True, help_text="PASS, UNKNOWN or FAIL.")
    reason_code = serializers.SerializerMethodField(
        help_text=(
            "Machine-readable reason code (e.g. PRODUCT_TYPE_MISSING, PRODUCT_TYPE_MISMATCH; "
            "NEW-51), or null."
        )
    )
    detail = serializers.CharField(read_only=True)

    def get_reason_code(self, obj) -> str | None:
        value = (
            obj.get("reason_code")
            if isinstance(obj, dict)
            else getattr(obj, "reason_code", None)
        )
        return value or None


class StoredVersionSnapshotSerializer(serializers.Serializer):
    """Append-only copy of a record at the exact version evaluated (NEW-50, APR-46)."""

    id = serializers.UUIDField(read_only=True)
    version = serializers.IntegerField(read_only=True)
    content = serializers.DictField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class PreferenceFindingSerializer(serializers.Serializer):
    """One preference finding, reported as Met / Not Met / Unknown and never weighted (D-05)."""

    preference_key = serializers.CharField(read_only=True)
    outcome = serializers.CharField(read_only=True)
    detail = serializers.CharField(read_only=True)


class ResultWarningSerializer(serializers.Serializer):
    """A missing-information or data-quality warning on one candidate (v2.2 §9.4)."""

    flag = serializers.CharField(read_only=True)
    field = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)


class InputVersionSerializer(serializers.Serializer):
    """The exact inputs one candidate was evaluated from (v2.2 AC-18)."""

    candidate_id = serializers.CharField(read_only=True)
    supplier_id = serializers.CharField(read_only=True)
    supplier_version = serializers.IntegerField(read_only=True, allow_null=True)
    product_version = serializers.IntegerField(read_only=True, allow_null=True)
    assessment_id = serializers.CharField(read_only=True, allow_null=True)
    assessment_version = serializers.IntegerField(read_only=True, allow_null=True)


class ExcludedCandidateSerializer(serializers.Serializer):
    """A candidate that was not evaluated, with the reason (CFG-05 prefilter, v1.3-C4; NEW-31)."""

    candidate_id = serializers.CharField(read_only=True)
    supplier_id = serializers.CharField(read_only=True)
    reason_code = serializers.CharField(
        read_only=True,
        help_text=(
            "For example supplier_not_active, product_archived, no_review_complete_assessment, "
            "assessment_not_ready_for_matching or category_not_active."
        ),
    )
    detail = serializers.CharField(read_only=True)


class MatchDispositionSerializer(serializers.ModelSerializer):
    """One recorded disposition (M7-AC2): who decided what, when, why, on which run and result."""

    match_result = serializers.UUIDField(source="match_result_id", read_only=True)
    match_run_id = serializers.UUIDField(source="match_result.run_id", read_only=True)
    candidate_id = serializers.CharField(
        source="match_result.candidate_id", read_only=True
    )
    requirement_id = serializers.UUIDField(
        source="match_result.run.requirement_id", read_only=True
    )
    outcome_label = serializers.CharField(source="get_outcome_display", read_only=True)
    actor = serializers.UUIDField(source="actor_id", read_only=True, allow_null=True)
    actor_email = serializers.SerializerMethodField()
    supersedes = serializers.UUIDField(
        source="supersedes_id",
        read_only=True,
        allow_null=True,
        help_text="The previous disposition of the same result, or null for the first one.",
    )

    class Meta:
        model = MatchDisposition
        fields = (
            "id",
            "match_result",
            "match_run_id",
            "candidate_id",
            "requirement_id",
            "outcome",
            "outcome_label",
            "reason",
            "actor",
            "actor_email",
            "version",
            "supersedes",
            "created_at",
        )
        read_only_fields = fields

    def get_actor_email(self, obj) -> str | None:
        return obj.actor.email if obj.actor_id else None


def current_disposition(result):
    """The latest disposition of a result by version, or None (M7-AC4: never set automatically)."""
    return max(result.dispositions.all(), key=lambda d: d.version, default=None)


class MatchResultSerializer(serializers.ModelSerializer):
    """One evaluated candidate. It has an eligibility result; it carries no score."""

    mandatory_findings = MandatoryFindingSerializer(many=True, read_only=True)
    preference_findings = PreferenceFindingSerializer(many=True, read_only=True)
    explanation = serializers.ListField(child=serializers.CharField(), read_only=True)
    warnings = ResultWarningSerializer(many=True, read_only=True)
    supplier_snapshot = StoredVersionSnapshotSerializer(
        read_only=True,
        allow_null=True,
        help_text="Stored supplier content at evaluation time, or null when never recorded.",
    )
    product_snapshot = StoredVersionSnapshotSerializer(
        read_only=True,
        allow_null=True,
        help_text="Stored product content at evaluation time, or null when never recorded.",
    )
    evidence_snapshot = serializers.ListField(
        child=serializers.DictField(),
        read_only=True,
        help_text="Evidence items evaluated for this candidate (NEW-50, APR-46).",
    )
    current_disposition = serializers.SerializerMethodField(
        help_text=(
            "The latest disposition (highest version), or null when no person has decided yet. "
            "The system never sets one (M7-AC4)."
        )
    )
    disposition_count = serializers.SerializerMethodField()

    class Meta:
        model = MatchResult
        fields = (
            "id",
            "candidate_id",
            "supplier_id",
            "supplier_version",
            "supplier_snapshot",
            "product_version",
            "product_snapshot",
            "evidence_snapshot",
            "assessment_id",
            "assessment_version",
            "readiness_outcome",
            "eligibility_result",
            "mandatory_findings",
            "preferences_evaluated",
            "preference_findings",
            "preferences_met",
            "preferences_total",
            "explanation",
            "warnings",
            "current_disposition",
            "disposition_count",
        )
        read_only_fields = fields

    @extend_schema_field(MatchDispositionSerializer(allow_null=True))
    def get_current_disposition(self, obj):
        latest = current_disposition(obj)
        return MatchDispositionSerializer(latest).data if latest is not None else None

    def get_disposition_count(self, obj) -> int:
        return len(obj.dispositions.all())


class MatchRunSerializer(serializers.ModelSerializer):
    """
    A stored match run (completed or failed). A failed run (D-26) has no results, keeps its
    input and rules versions, and shows only the safe message and the error reference.
    """

    run_id = serializers.UUIDField(source="id", read_only=True)
    requirement_id = serializers.UUIDField(read_only=True)
    requirement_title = serializers.CharField(
        source="requirement.requirement_title", read_only=True
    )
    requirement_snapshot = StoredVersionSnapshotSerializer(
        read_only=True,
        allow_null=True,
        help_text="Stored requirement content at evaluation time, or null when never recorded.",
    )
    actor = serializers.UUIDField(source="actor_id", read_only=True, allow_null=True)
    candidates_not_included = serializers.SerializerMethodField()
    input_versions = InputVersionSerializer(many=True, read_only=True)
    excluded_candidates = ExcludedCandidateSerializer(many=True, read_only=True)
    run_warnings = serializers.ListField(child=serializers.CharField(), read_only=True)
    results = MatchResultSerializer(many=True, read_only=True)

    class Meta:
        model = MatchRun
        fields = (
            "id",
            "run_id",
            "requirement_id",
            "requirement_title",
            "requirement_version",
            "requirement_snapshot",
            "status",
            "engine",
            "rules_version",
            "contract_version",
            "dictionary_version",
            "evaluation_date",
            "supplier_status_mapping_version",
            "actor",
            "correlation_id",
            "started_at",
            "finished_at",
            "candidates_submitted",
            "candidates_eligible",
            "candidates_information_required",
            "candidates_not_eligible",
            "candidates_not_included",
            "input_versions",
            "excluded_candidates",
            "run_warnings",
            "error_code",
            "error_message",
            "error_reference",
            "results",
        )
        read_only_fields = fields

    def get_candidates_not_included(self, obj) -> int:
        return len(obj.excluded_candidates or [])


class MatchRunCreateSerializer(serializers.Serializer):
    """Start a match run for one buyer requirement (Ready for Matching only, v2.2 AC-12)."""

    requirement_id = serializers.UUIDField()
    version = serializers.IntegerField(
        min_value=1,
        required=False,
        help_text="Optional: the requirement version the user saw. A different current version gives 409.",
    )


class MatchRunRetrySerializer(serializers.Serializer):
    """Authorised retry (D-26): a new, independent run for the same requirement."""

    version = serializers.IntegerField(
        min_value=1,
        required=False,
        help_text="Optional: the requirement version the user saw. A different current version gives 409.",
    )


def _parse_uuid(value):
    if not value:
        return None
    try:
        return uuid.UUID(str(value).strip())
    except (TypeError, ValueError, AttributeError):
        return None


def _evidence_changed_since_run(run, supplier, product, assessment_uuid):
    """True when candidate evidence, in-scope confirmed failures, or assessment links changed."""
    subject_filter = Q()
    candidate_ids = set()
    if supplier is not None:
        candidate_ids.add(str(supplier.pk))
        subject_filter |= Q(supplier_id=supplier.pk) | Q(
            subject_type=EvidenceSubjectType.SUPPLIER, subject_id=supplier.pk
        )
    if product is not None:
        candidate_ids.add(str(product.pk))
        subject_filter |= Q(product_id=product.pk) | Q(
            subject_type=EvidenceSubjectType.PRODUCT, subject_id=product.pk
        )

    if subject_filter:
        candidate_evidence = EvidenceItem.objects.filter(subject_filter)
        if candidate_evidence.filter(updated_at__gt=run.started_at).exists():
            return True
        if ConfirmedEvidenceFailure.objects.filter(
            evidence_item__in=candidate_evidence,
            requirement_id=run.requirement_id,
            confirmed_at__gt=run.started_at,
        ).exists():
            return True
        for changes in AuditEvent.objects.filter(
            object_type="evidenceitem",
            action="update",
            timestamp__gt=run.started_at,
        ).values_list("changes", flat=True):
            if isinstance(changes, dict) and any(
                isinstance(changes.get(key), dict)
                and changes[key].get("before") in candidate_ids
                for key in ("supplier", "product", "subject_id")
            ):
                return True

    return (
        assessment_uuid is not None
        and AssessmentEvidence.objects.filter(
            assessment_id=assessment_uuid,
            updated_at__gt=run.started_at,
        ).exists()
    )


def _stale_accept_reasons(result):
    """Inputs or rules that changed since the run, blocking ACCEPT_FOR_FOLLOW_UP (APR-20)."""
    run = result.run
    requirement = run.requirement
    reasons = []

    if (
        run.rules_version != RULES_VERSION
        or (run.contract_version and run.contract_version != CONTRACT_VERSION)
        # NEW-54: the dictionary switch changed since the run (APR-14).
        or run.dictionary_version != active_dictionary_version()
        or (
            run.supplier_status_mapping_version
            and run.supplier_status_mapping_version != SUPPLIER_STATUS_MAPPING_VERSION
        )
    ):
        reasons.append("the matching rules")

    if (
        requirement.version != run.requirement_version
        or requirement.requirement_status != RequirementStatus.READY_FOR_MATCHING
    ):
        reasons.append("the buyer requirement")

    supplier_uuid = _parse_uuid(result.supplier_id)
    supplier = (
        Supplier.objects.filter(pk=supplier_uuid).first() if supplier_uuid else None
    )
    if (
        supplier is None
        or result.supplier_version is None
        or supplier.version != result.supplier_version
        or not supplier_is_active(supplier)
    ):
        reasons.append("the supplier")

    product_uuid = _parse_uuid(result.candidate_id)
    product = Product.objects.filter(pk=product_uuid).first() if product_uuid else None
    if (
        product is None
        or result.product_version is None
        or product.version != result.product_version
        or product.record_status == ProductStatus.ARCHIVED
        or (supplier is not None and product.supplier_id != supplier.pk)
    ):
        reasons.append("the product")

    assessment_uuid = _parse_uuid(result.assessment_id)
    if product is not None:
        current_assessment = latest_review_complete_assessment(
            product.readiness_assessments.prefetch_related("linked_products"),
            product.id,
        )
        if (
            current_assessment is None
            or result.assessment_id != current_assessment.assessment_id
            or result.assessment_version is None
            or current_assessment.assessment_version != result.assessment_version
            or current_assessment.readiness_outcome
            != ReadinessOutcome.READY_FOR_MATCHING
        ):
            reasons.append("the readiness assessment")

    if _evidence_changed_since_run(run, supplier, product, assessment_uuid):
        reasons.append("the supporting evidence")

    return reasons


class MatchDispositionCreateSerializer(serializers.Serializer):
    """
    Record a disposition on one evaluated candidate (M7). The run must be completed (D-26: a
    failed run has no results to decide on), and ACCEPT_FOR_FOLLOW_UP needs a current
    ELIGIBLE result whose requirement, supplier, product, assessment, evidence and rules have
    not changed since the run (M7-AC5, APR-20). HOLD_FOR_INFORMATION and REJECT stay available.
    """

    match_result = serializers.PrimaryKeyRelatedField(
        queryset=MatchResult.objects.select_related("run", "run__requirement"),
        help_text="ID of the MatchResult (one candidate in one run).",
    )
    outcome = serializers.ChoiceField(
        choices=MatchDisposition.Outcome.choices,
        help_text="Decided D-06 outcome codes.",
    )
    reason = serializers.CharField(
        allow_blank=False,
        trim_whitespace=True,
        help_text="Mandatory; blank or whitespace only is rejected.",
    )

    def validate(self, attrs):
        result = attrs["match_result"]
        if result.run.status != MatchRun.Status.COMPLETED:
            raise serializers.ValidationError(
                {
                    "match_result": [
                        (
                            "This result belongs to a run that did not complete; a failed run "
                            "cannot have a disposition (D-26)."
                        )
                    ]
                }
            )
        if attrs["outcome"] == MatchDisposition.Outcome.ACCEPT_FOR_FOLLOW_UP:
            if result.eligibility_result != MatchResult.EligibilityResult.ELIGIBLE:
                raise serializers.ValidationError(
                    {
                        "outcome": [
                            (
                                "Accept for Follow-up is allowed only for an ELIGIBLE candidate "
                                f"(M7-AC5). This candidate is {result.eligibility_result}; use Hold "
                                "for Information or Reject."
                            )
                        ]
                    }
                )
            stale_reasons = _stale_accept_reasons(result)
            if stale_reasons:
                changed = ", ".join(stale_reasons)
                raise serializers.ValidationError(
                    {
                        "outcome": [
                            (
                                "Accept for Follow-up requires a current evaluation, but "
                                f"{changed} changed since this match run (APR-20). Run matching "
                                "again before accepting, or use Hold for Information or Reject."
                            )
                        ]
                    }
                )
        return attrs
