"""
Approved controlled values shared by the registry and demand apps (NEW-04, ISSUE-030).

BNCS approved the quantity units (CFG-03), lead time in whole days (CFG-09), ISO 3166-1
alpha-2 country codes (CFG-12) and the five categories (D-02, CFG-04).

Two rules apply everywhere:

* a different spelling of an approved unit is normalised ("MT" -> "METRIC_TONNE");
* anything else (boxes, containers, weeks, months, free-text countries, older categories)
  is kept exactly as entered and flagged for the user to correct. Nothing is converted
  or mapped.
"""

import re

from django.db import models

_SEPARATORS = re.compile(r"[\s\-/&]+")
_COUNTRY_CODE = re.compile(r"[A-Z]{2}")


class ProductCategoryCode(models.TextChoices):
    """
    The five categories approved under D-02. Only AGRICULTURE_FOOD is active in the MVP
    (CFG-04); the others are storable but never matched. The codes of the four inactive
    categories are proposed: Alok to confirm them against the engine's list.
    """

    AGRICULTURE_FOOD = "AGRICULTURE_FOOD", "Agriculture & Food"
    MINERALS_METALS = "MINERALS_METALS", "Minerals & Metals"
    MARINE_PRODUCTS = "MARINE_PRODUCTS", "Marine Products"
    CHEMICALS = "CHEMICALS", "Chemicals"
    PETROLEUM_PRODUCTS = "PETROLEUM_PRODUCTS", "Petroleum Products"


APPROVED_UNITS = frozenset({"PIECE", "KILOGRAM", "METRIC_TONNE", "LITRE", "CARTON"})

# Spellings of the approved units. Must equal the engine's QUANTITY_UNIT_ALIASES
# (test_controlled_values checks it).
UNIT_SPELLINGS = {
    "PIECE": "PIECE",
    "PIECES": "PIECE",
    "PCS": "PIECE",
    "PC": "PIECE",
    "KILOGRAM": "KILOGRAM",
    "KILOGRAMS": "KILOGRAM",
    "KILOGRAMME": "KILOGRAM",
    "KILOGRAMMES": "KILOGRAM",
    "KG": "KILOGRAM",
    "KGS": "KILOGRAM",
    "METRIC_TONNE": "METRIC_TONNE",
    "METRIC_TONNES": "METRIC_TONNE",
    "METRIC_TON": "METRIC_TONNE",
    "METRIC_TONS": "METRIC_TONNE",
    "TONNE": "METRIC_TONNE",
    "TONNES": "METRIC_TONNE",
    "MT": "METRIC_TONNE",
    "LITRE": "LITRE",
    "LITRES": "LITRE",
    "LITER": "LITRE",
    "LITERS": "LITRE",
    "CARTON": "CARTON",
    "CARTONS": "CARTON",
    "CTN": "CARTON",
    "CTNS": "CARTON",
}

# Units that are not approved but are still stored. Only their spelling is tidied, so
# "boxes" is still accepted as BOXES; they stay flagged.
LEGACY_UNIT_SPELLINGS = {
    "BOX": "BOXES",
    "BOXES": "BOXES",
    "CONTAINER": "CONTAINERS",
    "CONTAINERS": "CONTAINERS",
}

APPROVED_LEAD_TIME_UNIT = "DAYS"
_DAY_SPELLINGS = frozenset({"DAY", "DAYS"})


def normalise_unit(value):
    """Return the stored code for a unit spelling. An unknown value is returned unchanged."""
    if not isinstance(value, str):
        return value
    token = _SEPARATORS.sub("_", value.strip().upper()).strip("_")
    return UNIT_SPELLINGS.get(token) or LEGACY_UNIT_SPELLINGS.get(token, value)


def normalise_lead_time_unit(value):
    """Return DAYS for a spelling of days. Weeks and months are never converted (CFG-09)."""
    if isinstance(value, str) and value.strip().upper() in _DAY_SPELLINGS:
        return APPROVED_LEAD_TIME_UNIT
    return value


_IS_APPROVED = {
    "unit": lambda value: value in APPROVED_UNITS,
    "lead_time_unit": lambda value: value == APPROVED_LEAD_TIME_UNIT,
    "country": lambda value: bool(_COUNTRY_CODE.fullmatch(value)),
    "category": lambda value: value in ProductCategoryCode.values,
}


def legacy_fields(instance, kinds):
    """
    Names of the fields whose stored value is not an approved code. ``kinds`` maps a field
    name to the kind of value it holds. A blank field is missing, not legacy, so it is not listed.
    """
    return [
        name
        for name, kind in kinds.items()
        if getattr(instance, name) and not _IS_APPROVED[kind](getattr(instance, name))
    ]
