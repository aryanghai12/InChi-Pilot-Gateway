import json
import uuid
from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

# Left out of a version's content: held in the version row itself, or changed by every save.
VERSION_CONTENT_EXCLUDES = ("id", "version", "updated_at")


class SupplierStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    COMPLETE = "complete", "Complete"
    ARCHIVED = "archived", "Archived"


class ProductStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"


class ProductTypeCode(models.TextChoices):
    CUMIN_SEEDS = "CUMIN_SEEDS", "Cumin seeds"
    BLACK_PEPPER = "BLACK_PEPPER", "Black pepper"


class EvidenceSubjectType(models.TextChoices):
    SUPPLIER = "supplier", "Supplier"
    PRODUCT = "product", "Product"


class SupplierType(models.TextChoices):
    MANUFACTURER = "manufacturer", "Manufacturer"
    MERCHANT_EXPORTER = "merchant_exporter", "Merchant Exporter"
    TRADER = "trader", "Trader / Aggregator"


class TranslationStatus(models.TextChoices):
    NOT_PROVIDED = "not_provided", "Not provided"
    PROVIDED_UNREVIEWED = "provided_unreviewed", "Provided – unreviewed"
    REVIEWED = "reviewed", "Reviewed"


class QuantityUnit(models.TextChoices):
    """
    The five units approved under CFG-03, plus two older units that stay storable so the
    user can correct them. The API flags the older units (NEW-04).
    """

    PIECE = "PIECE", "Pieces"
    KILOGRAM = "KILOGRAM", "Kilograms"
    METRIC_TONNE = "METRIC_TONNE", "Metric tonnes"
    LITRE = "LITRE", "Litres"
    CARTON = "CARTON", "Cartons"
    # Not approved: flagged, never converted.
    BOXES = "BOXES", "Boxes"
    CONTAINERS = "CONTAINERS", "Containers"


class CapacityPeriod(models.TextChoices):
    MONTH = "MONTH", "Per Month"
    YEAR = "YEAR", "Per Year"
    QUARTER = "QUARTER", "Per Quarter"


class CurrencyCode(models.TextChoices):
    USD = "USD", "US Dollar"
    INR = "INR", "Indian Rupee"
    CNY = "CNY", "Chinese Yuan"
    EUR = "EUR", "Euro"


class LeadTimeUnit(models.TextChoices):
    """Only DAYS is approved (CFG-09). Weeks and months are flagged, never converted."""

    DAYS = "DAYS", "Days"
    WEEKS = "WEEKS", "Weeks"
    MONTHS = "MONTHS", "Months"


