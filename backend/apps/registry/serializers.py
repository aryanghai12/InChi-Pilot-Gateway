import re
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.demand.models import BuyerRequirement
from apps.matching.services.request_builder import (
    evidence_type_token,
    mandatory_evidence_types,
)
from apps.readiness.models import EvidenceCondition
from apps.registry.controlled_values import legacy_fields, normalise_unit
from apps.registry.dictionary_attributes import declared_attribute_errors
from apps.registry.models import (
    ConfirmedEvidenceFailure,
    CurrencyCode,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductTypeCode,
    Supplier,
    SupplierStatus,
    SupplierType,
    TranslationStatus,
)
from config.exceptions import ensure_version_current


class SupplierSerializer(serializers.ModelSerializer):
    """
    M2: Serializer for Supplier Registry.
    Supports partial draft save, complete transition validation, and version concurrency.
    Provides backward and dual compatibility with Next.js frontend contracts.
    """

    supplier_id = serializers.UUIDField(source="id", read_only=True)
    # CFG-12 / NEW-04: an ISO 3166-1 alpha-2 code only. Lower case is upper-cased; country
    # names and three-letter codes ("India", "IND", "China") are refused, never converted.
    country_of_registration = serializers.RegexField(
        regex=r"^[A-Za-z]{2}$",
        required=False,
        error_messages={
            "invalid": (
                "Enter a two-letter ISO 3166-1 alpha-2 country code, for example IN or CN. "
                "Country names and three-letter codes are not converted (CFG-12)."
            )
        },
        help_text="ISO 3166-1 alpha-2 code, e.g. IN or CN (CFG-12). Lower case is accepted.",
    )

    class Meta:
        model = Supplier
        fields = (
            "id",
            "supplier_id",
            "legal_name",
            "trade_name",
            "country_of_registration",
            "supplier_type",
            "address",
            "contact_name",
            "contact_email",
            "contact_phone",
            "industry_description",
            "record_status",
            "version",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "supplier_id",
            "created_by",
            "created_at",
            "updated_at",
        )

    def to_internal_value(self, data):
        # Allow mutable copy
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)

        # Map frontend address alias
        if "address_registration_reference" in data_copy and "address" not in data_copy:
            data_copy["address"] = data_copy.get("address_registration_reference")

        # Map nested contact_details structure
        if "contact_details" in data_copy and isinstance(
            data_copy["contact_details"], dict
        ):
            cd = data_copy["contact_details"]
            if cd.get("contact_name") and "contact_name" not in data_copy:
                data_copy["contact_name"] = cd.get("contact_name")
            if cd.get("email") and "contact_email" not in data_copy:
                data_copy["contact_email"] = cd.get("email")
            if cd.get("phone") and "contact_phone" not in data_copy:
                data_copy["contact_phone"] = cd.get("phone")

        # Normalize enum casing (Title Case -> lowercase)
        if "supplier_type" in data_copy and isinstance(data_copy["supplier_type"], str):
            st = data_copy["supplier_type"].strip().lower()
            if "manufacturer" in st:
                data_copy["supplier_type"] = SupplierType.MANUFACTURER
            elif "trader" in st or "distributor" in st:
                data_copy["supplier_type"] = SupplierType.TRADER
            elif "merchant" in st or "exporter" in st:
                data_copy["supplier_type"] = SupplierType.MERCHANT_EXPORTER

        if "record_status" in data_copy and isinstance(data_copy["record_status"], str):
            rs = data_copy["record_status"].strip().lower()
            if rs in [choice.value for choice in SupplierStatus]:
                data_copy["record_status"] = rs

        return super().to_internal_value(data_copy)

    def validate_country_of_registration(self, value):
        # CFG-12: the code is stored as given (upper case); nothing is mapped.
        return value.upper()

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Expose friendly frontend properties
        ret["supplier_id"] = str(instance.id)
        ret["address_registration_reference"] = instance.address or ""
        ret["contact_details"] = {
            "contact_name": instance.contact_name or "",
            "email": instance.contact_email or "",
            "phone": instance.contact_phone or "",
        }
        return ret

    def validate(self, attrs):
        record_status = attrs.get(
            "record_status",
            getattr(self.instance, "record_status", SupplierStatus.DRAFT),
        )
        legal_name = attrs.get(
            "legal_name", getattr(self.instance, "legal_name", "")
        ).strip()
        country = attrs.get(
            "country_of_registration",
            getattr(self.instance, "country_of_registration", ""),
        ).strip()
        supplier_type = attrs.get(
            "supplier_type", getattr(self.instance, "supplier_type", "")
        ).strip()

        # Validation gate for Complete status (D-01 / D-02)
        if record_status == SupplierStatus.COMPLETE:
            errors = {}
            if not legal_name:
                errors["legal_name"] = [
                    "Legal / registered business name is required to mark supplier as Complete."
                ]
            if not country:
                errors["country_of_registration"] = [
                    "Country of registration is required to mark supplier as Complete."
                ]
            if not supplier_type:
                errors["supplier_type"] = [
                    "Supplier type classification is required to mark supplier as Complete."
                ]
            if errors:
                raise serializers.ValidationError(errors)

        return attrs

    def update(self, instance, validated_data):
        # Concurrency check (M2-AC7)
        # NEW-26: compare the validated integer, not the raw request value.
        ensure_version_current(
            instance,
            validated_data.get("version"),
            "This supplier record has been modified by another process. Please refresh.",
        )

        # Increment version on update
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)


