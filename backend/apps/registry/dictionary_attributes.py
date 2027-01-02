"""
Dictionary v0.9.2 product attributes: storage and input checks in Django (NEW-54, APR-14).

BNCS conditionally approved the four non-grade attributes on 31 December 2026. They may be
built, but they stay switched OFF until BNCS activates them. The switch is the environment
variable MATCHING_DICTIONARY_ENABLED, read by this application and by the matching engine.

While it is off, the API refuses these values and nothing is sent to the engine. Grade,
foreign matter and every other attribute are always refused. Numbers are never rounded or
converted. The vocabulary must equal the engine's (test_dictionary_attributes checks it).
"""

import os
import re

DICTIONARY_ENV = "MATCHING_DICTIONARY_ENABLED"
DICTIONARY_VERSION = "v0.9.2"
PCT_UNIT = "PCT_MASS"

CODE_OPERATORS = ("equals", "in")
NUMBER_OPERATORS = ("equals", "lte", "gte", "between")

# key -> (label, allowed codes). None means a percentage by mass.
ATTRIBUTES = {
    "spec.product_form": ("Product form", ("WHOLE", "CRACKED", "GROUND")),
    "spec.packaging_type": ("Packaging type", ("BAG", "CARTON", "DRUM", "BULK")),
    "spec.moisture_content": ("Moisture content", None),
    "spec.extraneous_matter": ("Extraneous matter", None),
}

NOT_ACTIVE = (
    "Dictionary attributes are not active. They stay off until BNCS activates them "
    "(APR-14)."
)
NOT_APPROVED = "is not an approved dictionary v0.9.2 attribute."
_NUMBER = re.compile(r"(?:100(?:\.0)?|[0-9]{1,2}(?:\.[0-9])?)")


def dictionary_enabled():
    """Same reading as ai_matching.core.config.dictionary_attributes_enabled."""
    raw = os.environ.get(DICTIONARY_ENV, "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def active_dictionary_version():
    """The version a run made now stores; empty while the switch is off."""
    return DICTIONARY_VERSION if dictionary_enabled() else ""


def _number_error(raw):
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
        return "must be a number."
    if not _NUMBER.fullmatch(str(raw)):
        return "must be between 0.0 and 100.0 with at most one decimal."
    return None


def _code_error(raw, codes):
    if not isinstance(raw, str) or raw not in codes:
        return f"must be one of {', '.join(codes)}."
    return None


def declared_attribute_errors(declared):
    """Problems with a product's declared attributes (empty list when they may be saved)."""
    if not isinstance(declared, dict):
        return ["Declared attributes must be an object."]
    if not declared:
        return []
    if not dictionary_enabled():
        return [NOT_ACTIVE]
    errors = []
    for key, entry in declared.items():
        if key not in ATTRIBUTES:
            errors.append(f"'{key}' {NOT_APPROVED}")
            continue
        label, codes = ATTRIBUTES[key]
        if not isinstance(entry, dict) or "value" not in entry:
            errors.append(f"{label}: an object with a 'value' is required.")
            continue
        allowed = {"value"} if codes else {"value", "unit"}
        if set(entry) - allowed:
            errors.append(f"{label}: only {', '.join(sorted(allowed))} may be sent.")
        if codes:
            problem = _code_error(entry["value"], codes)
        else:
            problem = _number_error(entry["value"])
            if entry.get("unit") != PCT_UNIT:
                errors.append(f"{label}: unit must be {PCT_UNIT}.")
        if problem:
            errors.append(f"{label} {problem}")
    return errors


def attribute_criterion_errors(key, operator, value):
    """Problems with one `spec.*` buyer criterion or preference."""
    if not dictionary_enabled():
        return [NOT_ACTIVE]
    if key not in ATTRIBUTES:
        return [f"'{key}' {NOT_APPROVED}"]
    label, codes = ATTRIBUTES[key]
    if operator not in (CODE_OPERATORS if codes else NUMBER_OPERATORS):
        return [f"{label}: operator '{operator}' is not allowed."]
    if not isinstance(value, dict) or "value" not in value:
        return [f"{label}: an object with a 'value' is required."]
    raw = value["value"]
    if codes:
        items = raw if operator == "in" else [raw]
        if not isinstance(items, list) or not items:
            return [f"{label}: 'in' needs a list of codes."]
        problems = [_code_error(item, codes) for item in items]
    else:
        if value.get("unit") != PCT_UNIT:
            return [f"{label}: unit must be {PCT_UNIT}."]
        items = raw if operator == "between" else [raw]
        if operator == "between" and (not isinstance(raw, list) or len(raw) != 2):
            return [f"{label}: 'between' needs [minimum, maximum]."]
        problems = [_number_error(item) for item in items]
        if (
            operator == "between"
            and not any(problems)
            and float(raw[0]) > float(raw[1])
        ):
            return [f"{label}: the minimum must not be above the maximum."]
    return [f"{label} {problem}" for problem in dict.fromkeys(problems) if problem]


def describe_attributes():
    """What the forms need to draw the inputs. The list is empty while the switch is off."""
    enabled = dictionary_enabled()
    return {
        "enabled": enabled,
        "dictionary_version": active_dictionary_version(),
        "attributes": [
            {
                "key": key,
                "label": label,
                "codes": list(codes or ()),
                "unit": "" if codes else PCT_UNIT,
                "operators": list(CODE_OPERATORS if codes else NUMBER_OPERATORS),
            }
            for key, (label, codes) in ATTRIBUTES.items()
        ]
        if enabled
        else [],
    }
