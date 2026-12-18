"""
M6 match-run API serializers (IF-08).

Match runs are immutable snapshots (v2.2 AC-18, AC-21): every output field is read-only, and
the only inputs are the requirement to run and an optional optimistic-concurrency version.
Result and finding codes are the engine's canonical values (D-21): ELIGIBLE,
INFORMATION_REQUIRED, NOT_ELIGIBLE and PASS / UNKNOWN / FAIL. There are no scores or ranks.
"""

from rest_framework import serializers

from apps.matching.models import MatchResult, MatchRun


class MandatoryFindingSerializer(serializers.Serializer):
    """One mandatory-rule finding (v2.2 §9.2): PASS, UNKNOWN or FAIL with its explanation."""

    rule = serializers.CharField(read_only=True)
    criterion_key = serializers.CharField(read_only=True)
    outcome = serializers.CharField(read_only=True, help_text="PASS, UNKNOWN or FAIL.")
    detail = serializers.CharField(read_only=True)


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


class MatchResultSerializer(serializers.ModelSerializer):
    """One evaluated candidate. It has an eligibility result; it carries no score."""

    mandatory_findings = MandatoryFindingSerializer(many=True, read_only=True)
    preference_findings = PreferenceFindingSerializer(many=True, read_only=True)
    explanation = serializers.ListField(child=serializers.CharField(), read_only=True)
    warnings = ResultWarningSerializer(many=True, read_only=True)

    class Meta:
        model = MatchResult
        fields = (
            "id",
            "candidate_id",
            "supplier_id",
            "supplier_version",
            "product_version",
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
        )
        read_only_fields = fields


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
            "status",
            "engine",
            "rules_version",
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