PRODUCT_CONTROLLED_FIELDS = {
    "product_category": "category",
    "origin": "country",
    "moq_unit": "unit",
    "capacity_unit": "unit",
    "price_unit": "unit",
    "lead_time_unit": "lead_time_unit",
}


class DictionaryAttributeSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()
    codes = serializers.ListField(child=serializers.CharField())
    unit = serializers.CharField(allow_blank=True)
    operators = serializers.ListField(child=serializers.CharField())


class DictionaryAttributesSerializer(serializers.Serializer):
    """Whether the dictionary attributes are active and, if so, how to enter them (NEW-54)."""

    enabled = serializers.BooleanField()
    dictionary_version = serializers.CharField(allow_blank=True)
    attributes = DictionaryAttributeSerializer(many=True)


class ProductSerializer(serializers.ModelSerializer):
    """
    M3: Serializer for Product Catalogue.
    Enforces mandatory units, numeric bounds, Mandarin consistency, and version concurrency.
    Supports dual contract compatibility with frontend field names.
    """

    product_id = serializers.UUIDField(source="id", read_only=True)
    supplier_name = serializers.CharField(source="supplier.legal_name", read_only=True)
    # CFG-04 (BNCS v1.3 confirmation, 14 Dec 2026): the active product types are CUMIN_SEEDS
    # and BLACK_PEPPER. Required on create and full update; a partial update validates it only
    # when sent. The model still allows "" for legacy rows only (PR #159).
    product_type_code = serializers.ChoiceField(
        choices=ProductTypeCode.choices,
        allow_blank=False,
        help_text="CUMIN_SEEDS or BLACK_PEPPER (the active Agriculture & Food product types).",
    )
    legacy_fields = serializers.SerializerMethodField(
        help_text="Fields whose stored value is not an approved code and needs correcting.",
    )

    class Meta:
        model = Product
        fields = (
            "id",
            "product_id",
            "supplier",
            "supplier_name",
            "product_name",
            "product_category",
            "product_type_code",
            "record_status",
            "description",
            "product_name_zh",
            "short_description_zh",
            "translation_status",
            "origin",
            "specifications",
            "declared_attributes",
            "moq_value",
            "moq_unit",
            "price_min",
            "price_max",
            "currency",
            "price_basis",
            "price_unit",
            "capacity_quantity",
            "capacity_unit",
            "capacity_period",
            "lead_time_value",
            "lead_time_unit",
            "legacy_fields",
            "version",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "product_id",
            "supplier_name",
            "record_status",
            "created_by",
            "created_at",
            "updated_at",
        )

    def get_legacy_fields(self, obj) -> list[str]:
        return legacy_fields(obj, PRODUCT_CONTROLLED_FIELDS)

    def validate_declared_attributes(self, value):
        # A full-form save that sends the stored value back is not a change.
        if self.instance is not None and value == self.instance.declared_attributes:
            return value
        errors = declared_attribute_errors(value)
        if errors:
            raise serializers.ValidationError(errors)
        return value

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)

        # Map supplier_id -> supplier
        if "supplier_id" in data_copy and "supplier" not in data_copy:
            data_copy["supplier"] = data_copy.get("supplier_id")

        # Map MOQ aliases
        if "minimum_order_quantity" in data_copy and "moq_value" not in data_copy:
            data_copy["moq_value"] = data_copy.get("minimum_order_quantity")
        if "minimum_order_unit" in data_copy and "moq_unit" not in data_copy:
            data_copy["moq_unit"] = data_copy.get("minimum_order_unit")

        # Normalise the spelling of approved units; other values are kept and flagged (NEW-04)
        for unit_field in ("moq_unit", "capacity_unit", "price_unit"):
            if unit_field in data_copy:
                data_copy[unit_field] = normalise_unit(data_copy[unit_field])

        if "capacity_period" in data_copy and isinstance(
            data_copy["capacity_period"], str
        ):
            cp = data_copy["capacity_period"].strip().upper()
            if "MONTH" in cp:
                data_copy["capacity_period"] = "MONTH"
            elif "YEAR" in cp:
                data_copy["capacity_period"] = "YEAR"
            elif "QUARTER" in cp:
                data_copy["capacity_period"] = "QUARTER"

        # Map lead time unit
        if "lead_time_unit" in data_copy and isinstance(
            data_copy["lead_time_unit"], str
        ):
            ltu = data_copy["lead_time_unit"].strip().upper()
            if "DAY" in ltu:
                data_copy["lead_time_unit"] = "DAYS"
            elif "WEEK" in ltu:
                data_copy["lead_time_unit"] = "WEEKS"
            elif "MONTH" in ltu:
                data_copy["lead_time_unit"] = "MONTHS"

        # Map price aliases
        if "indicative_price_min" in data_copy and "price_min" not in data_copy:
            data_copy["price_min"] = data_copy.get("indicative_price_min")
        if "indicative_price_max" in data_copy and "price_max" not in data_copy:
            data_copy["price_max"] = data_copy.get("indicative_price_max")

        # Normalize translation status
        if "translation_status" in data_copy and isinstance(
            data_copy["translation_status"], str
        ):
            ts = data_copy["translation_status"].strip().lower()
            if "not provided" in ts or "not_provided" in ts:
                data_copy["translation_status"] = TranslationStatus.NOT_PROVIDED
            elif "unreviewed" in ts or "provided" in ts:
                data_copy["translation_status"] = TranslationStatus.PROVIDED_UNREVIEWED
            elif "reviewed" in ts:
                data_copy["translation_status"] = TranslationStatus.REVIEWED

        return super().to_internal_value(data_copy)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Expose friendly frontend properties
        ret["product_id"] = str(instance.id)
        ret["supplier_id"] = str(instance.supplier_id)
        ret["minimum_order_quantity"] = (
            float(instance.moq_value) if instance.moq_value is not None else None
        )
        ret["minimum_order_unit"] = instance.moq_unit or ""
        ret["indicative_price_min"] = (
            float(instance.price_min) if instance.price_min is not None else None
        )
        ret["indicative_price_max"] = (
            float(instance.price_max) if instance.price_max is not None else None
        )
        return ret

    def validate(self, attrs):
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        if supplier and supplier.record_status == SupplierStatus.ARCHIVED:
            raise serializers.ValidationError(
                {"supplier": ["Cannot add or edit products for an archived supplier."]}
            )

        errors = {}

        # MOQ validation
        moq_value = attrs.get("moq_value", getattr(self.instance, "moq_value", None))
        moq_unit = attrs.get("moq_unit", getattr(self.instance, "moq_unit", ""))
        if moq_value is not None:
            if moq_value <= Decimal(0):
                errors["moq_value"] = [
                    "Minimum order quantity must be greater than zero."
                ]
            if not moq_unit:
                errors["moq_unit"] = [
                    "Minimum order unit is required when MOQ is provided."
                ]

        # Pricing validation (M3-AC2 / QA-003)
        price_min = attrs.get("price_min", getattr(self.instance, "price_min", None))
        price_max = attrs.get("price_max", getattr(self.instance, "price_max", None))
        has_pricing = price_min is not None or price_max is not None

        if has_pricing:
            # ISSUE-009: the currency must be sent explicitly when pricing is created or changed
            # (QA-003). A partial edit that leaves the prices alone keeps the stored currency.
            pricing_sent = "price_min" in attrs or "price_max" in attrs
            currency = attrs.get("currency", getattr(self.instance, "currency", None))
            if (self.instance is None or pricing_sent) and "currency" not in attrs:
                errors["currency"] = [
                    "Currency is required when product pricing is specified."
                ]
            elif currency not in [c.value for c in CurrencyCode]:
                errors["currency"] = [f"'{currency}' is not an approved currency code."]

        if price_min is not None and price_min <= Decimal(0):
            errors["price_min"] = ["Minimum price must be greater than zero."]
        if price_max is not None and price_max <= Decimal(0):
            errors["price_max"] = ["Maximum price must be greater than zero."]
        if price_min is not None and price_max is not None and price_min > price_max:
            errors["price_max"] = ["Maximum price cannot be less than minimum price."]

        # Capacity validation
        cap_qty = attrs.get(
            "capacity_quantity", getattr(self.instance, "capacity_quantity", None)
        )
        cap_unit = attrs.get(
            "capacity_unit", getattr(self.instance, "capacity_unit", "")
        )
        cap_period = attrs.get(
            "capacity_period", getattr(self.instance, "capacity_period", "")
        )
        if cap_qty is not None:
            if cap_qty <= Decimal(0):
                errors["capacity_quantity"] = [
                    "Capacity quantity must be greater than zero."
                ]
            if not cap_unit:
                errors["capacity_unit"] = [
                    "Capacity unit is required when capacity is provided."
                ]
            if not cap_period:
                errors["capacity_period"] = [
                    "Capacity period is required when capacity is provided."
                ]

        # Lead time validation
        lt_val = attrs.get(
            "lead_time_value", getattr(self.instance, "lead_time_value", None)
        )
        lt_unit = attrs.get(
            "lead_time_unit", getattr(self.instance, "lead_time_unit", "")
        )
        if lt_val is not None:
            if lt_val <= 0:
                errors["lead_time_value"] = [
                    "Lead time value must be greater than zero."
                ]
            if not lt_unit:
                errors["lead_time_unit"] = [
                    "Lead time unit is required when lead time is provided."
                ]

        # Mandarin fields consistency (M3-AC4)
        name_zh = attrs.get(
            "product_name_zh", getattr(self.instance, "product_name_zh", "")
        ).strip()
        desc_zh = attrs.get(
            "short_description_zh", getattr(self.instance, "short_description_zh", "")
        ).strip()
        trans_status = attrs.get(
            "translation_status",
            getattr(
                self.instance, "translation_status", TranslationStatus.NOT_PROVIDED
            ),
        )

        if not name_zh and not desc_zh:
            attrs["translation_status"] = TranslationStatus.NOT_PROVIDED
        elif (name_zh or desc_zh) and trans_status == TranslationStatus.NOT_PROVIDED:
            attrs["translation_status"] = TranslationStatus.PROVIDED_UNREVIEWED

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def update(self, instance, validated_data):
        # Concurrency check
        # NEW-26: compare the validated integer, not the raw request value.
        ensure_version_current(
            instance,
            validated_data.get("version"),
            "This product record has been modified by another process. Please refresh.",
        )

        # Increment version on update
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)