class Supplier(models.Model):
    """
    M2: Supplier Registry Model.
    Lifecycle states: Draft, Complete, Archived.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    legal_name = models.CharField(max_length=255, blank=True, default="", db_index=True)
    trade_name = models.CharField(max_length=255, blank=True, default="")
    country_of_registration = models.CharField(
        max_length=2, default="IN", db_index=True
    )
    supplier_type = models.CharField(
        max_length=30,
        choices=SupplierType.choices,
        blank=True,
        default="",
        db_index=True,
    )
    address = models.TextField(blank=True, default="")
    contact_name = models.CharField(max_length=150, blank=True, default="")
    contact_email = models.EmailField(blank=True, default="")
    contact_phone = models.CharField(max_length=50, blank=True, default="")
    industry_description = models.TextField(blank=True, default="")

    record_status = models.CharField(
        max_length=20,
        choices=SupplierStatus.choices,
        default=SupplierStatus.DRAFT,
        db_index=True,
    )

    version = models.PositiveIntegerField(
        default=1,
        help_text="Optimistic concurrency tracking version.",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_suppliers",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"
        ordering: ClassVar[list] = ["-created_at"]

    def __str__(self):
        name = self.legal_name or self.trade_name or "Unnamed Supplier"
        return f"{name} ({self.get_record_status_display()})"

    def content(self):
        """Every stored field except the version number and bookkeeping, as plain JSON values."""
        values = {
            field.attname: getattr(self, field.attname)
            for field in self._meta.concrete_fields
            if field.name not in VERSION_CONTENT_EXCLUDES
        }
        return json.loads(json.dumps(values, cls=DjangoJSONEncoder))


class Product(models.Model):
    """
    M3: Product Catalogue Model.
    Associated strictly with a Supplier.
    Supports Mandarin fields (M3-AC4) and optimistic concurrency.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="products",
    )
    product_name = models.CharField(max_length=255, db_index=True)
    product_category = models.CharField(max_length=100, db_index=True)
    product_type_code = models.CharField(
        max_length=32,
        choices=ProductTypeCode.choices,
        blank=True,
        default="",
    )
    description = models.TextField(blank=True, default="")
    record_status = models.CharField(
        max_length=20,
        choices=ProductStatus.choices,
        default=ProductStatus.ACTIVE,
        db_index=True,
    )

    # Mandarin fields (M3-AC4 / D-14)
    product_name_zh = models.CharField(max_length=255, blank=True, default="")
    short_description_zh = models.TextField(blank=True, default="")
    translation_status = models.CharField(
        max_length=30,
        choices=TranslationStatus.choices,
        default=TranslationStatus.NOT_PROVIDED,
    )

    # ISO 3166-1 alpha-2 code (CFG-12). Blank means not entered: no country is assumed (ISSUE-030).
    origin = models.CharField(max_length=100, blank=True, default="")
    specifications = models.TextField(blank=True, default="")
    # Dictionary v0.9.2 attributes, {"spec.moisture_content": {"value": 9.0, "unit": "PCT_MASS"}}
    # (NEW-54, APR-14). Checked by dictionary_attributes.py; empty while the switch is off.
    declared_attributes = models.JSONField(default=dict, blank=True)

    # Minimum Order Quantity (MOQ)
    moq_value = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    moq_unit = models.CharField(
        max_length=30, choices=QuantityUnit.choices, blank=True, default=""
    )

    # Indicative Price Range
    price_min = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    price_max = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    currency = models.CharField(
        max_length=3, choices=CurrencyCode.choices, default=CurrencyCode.USD
    )
    price_basis = models.CharField(max_length=50, blank=True, default="")
    price_unit = models.CharField(max_length=30, blank=True, default="")

    # Capacity
    capacity_quantity = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    capacity_unit = models.CharField(
        max_length=30, choices=QuantityUnit.choices, blank=True, default=""
    )
    capacity_period = models.CharField(
        max_length=30, choices=CapacityPeriod.choices, blank=True, default=""
    )

    # Lead Time
    lead_time_value = models.PositiveIntegerField(null=True, blank=True)
    lead_time_unit = models.CharField(
        max_length=30, choices=LeadTimeUnit.choices, blank=True, default=""
    )

    version = models.PositiveIntegerField(
        default=1,
        help_text="Optimistic concurrency tracking version.",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_products",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering: ClassVar[list] = ["-created_at"]
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(product_type_code__in=["", *ProductTypeCode.values]),
                name="registry_product_type_code_valid",
            ),
        ]

    def __str__(self):
        return f"{self.product_name} - {self.supplier.legal_name or 'Supplier'}"

    def content(self):
        """Every stored field except the version number and bookkeeping, as plain JSON values."""
        values = {
            field.attname: getattr(self, field.attname)
            for field in self._meta.concrete_fields
            if field.name not in VERSION_CONTENT_EXCLUDES
        }
        return json.loads(json.dumps(values, cls=DjangoJSONEncoder))


