import json
import uuid
from decimal import Decimal
from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from apps.registry.controlled_values import ProductCategoryCode
from apps.registry.models import ProductTypeCode


class RequirementStatus(models.TextChoices):
    """
    Agreed M5 MVP Workflow Statuses.
    D-15 / v1.4 Dictionary: Strictly 3 statuses. No In-Review, On-Hold, or Archived.
    """

    DRAFT = "draft", "Draft"
    READY_FOR_MATCHING = "ready_for_matching", "Ready for matching"
    CLOSED = "closed", "Closed"


class OrderFrequency(models.TextChoices):
    ONE_OFF = "one_off", "One-off"
    MONTHLY = "monthly", "Monthly"
    QUARTERLY = "quarterly", "Quarterly"
    ANNUAL = "annual", "Annual"


class ProductCategory(models.TextChoices):
    """
    Older category values from the Buyer Requirement Field Dictionary v1.4. The five approved
    codes in ProductCategoryCode replace them (D-02, CRQ-001). They stay storable, are flagged
    for the user to correct, and are never mapped to a code (NEW-04).
    """

    AGRICULTURE_AND_FOOD = "Agriculture and Food", "Agriculture and Food"
    TEXTILES = "Textiles", "Textiles"
    ENGINEERING_GOODS = "Engineering Goods", "Engineering Goods"
    ELECTRONIC_GOODS = "Electronic Goods", "Electronic Goods"
    CHEMICALS = "Chemicals", "Chemicals"
    MINERALS_AND_METALS = "Minerals & Metals", "Minerals & Metals"
    MARINE_PRODUCTS = "Marine Products", "Marine Products"


PRODUCT_CATEGORY_CHOICES = [*ProductCategoryCode.choices, *ProductCategory.choices]


# Left out of a version's content: held in the version row itself, or changed by every save.
VERSION_CONTENT_EXCLUDES = ("id", "version", "updated_at")