EXACTLY_ONE_PARENT = "Evidence must be linked to exactly one supplier or one product."
SUBJECT_MISMATCH = (
    "subject_type/subject_id and the legacy supplier, product or entity_type/entity_id "
    "fields name different records. Send the subject pair only."
)


class StrictCharField(serializers.CharField):
    """CharField that rejects non-string JSON values instead of coercing them (123 -> "123")."""

    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class EvidenceItemSerializer(serializers.ModelSerializer):
    """
    Serializer for Evidence Metadata records (EVD-01 to EVD-10).

    The canonical link is ``subject_type`` ("supplier" or "product") plus ``subject_id``
    (PR #159). The legacy ``supplier`` / ``product`` and ``entity_type`` / ``entity_id`` inputs
    are still accepted during the cutover and are kept in sync; when both forms are sent
    they must name the same record. Every response carries both forms.
    """

    evidence_id = serializers.UUIDField(source="id", read_only=True)
    subject_type = serializers.ChoiceField(
        choices=EvidenceSubjectType.choices,
        required=False,
        help_text="Canonical link: supplier or product. Send together with subject_id.",
    )
    subject_id = serializers.UUIDField(
        required=False,
        help_text="ID of the supplier or product named by subject_type.",
    )
    test_date = serializers.DateField(
        required=False,
        allow_null=True,
        help_text="Laboratory report test date used for the 90-day validity window (APR-45, APR-48, NEW-40). Cannot be in the future.",
    )
    lot_number = StrictCharField(
        max_length=100,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        help_text=(
            "Tested lot or batch identifier (APR-45, NEW-40). It cannot be changed once a Reviewer "
            "has confirmed a failure for that lot (APR-43)."
        ),
    )

    class Meta:
        model = EvidenceItem
        fields = (
            "id",
            "evidence_id",
            "subject_type",
            "subject_id",
            "supplier",
            "product",
            "document_type",
            "evidence_reference",
            "document_name",
            "issue_date",
            "expiry_date",
            "test_date",
            "lot_number",
            "presence_status",
            "review_status",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "evidence_id",
            "review_status",
            "created_at",
            "updated_at",
        )

    def validate_test_date(self, value):
        if value is not None and value > timezone.localdate():
            raise serializers.ValidationError(
                "Laboratory test date cannot be in the future (APR-48)."
            )
        return value

    def validate_lot_number(self, value):
        # A confirmed failure applies to the lot it names. Changing that lot on the same record
        # would silently drop the Reviewer's decision (APR-43, CFG-01).
        if (
            self.instance is not None
            and value != self.instance.lot_number
            and self.instance.confirmed_failures.exclude(lot_number="").exists()
        ):
            raise serializers.ValidationError(
                "A Reviewer confirmed a failure for this lot, so it cannot be changed. Add the "
                "other report as a new evidence record (APR-43)."
            )
        return value

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)

        # Map entity_type + entity_id
        entity_type = data_copy.get("entity_type")
        entity_id = data_copy.get("entity_id")
        if entity_type == "supplier" and entity_id and "supplier" not in data_copy:
            data_copy["supplier"] = entity_id
        elif entity_type == "product" and entity_id and "product" not in data_copy:
            data_copy["product"] = entity_id

        return super().to_internal_value(data_copy)

    def _subject_record(self, subject_type, subject_id):
        """The Supplier or Product the subject pair names; 400 when it does not exist."""
        model = Supplier if subject_type == EvidenceSubjectType.SUPPLIER else Product
        record = model.objects.filter(pk=subject_id).first()
        if record is None:
            raise serializers.ValidationError(
                {"subject_id": [f"No {subject_type} exists with this ID."]}
            )
        return record

    def validate(self, attrs):
        has_type = "subject_type" in attrs
        has_id = "subject_id" in attrs
        if has_type != has_id:
            missing = "subject_id" if has_type else "subject_type"
            raise serializers.ValidationError(
                {missing: ["subject_type and subject_id must be sent together."]}
            )
        legacy_sent = "supplier" in attrs or "product" in attrs

        if has_type:
            # Canonical subject pair (PR #159). Check the target exists before save(), so an
            # unknown ID is a 400 and never a foreign-key error.
            subject_type, subject_id = attrs["subject_type"], attrs["subject_id"]
            record = self._subject_record(subject_type, subject_id)
            is_supplier = subject_type == EvidenceSubjectType.SUPPLIER
            expected = (record, None) if is_supplier else (None, record)
            if legacy_sent:
                sent = (attrs.get("supplier"), attrs.get("product"))
                if sent != expected:
                    raise serializers.ValidationError(
                        {"non_field_errors": [SUBJECT_MISMATCH]}
                    )
            # Keep the transitional FK mirrors in step, so the model's sync and the audit
            # field diff see one consistent change.
            attrs["supplier"], attrs["product"] = expected
            return attrs

        # Legacy parent only. ISSUE-016: exactly one parent, a supplier or a product.
        supplier = attrs.get("supplier", getattr(self.instance, "supplier", None))
        product = attrs.get("product", getattr(self.instance, "product", None))
        if (supplier is None) == (product is None):
            raise serializers.ValidationError(
                {"non_field_errors": [EXACTLY_ONE_PARENT]}
            )
        if self.instance is None or legacy_sent:
            attrs["subject_type"] = (
                EvidenceSubjectType.SUPPLIER
                if supplier
                else EvidenceSubjectType.PRODUCT
            )
            attrs["subject_id"] = (supplier or product).pk
        return attrs

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret["evidence_id"] = str(instance.id)
        if instance.supplier_id:
            ret["entity_type"] = "supplier"
            ret["entity_id"] = str(instance.supplier_id)
        elif instance.product_id:
            ret["entity_type"] = "product"
            ret["entity_id"] = str(instance.product_id)
        return ret


