import uuid

from django.conf import settings
from django.db import models

from apps.demand.models import BuyerRequirement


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
    status = models.CharField(max_length=20, choices=Status.choices, db_index=True)
    engine = models.CharField(max_length=50)
    rules_version = models.CharField(max_length=100)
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
    supplier_status_mapping_version = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["requirement", "-started_at"], name="matching_run_req_date_idx"),
        ]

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
    product_version = models.PositiveIntegerField(null=True, blank=True)
    assessment_id = models.CharField(max_length=64, null=True, blank=True)
    assessment_version = models.PositiveIntegerField(null=True, blank=True)
    readiness_outcome = models.CharField(max_length=50, null=True, blank=True)
    eligibility_result = models.CharField(max_length=30, choices=EligibilityResult.choices, db_index=True)
    mandatory_findings = models.JSONField(default=list)
    preferences_evaluated = models.BooleanField(default=False)
    preference_findings = models.JSONField(default=list, blank=True)
    preferences_met = models.PositiveIntegerField(default=0)
    preferences_total = models.PositiveIntegerField(default=0)
    explanation = models.JSONField(default=list)
    warnings = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["run", "candidate_id"], name="matching_run_candidate_unique"),
        ]

    def __str__(self):
        return f"{self.candidate_id}: {self.eligibility_result}"