class BuyerRequirement(models.Model):
    """
    M5: Buyer Procurement Requirement Model (BUY-001 to BUY-032).
    Captures commercial buyer demand with hard mandatory criteria,
    preferred criteria, delivery windows, and matching readiness gates.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Core Organisation & Identity (BUY-002, BUY-003, BUY-004)
    # Stored directly against requirement per Decision D-13 (No separate BuyerProfile)
    buyer_organisation_name = models.CharField(max_length=255, db_index=True)
    buyer_reference = models.CharField(max_length=100, blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="owned_requirements",
    )

    # Product & Categorisation (BUY-005, BUY-006, BUY-007, BUY-008)
    requirement_title = models.CharField(
        max_length=255, blank=True, default="", db_index=True
    )
    # CFG-12 stores ISO 3166-1 alpha-2 codes, so this older default is flagged by the API.
    # Changing it would stop a requirement that omits it from reaching Ready: owners to decide.
    target_market = models.CharField(max_length=100, default="China")
    product_category = models.CharField(
        max_length=100,
        choices=PRODUCT_CATEGORY_CHOICES,
        db_index=True,
    )
    product_type_code = models.CharField(
        max_length=32,
        choices=ProductTypeCode.choices,
        blank=True,
        default="",
    )
    product_specifications = models.TextField(blank=True, default="")

    # Volume & Frequency (BUY-009, BUY-010, BUY-011)
    quantity_value = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    quantity_unit = models.CharField(max_length=50, blank=True, default="")
    order_frequency = models.CharField(
        max_length=50,
        choices=OrderFrequency.choices,
        default=OrderFrequency.ONE_OFF,
    )

    # Target Pricing (BUY-012, BUY-013, BUY-014, BUY-015)
    target_price_min = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    target_price_max = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    currency_code = models.CharField(max_length=10, default="USD")
    price_basis = models.CharField(max_length=50, blank=True, default="FOB")
    price_unit = models.CharField(max_length=30, blank=True, default="")

    # Delivery & Logistics (BUY-017, BUY-018, BUY-019, BUY-020, BUY-021)
    delivery_location = models.CharField(max_length=255, blank=True, default="")
    delivery_window_start = models.DateField(null=True, blank=True)
    delivery_window_end = models.DateField(null=True, blank=True)
    required_lead_time_value = models.PositiveIntegerField(null=True, blank=True)
    required_lead_time_unit = models.CharField(
        max_length=30, blank=True, default="DAYS"
    )

    # Structured Eligibility & Preference Criteria (BUY-016, BUY-022, BUY-023, BUY-024, BUY-025)
    mandatory_criteria = models.JSONField(
        default=list,
        blank=True,
        help_text="Hard eligibility rules candidates must pass before scoring.",
    )
    preferred_criteria = models.JSONField(
        default=list,
        blank=True,
        help_text="Weighted preferences used for candidate ranking.",
    )
    required_evidence = models.JSONField(
        default=list,
        blank=True,
        help_text="Specific certificates or documents required from suppliers.",
    )
    priority_weights = models.JSONField(default=dict, blank=True)
    buyer_preferences = models.JSONField(default=dict, blank=True)
    requirement_notes = models.TextField(blank=True, default="")

    # Lifecycle & Concurrency (BUY-028, BUY-030)
    requirement_status = models.CharField(
        max_length=30,
        choices=RequirementStatus.choices,
        default=RequirementStatus.DRAFT,
        db_index=True,
    )
    version = models.PositiveIntegerField(
        default=1,
        help_text="Optimistic concurrency tracking version.",
    )

    # Metadata & Auditing (BUY-031)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_requirements",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at"]
        verbose_name = "Buyer Requirement"
        verbose_name_plural = "Buyer Requirements"
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(product_type_code__in=["", *ProductTypeCode.values]),
                name="demand_requirement_type_code_valid",
            ),
        ]

    def __str__(self):
        title = (
            self.requirement_title or f"Requirement for {self.buyer_organisation_name}"
        )
        return f"{title} [{self.get_requirement_status_display()}]"

    def content(self):
        """Every stored field except the version number and bookkeeping, as plain JSON values."""
        values = {
            field.attname: getattr(self, field.attname)
            for field in self._meta.concrete_fields
            if field.name not in VERSION_CONTENT_EXCLUDES
        }
        return json.loads(json.dumps(values, cls=DjangoJSONEncoder))

    def evaluate_readiness(self):
        """
        Calculates BUY-032 completeness readiness and its blocking reasons.
        Returns: (is_ready: bool, blocking_reasons: list[str])
        """
        reasons = []

        if not self.buyer_organisation_name or not self.buyer_organisation_name.strip():
            reasons.append("Buyer organisation name is required.")

        if not self.target_market or not self.target_market.strip():
            reasons.append("Target destination market must be specified.")

        if not self.product_category or not self.product_category.strip():
            reasons.append("Product category classification is required.")

        if self.quantity_value is None or self.quantity_value <= Decimal(0):
            reasons.append("Positive procurement quantity is required.")

        if not self.quantity_unit or not self.quantity_unit.strip():
            reasons.append("Approved quantity measurement unit is required.")

        if not self.delivery_location or not self.delivery_location.strip():
            reasons.append("Delivery destination port or city in China is required.")

        if not self.product_specifications or not self.product_specifications.strip():
            reasons.append(
                "Product specifications are required for matching readiness."
            )

        # Conditional Pricing Gate
        has_min = self.target_price_min is not None
        has_max = self.target_price_max is not None
        if has_min or has_max:
            if not self.currency_code or not self.currency_code.strip():
                reasons.append(
                    "Currency code is required when target pricing is specified."
                )
            if not self.price_basis or not self.price_basis.strip():
                reasons.append(
                    "Price basis (e.g., FOB, CIF) is required when target pricing is specified."
                )
            if has_min and self.target_price_min <= Decimal(0):
                reasons.append("Minimum target price must be greater than zero.")
            if has_max and self.target_price_max <= Decimal(0):
                reasons.append("Maximum target price must be greater than zero.")
            if has_min and has_max and self.target_price_min > self.target_price_max:
                reasons.append(
                    "Maximum target price cannot be less than minimum target price."
                )

        is_ready = len(reasons) == 0
        return is_ready, reasons


class BuyerRequirementVersion(models.Model):
    """
    A full, append-only copy of a requirement at one version number (ISSUE-008, ISSUE-042).
    Who made the change, and why, is in the audit event written with it.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requirement = models.ForeignKey(
        BuyerRequirement,
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version = models.PositiveIntegerField(
        help_text="Same number as BuyerRequirement.version."
    )
    content = models.JSONField(encoder=DjangoJSONEncoder)
    backfilled = models.BooleanField(
        default=False,
        help_text="Copied by the migration, not recorded when the version was made.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["requirement_id", "version"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["requirement", "version"],
                name="demand_requirement_version_unique",
            ),
        ]

    def __str__(self):
        return f"{self.requirement_id} v{self.version}"

    @classmethod
    def record(cls, requirement):
        """
        Store the saved requirement at its current version. Call it in the same transaction as
        the change: the row lock makes PostgreSQL refuse a call made outside one.
        """
        saved = BuyerRequirement.objects.select_for_update().get(pk=requirement.pk)
        return cls.objects.create(
            requirement=saved, version=saved.version, content=saved.content()
        )

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                "Requirement versions are append-only.",
                code="immutable_requirement_version",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Requirement versions cannot be deleted.",
            code="immutable_requirement_version",
        )