class EvidenceVerifySerializer(serializers.Serializer):
    """
    Input for POST /api/v1/evidence/{id}/verify/ (v2.2 §7.1, AC-06).

    The condition must always be stated (APR-19, BNCS 23 Dec 2026; NEW-37): there is no
    default. Send one of the v2.2 EvidenceCondition codes in ``condition`` (or its alias
    ``evidence_condition``); when both are sent, ``condition`` wins.
    """

    reason = StrictCharField(required=True, allow_blank=False, trim_whitespace=True)
    condition = serializers.ChoiceField(
        choices=EvidenceCondition.choices,
        required=False,
        help_text="Required (or evidence_condition): the v2.2 evidence condition. No default.",
    )
    evidence_condition = serializers.ChoiceField(
        choices=EvidenceCondition.choices,
        required=False,
        help_text="Alias of condition; used only when condition is not sent.",
    )

    def validate(self, attrs):
        # APR-19 / NEW-37: no default condition. Precedence: condition -> evidence_condition.
        resolved = attrs.get("condition") or attrs.get("evidence_condition")
        if not resolved:
            raise serializers.ValidationError(
                {
                    "condition": [
                        (
                            "State the evidence condition (condition or evidence_condition); "
                            "there is no default (APR-19)."
                        )
                    ]
                }
            )
        attrs["resolved_condition"] = resolved
        return attrs


