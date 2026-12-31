import uuid
from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.demand.models import BuyerRequirement, BuyerRequirementVersion
from apps.registry.models import ProductVersion, SupplierVersion


class MatchRun(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requirement = models.ForeignKey(
        BuyerRequirement,
        on_delete=models.PROTECT,
        related_name="match_runs",
    )
    requirement_version = models.PositiveIntegerField()
    # The exact requirement content this run used. Empty when that content was never recorded.
    requirement_snapshot = models.ForeignKey(
        BuyerRequirementVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="match_runs",
    )
    status = models.CharField(max_length=20, choices=Status.choices, db_index=True)
    engine = models.CharField(max_length=50)
    rules_version = models.CharField(max_length=100)
    contract_version = models.CharField(max_length=100, blank=True, default="")
    # Empty until a dictionary version is approved by BNCS (APR-14, NEW-50).
    dictionary_version = models.CharField(max_length=100, blank=True, default="")
    evaluation_date = models.DateField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="match_runs",
    )
    correlation_id = models.CharField(max_length=100, blank=True, default="")
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField()
    candidates_submitted = models.PositiveIntegerField(default=0)
    candidates_eligible = models.PositiveIntegerField(default=0)
    candidates_information_required = models.PositiveIntegerField(default=0)
    candidates_not_eligible = models.PositiveIntegerField(default=0)
    input_versions = models.JSONField(default=list, blank=True)
    error_code = models.CharField(max_length=100, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    error_reference = models.CharField(max_length=100, blank=True, default="")
    run_warnings = models.JSONField(default=list, blank=True)
    excluded_candidates = models.JSONField(default=list, blank=True)
    supplier_status_mapping_version = models.CharField(
        max_length=100, blank=True, default=""
    )

    class Meta:
        ordering: ClassVar[list] = ["-started_at"]
        indexes: ClassVar[list] = [
            models.Index(
                fields=["requirement", "-started_at"], name="matching_run_req_date_idx"
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding or (
            self.pk and MatchRun.objects.filter(pk=self.pk).exists()
        ):
            raise ValidationError(
                "Match runs are append-only.",
                code="immutable_match_run",
            )
        snapshot = self.requirement_snapshot
        if snapshot is not None and (
            str(snapshot.requirement_id) != str(self.requirement_id)
            or snapshot.version != self.requirement_version
        ):
            raise ValidationError(
                "The requirement snapshot must match the run's requirement and version.",
                code="requirement_snapshot_mismatch",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Match runs cannot be deleted.",
            code="immutable_match_run",
        )

    def __str__(self):
        return f"{self.id} ({self.status})"


class MatchResult(models.Model):
    class EligibilityResult(models.TextChoices):
        ELIGIBLE = "ELIGIBLE", "Eligible"
        INFORMATION_REQUIRED = "INFORMATION_REQUIRED", "Information required"
        NOT_ELIGIBLE = "NOT_ELIGIBLE", "Not eligible"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    run = models.ForeignKey(MatchRun, on_delete=models.CASCADE, related_name="results")
    candidate_id = models.CharField(max_length=64)
    supplier_id = models.CharField(max_length=64)
    supplier_version = models.PositiveIntegerField(null=True, blank=True)
    # Exact supplier and product content used by this run (NEW-50, APR-46).
    # Empty when that version was never recorded (rows from before version history).
    supplier_snapshot = models.ForeignKey(
        SupplierVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="match_results",
    )
    product_version = models.PositiveIntegerField(null=True, blank=True)
    product_snapshot = models.ForeignKey(
        ProductVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="match_results",
    )
    evidence_snapshot = models.JSONField(
        default=list,
        blank=True,
        help_text="Full state of each evidence record evaluated for this candidate; empty if not recorded.",
    )
    assessment_id = models.CharField(max_length=64, null=True, blank=True)
    assessment_version = models.PositiveIntegerField(null=True, blank=True)
    readiness_outcome = models.CharField(max_length=50, null=True, blank=True)
    eligibility_result = models.CharField(
        max_length=30, choices=EligibilityResult.choices, db_index=True
    )
    mandatory_findings = models.JSONField(default=list)
    preferences_evaluated = models.BooleanField(default=False)
    preference_findings = models.JSONField(default=list, blank=True)
    preferences_met = models.PositiveIntegerField(default=0)
    preferences_total = models.PositiveIntegerField(default=0)
    explanation = models.JSONField(default=list)
    warnings = models.JSONField(default=list, blank=True)

    class Meta:
        ordering: ClassVar[list] = ["id"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["run", "candidate_id"], name="matching_run_candidate_unique"
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding or (
            self.pk and MatchResult.objects.filter(pk=self.pk).exists()
        ):
            raise ValidationError(
                "Match results are append-only.",
                code="immutable_match_result",
            )
        supplier_snapshot = self.supplier_snapshot
        if supplier_snapshot is not None and (
            str(supplier_snapshot.supplier_id) != str(self.supplier_id)
            or (
                self.supplier_version is not None
                and supplier_snapshot.version != self.supplier_version
            )
        ):
            raise ValidationError(
                "The supplier snapshot must match the result's supplier and version.",
                code="supplier_snapshot_mismatch",
            )
        product_snapshot = self.product_snapshot
        if product_snapshot is not None and (
            str(product_snapshot.product_id) != str(self.candidate_id)
            or (
                self.product_version is not None
                and product_snapshot.version != self.product_version
            )
        ):
            raise ValidationError(
                "The product snapshot must match the result's candidate product and version.",
                code="product_snapshot_mismatch",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Match results cannot be deleted.",
            code="immutable_match_result",
        )

    def __str__(self):
        return f"{self.candidate_id}: {self.eligibility_result}"


class MatchDisposition(models.Model):
    class Outcome(models.TextChoices):
        ACCEPT_FOR_FOLLOW_UP = "ACCEPT_FOR_FOLLOW_UP", "Accept for Follow-up"
        HOLD_FOR_INFORMATION = "HOLD_FOR_INFORMATION", "Hold for Information"
        REJECT = "REJECT", "Reject"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    match_result = models.ForeignKey(
        MatchResult,
        on_delete=models.CASCADE,
        related_name="dispositions",
    )
    outcome = models.CharField(
        max_length=32,
        choices=Outcome.choices,
        help_text="Provisional D-06 choices; confirm before treating as approved.",
    )
    reason = models.TextField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="match_dispositions",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)
    supersedes = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="superseded_by",
    )

    class Meta:
        ordering: ClassVar[list] = ["match_result", "version"]
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(reason__regex=r"\S"),
                name="matching_disposition_reason_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(version__gt=0),
                name="matching_disposition_version_positive",
            ),
            models.UniqueConstraint(
                fields=["match_result", "version"],
                name="matching_disposition_result_version_unique",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk and MatchDisposition.objects.filter(pk=self.pk).exists():
            raise ValidationError(
                "Match dispositions are append-only.",
                code="immutable_match_disposition",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Match dispositions cannot be deleted.",
            code="immutable_match_disposition",
        )

    def __str__(self):
        return f"{self.outcome} for {self.match_result_id} (v{self.version})"
