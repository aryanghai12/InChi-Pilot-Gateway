from decimal import Decimal

from rest_framework import serializers

from apps.demand.models import (
    PRODUCT_CATEGORY_CHOICES,
    BuyerRequirement,
    OrderFrequency,
    RequirementStatus,
)
from apps.demand.services import (
    criteria_errors,
    edit_returns_to_draft,
    evidence_preference_errors,
    product_type_code_errors,
    ready_gate_errors,
    requirement_criteria_errors,
)
from apps.registry.controlled_values import (
    legacy_fields,
    normalise_lead_time_unit,
    normalise_unit,
)
from apps.registry.models import ProductTypeCode
from config.exceptions import InvalidTransition, ensure_version_current

REQUIREMENT_CONTROLLED_FIELDS = {
    "product_category": "category",
    "target_market": "country",
    "quantity_unit": "unit",
    "price_unit": "unit",
    "required_lead_time_unit": "lead_time_unit",
}


class BuyerRequirementSerializer(serializers.ModelSerializer):
    """
    M5: Serializer for Buyer Procurement Requirements.
    Supports partial draft save, complete ready-for-matching transition validation,
    version concurrency, and dual-compatibility with frontend types.
    """

    requirement_id = serializers.UUIDField(source="id", read_only=True)
    product_category_id = serializers.CharField(
        source="product_category", required=False
    )
    # CFG-04 (BNCS v1.3 confirmation, 14 Dec 2026). Required on create and full update; a
    # partial update validates it only when sent. Legacy rows stored with "" (PR #159) are
    # blocked from Ready for Matching by services.ready_gate_errors.
    product_type_code = serializers.ChoiceField(
        choices=ProductTypeCode.choices,
        allow_blank=False,
        help_text="CUMIN_SEEDS or BLACK_PEPPER (the active Agriculture & Food product types).",
    )
    legacy_fields = serializers.SerializerMethodField(
        help_text="Fields whose stored value is not an approved code and needs correcting.",
    )
    completeness_status = serializers.SerializerMethodField()
    matching_ready = serializers.SerializerMethodField()
    blocking_reasons = serializers.SerializerMethodField()

    class Meta:
        model = BuyerRequirement
        fields = (
            "id",
            "requirement_id",
            "buyer_organisation_name",
            "buyer_reference",
            "owner",
            "requirement_title",
            "target_market",
            "product_category",
            "product_category_id",
            "product_type_code",
            "product_specifications",
            "quantity_value",
            "quantity_unit",
            "order_frequency",
            "target_price_min",
            "target_price_max",
            "currency_code",
            "price_basis",
            "price_unit",
            "delivery_location",
            "delivery_window_start",
            "delivery_window_end",
            "required_lead_time_value",
            "required_lead_time_unit",
            "mandatory_criteria",
            "preferred_criteria",
            "required_evidence",
            "priority_weights",
            "buyer_preferences",
            "requirement_notes",
            "legacy_fields",
            "requirement_status",
            "completeness_status",
            "matching_ready",
            "blocking_reasons",
            "version",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "requirement_id",
            "completeness_status",
            "matching_ready",
            "blocking_reasons",
            "created_by",
            "created_at",
            "updated_at",
        )

    def _all_blocking_reasons(self, obj):
        # BUY-032 completeness reasons plus the v1.3 Ready-gate conditions (NEW-33), so the
        # client sees every reason mark-ready/ would give before calling it. Computed once per
        # object and reused by completeness_status and blocking_reasons.
        cached = getattr(obj, "_ready_gate_reasons", None)
        if cached is None:
            _, reasons = obj.evaluate_readiness()
            gate = ready_gate_errors(
                obj.product_category, obj.required_evidence, obj.product_type_code
            )
            gate.update(requirement_criteria_errors(obj))
            cached = list(reasons) + [
                message for messages in gate.values() for message in messages
            ]
            obj._ready_gate_reasons = cached
        return cached

    def get_legacy_fields(self, obj) -> list[str]:
        return legacy_fields(obj, REQUIREMENT_CONTROLLED_FIELDS)

    def get_completeness_status(self, obj):
        return "Incomplete" if self._all_blocking_reasons(obj) else "Complete"

    def get_matching_ready(self, obj):
        # A legacy Ready row without a product type (PR #159) cannot be matched (CFG-04).
        return obj.requirement_status == RequirementStatus.READY_FOR_MATCHING and not (
            product_type_code_errors(obj.product_type_code)
        )

    def get_blocking_reasons(self, obj):
        return self._all_blocking_reasons(obj)

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)

        # Alias product_category_id -> product_category
        if "product_category_id" in data_copy and "product_category" not in data_copy:
            data_copy["product_category"] = data_copy.get("product_category_id")

        # Normalize Order Frequency
        if "order_frequency" in data_copy and isinstance(
            data_copy["order_frequency"], str
        ):
            freq = (
                data_copy["order_frequency"]
                .strip()
                .lower()
                .replace("-", "_")
                .replace(" ", "_")
            )
            if "one_off" in freq:
                data_copy["order_frequency"] = OrderFrequency.ONE_OFF
            elif "month" in freq:
                data_copy["order_frequency"] = OrderFrequency.MONTHLY
            elif "quarter" in freq:
                data_copy["order_frequency"] = OrderFrequency.QUARTERLY
            elif "annual" in freq or "year" in freq:
                data_copy["order_frequency"] = OrderFrequency.ANNUAL

        # Normalize Requirement Status
        if "requirement_status" in data_copy and isinstance(
            data_copy["requirement_status"], str
        ):
            st = (
                data_copy["requirement_status"]
                .strip()
                .lower()
                .replace(" ", "_")
                .replace("-", "_")
            )
            if "ready" in st:
                data_copy["requirement_status"] = RequirementStatus.READY_FOR_MATCHING
            elif "close" in st:
                data_copy["requirement_status"] = RequirementStatus.CLOSED
            elif "draft" in st:
                data_copy["requirement_status"] = RequirementStatus.DRAFT

        # Normalise the spelling of approved units and days; other values are kept and
        # flagged (NEW-04)
        for unit_field in ("quantity_unit", "price_unit"):
            if unit_field in data_copy:
                data_copy[unit_field] = normalise_unit(data_copy[unit_field])
        if "required_lead_time_unit" in data_copy:
            data_copy["required_lead_time_unit"] = normalise_lead_time_unit(
                data_copy["required_lead_time_unit"]
            )

        return super().to_internal_value(data_copy)

    def validate(self, attrs):
        errors = {}

        # Minimum Draft Gate: Buyer organisation name
        buyer_org = attrs.get(
            "buyer_organisation_name",
            getattr(self.instance, "buyer_organisation_name", ""),
        )
        if not buyer_org or not buyer_org.strip():
            errors["buyer_organisation_name"] = ["Buyer organisation name is required."]

        # Category validation
        category = attrs.get(
            "product_category", getattr(self.instance, "product_category", "")
        )
        if not category:
            errors["product_category"] = ["Product category is required."]
        elif category not in dict(PRODUCT_CATEGORY_CHOICES):
            errors["product_category"] = [
                f"'{category}' is not an approved product category."
            ]

        # Positive quantity validation if provided
        qty = attrs.get(
            "quantity_value", getattr(self.instance, "quantity_value", None)
        )
        if qty is not None and qty <= Decimal(0):
            errors["quantity_value"] = [
                "Procurement quantity must be greater than zero."
            ]

        # Target Pricing bounds
        price_min = attrs.get(
            "target_price_min", getattr(self.instance, "target_price_min", None)
        )
        price_max = attrs.get(
            "target_price_max", getattr(self.instance, "target_price_max", None)
        )
        if price_min is not None and price_min <= Decimal(0):
            errors["target_price_min"] = [
                "Minimum target price must be greater than zero."
            ]
        if price_max is not None and price_max <= Decimal(0):
            errors["target_price_max"] = [
                "Maximum target price must be greater than zero."
            ]
        if price_min is not None and price_max is not None and price_min > price_max:
            errors["target_price_max"] = [
                "Maximum target price cannot be less than minimum target price."
            ]

        # Delivery window bounds
        w_start = attrs.get(
            "delivery_window_start",
            getattr(self.instance, "delivery_window_start", None),
        )
        w_end = attrs.get(
            "delivery_window_end", getattr(self.instance, "delivery_window_end", None)
        )
        if w_start and w_end and w_start > w_end:
            errors["delivery_window_end"] = [
                "Delivery window end date cannot precede start date."
            ]

        # ISSUE-046: an unreadable or unsupported criterion is refused when it is sent.
        errors.update(
            criteria_errors(
                attrs.get("mandatory_criteria"), attrs.get("preferred_criteria")
            )
        )
        # The two inputs can arrive in different edits, so the stored one counts too.
        if "preferred_criteria" in attrs or "required_evidence" in attrs:
            for field, messages in evidence_preference_errors(
                *(
                    attrs.get(name, getattr(self.instance, name, None))
                    for name in ("preferred_criteria", "required_evidence")
                )
            ).items():
                errors.setdefault(field, []).extend(messages)

        # ISSUE-007: status changes only through POST mark-ready / close (apps/demand/services.py).
        # On update, a PATCH that tries to change requirement_status is rejected (400
        # invalid_transition); sending the current value back (a full-form save) is ignored.
        # On create, a requirement may start as Draft, or as Ready for Matching when the gate
        # below passes; it can never be created Closed.
        if "requirement_status" in attrs:
            requested = attrs["requirement_status"]
            if self.instance is not None:
                if requested != self.instance.requirement_status:
                    raise InvalidTransition(
                        "requirement_status cannot be changed by PATCH. Use POST mark-ready/ or close/."
                    )
                attrs.pop("requirement_status")
            elif requested == RequirementStatus.CLOSED:
                raise InvalidTransition("A requirement cannot be created Closed.")

        # Full validation gate when the saved record will remain or start as Ready for Matching.
        # NEW-46 (TD-14, Adrika 25 Dec 2026): a material edit on a Ready requirement returns it to
        # Draft in update(), so gate-breaking edits must save as Draft rather than fail with 400.
        # Non-material edits (owner, notes) keep Ready and still pass the gate; POST as Ready still
        # checks the full gate.
        if self.instance is not None:
            status_val = (
                RequirementStatus.DRAFT
                if edit_returns_to_draft(self.instance, attrs)
                else self.instance.requirement_status
            )
        else:
            status_val = attrs.get("requirement_status", RequirementStatus.DRAFT)
        if status_val == RequirementStatus.READY_FOR_MATCHING:
            target_mkt = attrs.get(
                "target_market", getattr(self.instance, "target_market", "")
            ).strip()
            deliv_loc = attrs.get(
                "delivery_location", getattr(self.instance, "delivery_location", "")
            ).strip()
            unit = attrs.get(
                "quantity_unit", getattr(self.instance, "quantity_unit", "")
            ).strip()

            if not target_mkt:
                errors["target_market"] = [
                    "Target destination market must be specified."
                ]
            if qty is None or qty <= Decimal(0):
                errors["quantity_value"] = [
                    "Positive procurement quantity is required for matching."
                ]
            if not unit:
                errors["quantity_unit"] = [
                    "Approved quantity unit is required for matching."
                ]
            if not deliv_loc:
                errors["delivery_location"] = [
                    "Delivery location in destination market is required for matching."
                ]
            specs = attrs.get(
                "product_specifications",
                getattr(self.instance, "product_specifications", ""),
            )
            if not specs or not str(specs).strip():
                errors["product_specifications"] = [
                    "Product specifications are required for matching."
                ]

            # NEW-33: the same v1.3 conditions as mark-ready/ (services.ready_gate_errors), so
            # creating a requirement as Ready, or PATCHing a Ready one, cannot bypass them.
            # C4: only AGRICULTURE_FOOD; C3: assurance level on every mandatory evidence entry.
            # A Draft may still be saved in any ProductCategory. A blocked create has no saved
            # record, so it returns 400 without an audit event.
            evidence = attrs.get(
                "required_evidence", getattr(self.instance, "required_evidence", [])
            )
            product_type_code = attrs.get(
                "product_type_code", getattr(self.instance, "product_type_code", "")
            )
            for field, messages in ready_gate_errors(
                category, evidence, product_type_code
            ).items():
                errors.setdefault(field, []).extend(messages)

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def update(self, instance, validated_data):
        # Concurrency check (BUY-030); NEW-26: compare the validated integer, not the raw value.
        ensure_version_current(
            instance,
            validated_data.get("version"),
            "This requirement record has been modified by another process. Please refresh.",
        )

        if edit_returns_to_draft(instance, validated_data):
            validated_data["requirement_status"] = RequirementStatus.DRAFT
        validated_data["version"] = instance.version + 1
        return super().update(instance, validated_data)