# NEW-28 / CFG-01 / CFG-02: Reviewer-confirmed evidence failures.
#
# A criterion ID is a structured identifier: letters, digits and _ . : - only, starting and
# ending with a letter or digit, at most 100 characters (the engine's identifier limit), with no
# spaces. Examples: BUY-022, CR-07, ISO_9001, REQUIRED_EVIDENCE:ISO_9001. Free-text sentences
# are refused.
CRITERION_ID_PATTERN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9_.:-]{0,98}[A-Za-z0-9])?$")

# CFG-02: these are the engine's structured, non-evidence criteria (docs/ai/MATCHING_CONTRACT.md
# §6). A contradiction there already gives an automatic Fail; missing data, free text and
# incompatible units there stay Unknown. None of them may become a Reviewer-confirmed evidence
# failure. Compared case-insensitively.
NON_EVIDENCE_CRITERION_KEYS = frozenset(
    {
        "product_category",
        "category_code",
        "origin_country",
        "supplier_country",
        "moq",
        "capacity",
        "lead_time",
        "price_min",
        "price_max",
        "requested_quantity_vs_capacity",
        "requested_quantity_vs_moq",
        "max_lead_time",
        "target_price_max",
    }
)
NON_EVIDENCE_CRITERION_PREFIXES = ("spec.", "export.", "language.")