class SupplierVersion(models.Model):
    """
    A full, append-only copy of a supplier at one version number (NEW-50, APR-46).
    Follows the BuyerRequirementVersion pattern so past match runs remain retrievable.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version = models.PositiveIntegerField(help_text="Same number as Supplier.version.")
    content = models.JSONField(encoder=DjangoJSONEncoder)
    backfilled = models.BooleanField(
        default=False,
        help_text="Copied by the migration, not recorded when the version was made.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["supplier_id", "version"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["supplier", "version"],
                name="registry_supplier_version_unique",
            ),
        ]

    def __str__(self):
        return f"{self.supplier_id} v{self.version}"

    @classmethod
    def record(cls, supplier):
        """
        Store the saved supplier at its current version. Call it in the same transaction as
        the change: the row lock makes PostgreSQL refuse a call made outside one.
        """
        saved = Supplier.objects.select_for_update().get(pk=supplier.pk)
        return cls.objects.create(
            supplier=saved, version=saved.version, content=saved.content()
        )

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                "Supplier versions are append-only.",
                code="immutable_supplier_version",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Supplier versions cannot be deleted.",
            code="immutable_supplier_version",
        )


class ProductVersion(models.Model):
    """
    A full, append-only copy of a product at one version number (NEW-50, APR-46).
    Follows the BuyerRequirementVersion pattern so past match runs remain retrievable.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="versions",
    )
    version = models.PositiveIntegerField(help_text="Same number as Product.version.")
    content = models.JSONField(encoder=DjangoJSONEncoder)
    backfilled = models.BooleanField(
        default=False,
        help_text="Copied by the migration, not recorded when the version was made.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["product_id", "version"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["product", "version"],
                name="registry_product_version_unique",
            ),
        ]

    def __str__(self):
        return f"{self.product_id} v{self.version}"

    @classmethod
    def record(cls, product):
        """
        Store the saved product at its current version. Call it in the same transaction as
        the change: the row lock makes PostgreSQL refuse a call made outside one.
        """
        saved = Product.objects.select_for_update().get(pk=product.pk)
        return cls.objects.create(
            product=saved, version=saved.version, content=saved.content()
        )

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                "Product versions are append-only.",
                code="immutable_product_version",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Product versions cannot be deleted.",
            code="immutable_product_version",
        )


class EvidenceItem(models.Model):
    """
    Evidence metadata record (EVD-01 to EVD-10).
    References supporting documentation without binary file uploads.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject_type = models.CharField(
        max_length=20,
        choices=EvidenceSubjectType.choices,
    )
    subject_id = models.UUIDField()
    # Keep these FK mirrors until the runtime API contract has switched to the subject pair.
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        related_name="evidence_items",
        null=True,
        blank=True,
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="evidence_items",
        null=True,
        blank=True,
    )
    document_type = models.CharField(max_length=100)
    evidence_reference = models.CharField(max_length=255)
    document_name = models.CharField(max_length=255, blank=True, default="")
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    # Laboratory report validity fields (APR-45, APR-48, NEW-40).
    # Age is measured from test_date to the matching evaluation date (90 calendar days).
    test_date = models.DateField(
        null=True,
        blank=True,
        help_text="Laboratory report test date used for the 90-day validity window (APR-45, NEW-40).",
    )
    lot_number = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="Tested lot or batch identifier (APR-45, NEW-40).",
    )
    presence_status = models.CharField(max_length=50, default="provided")
    review_status = models.CharField(max_length=50, default="unreviewed")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Evidence Item"
        verbose_name_plural = "Evidence Items"
        ordering: ClassVar[list] = ["-created_at"]
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=(
                    models.Q(supplier__isnull=False, product__isnull=True)
                    | models.Q(supplier__isnull=True, product__isnull=False)
                ),
                name="registry_evidence_exactly_one_parent",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    subject_type__in=EvidenceSubjectType.values,
                ),
                name="registry_evidence_subject_type_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        subject_type=EvidenceSubjectType.SUPPLIER,
                        subject_id=models.F("supplier_id"),
                        product__isnull=True,
                    )
                    | models.Q(
                        subject_type=EvidenceSubjectType.PRODUCT,
                        subject_id=models.F("product_id"),
                        supplier__isnull=True,
                    )
                ),
                name="registry_evidence_subject_matches_parent",
            ),
        ]

    def _sync_subject_fields(self):
        if self._state.adding:
            subject_is_set = (
                self.subject_type is not None and self.subject_id is not None
            )
            if subject_is_set:
                self._sync_legacy_parent()
                return True
            if bool(self.supplier_id) != bool(self.product_id):
                self._sync_subject_from_legacy_parent()
                return True
            return False

        previous = (
            type(self)
            .objects.only("subject_type", "subject_id", "supplier_id", "product_id")
            .get(pk=self.pk)
        )
        subject_changed = (
            self.subject_type != previous.subject_type
            or self.subject_id != previous.subject_id
        )
        legacy_parent_changed = (
            self.supplier_id != previous.supplier_id
            or self.product_id != previous.product_id
        )

        if subject_changed and legacy_parent_changed:
            expected_parent = (
                (self.subject_id, None)
                if self.subject_type == EvidenceSubjectType.SUPPLIER
                else (None, self.subject_id)
                if self.subject_type == EvidenceSubjectType.PRODUCT
                else (None, None)
            )
            if (self.supplier_id, self.product_id) != expected_parent:
                raise ValidationError(
                    "Evidence subject and legacy parent fields must identify the same record."
                )
            return False
        if subject_changed:
            self._sync_legacy_parent()
            return True
        if legacy_parent_changed and bool(self.supplier_id) != bool(self.product_id):
            self._sync_subject_from_legacy_parent()
            return True
        return False

    def _sync_legacy_parent(self):
        if self.subject_type == EvidenceSubjectType.SUPPLIER:
            self.supplier_id = self.subject_id
            self.product_id = None
        elif self.subject_type == EvidenceSubjectType.PRODUCT:
            self.product_id = self.subject_id
            self.supplier_id = None
        else:
            raise ValidationError({"subject_type": "Choose supplier or product."})

    def _sync_subject_from_legacy_parent(self):
        if self.supplier_id:
            self.subject_type = EvidenceSubjectType.SUPPLIER
            self.subject_id = self.supplier_id
        elif self.product_id:
            self.subject_type = EvidenceSubjectType.PRODUCT
            self.subject_id = self.product_id

    def save(self, *args, **kwargs):
        synced = self._sync_subject_fields()
        if synced and kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "subject_type",
                "subject_id",
                "supplier",
                "product",
            }
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.document_type} ({self.evidence_reference})"


class ConfirmedEvidenceFailure(models.Model):
    """
    A Reviewer's confirmation that one evidence record fails for one buyer requirement
    (CFG-01). Append-only. It applies only within the scope stored here (APR-43, NEW-39).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidence_item = models.ForeignKey(
        EvidenceItem,
        on_delete=models.PROTECT,
        related_name="confirmed_failures",
    )
    # Scope. Empty on confirmations made before NEW-39: they apply to no requirement until a
    # Reviewer confirms again. The tested lot is added with NEW-40.
    requirement = models.ForeignKey(
        "demand.BuyerRequirement",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="confirmed_evidence_failures",
    )
    subject_type = models.CharField(
        max_length=20,
        choices=EvidenceSubjectType.choices,
        blank=True,
        default="",
    )
    subject_id = models.UUIDField(null=True, blank=True)
    # The document's dates when the failure was confirmed. History only: never compared.
    issue_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    # Tested lot when the failure was confirmed (NEW-39, NEW-40).
    # When set, the confirmed failure applies only to evidence for the same lot.
    lot_number = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text="Tested lot identifier limiting a lab-report failure to that lot (NEW-39, NEW-40).",
    )
    criterion_id = models.CharField(max_length=100)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="confirmed_evidence_failures",
    )
    reason = models.TextField()
    audit_event = models.OneToOneField(
        "audit.AuditEvent",
        on_delete=models.PROTECT,
        related_name="confirmed_evidence_failure",
    )
    confirmed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["-confirmed_at"]
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(criterion_id__regex=r"\S"),
                name="registry_confirmed_failure_criterion_nonempty",
            ),
            models.CheckConstraint(
                condition=models.Q(reason__regex=r"\S"),
                name="registry_confirmed_failure_reason_nonempty",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        requirement__isnull=True,
                        subject_type="",
                        subject_id__isnull=True,
                        issue_date__isnull=True,
                        expiry_date__isnull=True,
                        lot_number="",
                    )
                    | models.Q(
                        requirement__isnull=False,
                        subject_type__in=EvidenceSubjectType.values,
                        subject_id__isnull=False,
                    )
                ),
                name="registry_confirmed_failure_scope_complete",
            ),
        ]

    def applies_to(self, requirement_id, evidence) -> bool:
        """
        True if this failure counts for the requirement, given the evidence as it is now.

        The failure stays with its evidence record: it does not end on expiry or when the
        dates are corrected. A renewed document is a new record (APR-43, BNCS 25 Dec 2026).
        """
        return (
            self.requirement_id is not None
            and str(self.requirement_id) == str(requirement_id)
            and self.subject_type == evidence.subject_type
            and self.subject_id == evidence.subject_id
            and (not self.lot_number or self.lot_number == evidence.lot_number)
        )

    def save(self, *args, **kwargs):
        if self.pk and ConfirmedEvidenceFailure.objects.filter(pk=self.pk).exists():
            raise ValidationError(
                "Confirmed evidence failures are append-only.",
                code="immutable_confirmed_evidence_failure",
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Confirmed evidence failures cannot be deleted.",
            code="immutable_confirmed_evidence_failure",
        )