# The engine accepts a confirmed-failure reason of at most 255 characters (contract 0.4.0,
# ShortText); a longer one would make every later run fail validation.
CONFIRMED_FAILURE_REASON_MAX_LENGTH = 255
# The engine's identifier limit for evidence types.
EVIDENCE_TYPE_MAX_LENGTH = 100


class EvidenceConfirmFailureSerializer(serializers.Serializer):
    """
    Input for POST /api/v1/evidence/{id}/confirm-failure/ (NEW-28, CFG-01, CFG-02).

    A Reviewer records an objective failure of this mandatory evidence for one structured
    evidence criterion, with a mandatory reason. Reviewer only (APR-02).
    """

    criterion_id = StrictCharField(
        max_length=100,
        allow_blank=False,
        trim_whitespace=True,
        help_text=(
            "Structured evidence criterion ID: letters, digits and _ . : - only, no spaces, "
            "at most 100 characters (e.g. BUY-022, CR-07, ISO_9001, REQUIRED_EVIDENCE:ISO_9001). "
            "Non-evidence criteria (category, MOQ, capacity, lead time, price, country, spec.*, "
            "export.*, language.*) are refused (CFG-02)."
        ),
    )
    requirement_id = serializers.PrimaryKeyRelatedField(
        queryset=BuyerRequirement.objects.all(),
        source="requirement",
        pk_field=serializers.UUIDField(),
        help_text=(
            "The buyer requirement this failure applies to (APR-43). It must ask for this "
            "evidence type as mandatory. Other requirements are not affected."
        ),
    )
    reason = StrictCharField(
        max_length=CONFIRMED_FAILURE_REASON_MAX_LENGTH,
        allow_blank=False,
        trim_whitespace=True,
        help_text="Mandatory objective reason, at most 255 characters.",
    )
    lot_number = StrictCharField(
        max_length=100,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
        help_text=(
            "Optional tested lot identifier (NEW-39, NEW-40). The evidence item's lot_number is "
            "always the one stored; if sent, it must match it. Record the lot on the evidence first."
        ),
    )

    def validate_criterion_id(self, value):
        if not CRITERION_ID_PATTERN.match(value):
            raise serializers.ValidationError(
                "Enter a structured criterion ID (letters, digits and _ . : - only, no spaces), "
                "for example BUY-022 or ISO_9001. Free text cannot be a confirmed failure (CFG-02)."
            )
        lowered = value.lower()
        if lowered in NON_EVIDENCE_CRITERION_KEYS or lowered.startswith(
            NON_EVIDENCE_CRITERION_PREFIXES
        ):
            raise serializers.ValidationError(
                "This is not an evidence criterion. Structured contradictions there fail "
                "automatically, and missing data, free text or incompatible units stay Unknown; "
                "they cannot become a Reviewer-confirmed failure (CFG-02)."
            )
        return value

    def validate(self, attrs):
        evidence = self.context["evidence"]
        document_type = (evidence.document_type or "").strip()
        if not document_type or len(document_type) > EVIDENCE_TYPE_MAX_LENGTH:
            raise serializers.ValidationError(
                {
                    "document_type": [
                        (
                            "This evidence has no usable document type, so the engine cannot "
                            "match it to a criterion; record the document type first (CFG-02)."
                        )
                    ]
                }
            )
        if evidence_type_token(document_type) not in mandatory_evidence_types(
            attrs["requirement"]
        ):
            raise serializers.ValidationError(
                {
                    "requirement_id": [
                        f"This requirement does not ask for {document_type} as mandatory evidence."
                    ]
                }
            )
        return attrs


class ConfirmedEvidenceFailureSerializer(serializers.ModelSerializer):
    """
    A stored Reviewer-confirmed evidence failure (append-only; NEW-28) with its scope (NEW-39).
    A null requirement means it was confirmed before NEW-39 and no longer applies.
    """

    subject_type = serializers.ChoiceField(
        choices=EvidenceSubjectType.choices, read_only=True, allow_blank=True
    )

    evidence_item = serializers.UUIDField(source="evidence_item_id", read_only=True)
    reviewer = serializers.UUIDField(source="reviewer_id", read_only=True)
    reviewer_email = serializers.EmailField(source="reviewer.email", read_only=True)
    audit_event_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = ConfirmedEvidenceFailure
        fields = (
            "id",
            "evidence_item",
            "requirement",
            "subject_type",
            "subject_id",
            "issue_date",
            "expiry_date",
            "lot_number",
            "criterion_id",
            "reviewer",
            "reviewer_email",
            "reason",
            "audit_event_id",
            "confirmed_at",
        )
        read_only_fields = fields
