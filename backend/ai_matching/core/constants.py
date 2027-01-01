"""
Engine Constants and Status Enumerations.

Shared constants for the FastAPI matching engine: the contract version, the
deterministic rules version, the Baseline v2.2 result vocabularies, quality-flag
codes and technical payload bounds.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# D-21 (30 Nov 2026): the MVP engine IS the Baseline v2.2 deterministic rules
#   engine (§9.2–§9.4). There are no weights, scores or percentages (D-05).
# D-26: if deterministic rule evaluation cannot complete, the run fails with an
#   error reference and no results; no alternative engine is ever invoked.
# BNCS configuration directions CFG-01 to CFG-12 (docs/ai/BNCS_CFG_DIRECTIONS.md),
#   confirmed with comments in Configuration Request v1.3 (approver of record
#   Mohan Das, D-25). The v1.3 conditions are implemented here and in apps.matching.
# The vocabularies below are the v2.2 codes (§5.1, §7, §9.2, §9.3). The payload
# bounds are technical limits (THREAT_MODEL T-DS-01), not commercial policy.
"""

from decimal import Decimal
from enum import Enum

# Django <-> engine contract version. Bump on any breaking change and record it
# in docs/ai/MATCHING_CONTRACT.md.
# 0.3.0: v2.2 deterministic rules engine (D-21, D-26); scores and weights removed.
# 0.4.0: BNCS CFG directions and v1.3 conditions (evidence verification level,
#        delivery window, price unit, reviewer-confirmed evidence failure,
#        candidate inclusion, active category); semantic health fields removed
#        (NEW-29). Finalised after PR #130 merged, as v1.3-C8 requires.
# 0.5.0: product_type_code on the requirement and the candidate (BNCS Q5, Mohan Das
#        review comments, December 2026).
# 0.6.0: optional reason_code on mandatory_findings (NEW-51, APR-20 A7, 30 Dec 2026).
# 0.7.0: test_date and lot_number on evidence records and lot_number on evidence
#        criteria (NEW-40, APR-48, BNCS 31 Dec 2026 direction).
# 0.8.0: optional dictionary_version on MatchResponse for NEW-54 (APR-14, switched off
#        by default until BNCS activates dictionary v0.9.2).
CONTRACT_VERSION = "0.8.0"

# Version of the deterministic rule set implemented in services/eligibility.py and
# services/preferences.py (Baseline v2.2 §9.2–§9.4). Bump whenever a rule's
# behaviour changes. Django sends it with every request and stores it on every
# run, including failed runs (AC-18, D-26). r2 implements the BNCS CFG
# directions and the v1.3 conditions; finalised as v1.3-C8 requires. r3 adds the
# product type exact-match eligibility gate (BNCS Q5). r4: a document with a
# Reviewer-confirmed failure never satisfies an evidence criterion, and the criterion
# FAILs only when every document of that type has one; otherwise Unknown (APR-43
# clarification 1, BNCS, 25 Dec 2026). The contract is unchanged (0.5.0). r5: an evidence
# criterion that permits a declaration but states no `verification` has no assurance level,
# so it is Unknown; before r5 it was read as "presence" (APR-15, BNCS, 23 Dec 2026; NEW-34).
# The contract is unchanged (0.5.0). r6: product-type failures emit reason codes
# PRODUCT_TYPE_MISSING and PRODUCT_TYPE_MISMATCH (NEW-51, APR-20 A7, 30 Dec 2026).
# r7: 90-day lab report test_date validity (day 0 to 90; future test_date invalid),
# lot_number scope matching, and evidence reason codes MISSING_EVIDENCE,
# EVIDENCE_EXPIRED, EVIDENCE_SCOPE_MISMATCH (NEW-40, APR-48, 31 Dec 2026).
# r8: conditionally approved v0.9.2 non-grade attribute allowlist and PCT_MASS validation
# behind MATCHING_DICTIONARY_ENABLED (off by default; NEW-54, APR-14, 31 Dec 2026).
RULES_VERSION = "v2.2-rules-r8"

SERVICE_NAME = "inchi-ai-matching"

# TD-13 (ARCHITECTURE.md §9; ISSUE-048, O-3): Django authenticates to the engine with a
# shared secret sent in this request header. The value comes from this environment
# variable on both sides; there is no default. GET /health stays open.
ENGINE_TOKEN_HEADER = "X-Engine-Token"
ENGINE_TOKEN_ENV = "MATCHING_INTERNAL_TOKEN"

# Requirement status that allows matching (v2.2 §9.2 rule 1, apps.demand RequirementStatus).
READY_FOR_MATCHING = "READY_FOR_MATCHING"


class RunStatus(str, Enum):
    """Match run status. A failed run has no results (D-26)."""

    COMPLETED = "completed"
    FAILED = "failed"


class EngineMode(str, Enum):
    """The only engine the MVP uses (D-21). There is no alternative or fallback engine (D-26)."""

    DETERMINISTIC_RULES = "deterministic_rules"


class EligibilityResult(str, Enum):
    """Per-candidate result (v2.2 §5.1 eligibility_result, §9.3)."""

    ELIGIBLE = "ELIGIBLE"
    INFORMATION_REQUIRED = "INFORMATION_REQUIRED"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


class CriterionOutcome(str, Enum):
    """Per-mandatory-criterion finding (v2.2 MCH-005). Unknown is never a pass."""

    PASS = "PASS"
    UNKNOWN = "UNKNOWN"
    FAIL = "FAIL"


class PreferenceOutcome(str, Enum):
    """Per-preference finding (v2.2 MCH-006, §9.2 rule 10)."""

    MET = "MET"
    NOT_MET = "NOT_MET"
    UNKNOWN = "UNKNOWN"


class MatchingRule(str, Enum):
    """
    The v2.2 §9.2 mandatory rules that produce findings, in evaluation order.

    Rule 1 (requirement gate) produces no finding: a requirement that is not
    Ready for Matching stops the run before any candidate is evaluated. Rule 10
    (preferences) produces preference findings, not mandatory ones.
    UNSTRUCTURED_CRITERION holds buyer mandatory criteria recorded as free text,
    which no deterministic rule can evaluate; they are always Unknown.
    PRODUCT_TYPE is the BNCS Q5 exact-match gate, evaluated right after category fit
    for a category with approved product types (PRODUCT_TYPE_CODES_BY_CATEGORY).
    """

    CATEGORY_FIT = "CATEGORY_FIT"
    PRODUCT_TYPE = "PRODUCT_TYPE"
    TECHNICAL_SPECIFICATION = "TECHNICAL_SPECIFICATION"
    QUANTITY_CAPACITY = "QUANTITY_CAPACITY"
    MOQ = "MOQ"
    LEAD_TIME_DELIVERY = "LEAD_TIME_DELIVERY"
    REQUIRED_EVIDENCE = "REQUIRED_EVIDENCE"
    COMMERCIAL_FIT = "COMMERCIAL_FIT"
    EXPORT_LANGUAGE = "EXPORT_LANGUAGE"
    UNSTRUCTURED_CRITERION = "UNSTRUCTURED_CRITERION"


RULE_ORDER: tuple[MatchingRule, ...] = tuple(MatchingRule)

RULE_LABELS: dict[MatchingRule, str] = {
    MatchingRule.CATEGORY_FIT: "Category fit",
    MatchingRule.PRODUCT_TYPE: "Product type",
    MatchingRule.TECHNICAL_SPECIFICATION: "Technical specification",
    MatchingRule.QUANTITY_CAPACITY: "Quantity and capacity",
    MatchingRule.MOQ: "MOQ",
    MatchingRule.LEAD_TIME_DELIVERY: "Lead time and delivery",
    MatchingRule.REQUIRED_EVIDENCE: "Required evidence",
    MatchingRule.COMMERCIAL_FIT: "Commercial fit",
    MatchingRule.EXPORT_LANGUAGE: "Export and language",
    MatchingRule.UNSTRUCTURED_CRITERION: "Free-text mandatory criterion",
}


class EvidenceCondition(str, Enum):
    """Evidence conditions (v2.2 §7). Categorical and non-ordinal; never converted into scores."""

    NOT_PROVIDED = "NOT_PROVIDED"
    SELF_DECLARED = "SELF_DECLARED"
    DOCUMENT_RECEIVED_UNVERIFIED = "DOCUMENT_RECEIVED_UNVERIFIED"
    OFFICIAL_SOURCE_CHECKED = "OFFICIAL_SOURCE_CHECKED"
    THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED = "THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED"
    THIRD_PARTY_REPORT_SOURCE_CHECKED = "THIRD_PARTY_REPORT_SOURCE_CHECKED"
    EXPIRED = "EXPIRED"
    DISCREPANCY = "DISCREPANCY"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class EvidenceVerification(str, Enum):
    """
    What a buyer evidence criterion asks for (BNCS CFG-01).

    PRESENCE: a recorded document is enough, even unverified.
    SOURCE_CHECK: only a source-checked document satisfies it.
    """

    PRESENCE = "presence"
    SOURCE_CHECK = "source_check"


# CFG-01. The condition is always shown with the finding: receipt is not verification (§7).
# * Source-checked items satisfy any evidence criterion.
# * Received-but-unverified items satisfy a presence-only criterion, never a source-check one.
# * SELF_DECLARED satisfies a criterion only when the buyer explicitly permits a declaration.
# * NOT_PROVIDED, EXPIRED, DISCREPANCY and NOT_APPLICABLE never satisfy one: Unknown,
#   unless an authorised Reviewer recorded an objective confirmed failure (then Fail).
SOURCE_CHECKED_EVIDENCE_CONDITIONS = frozenset(
    {
        EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
        EvidenceCondition.THIRD_PARTY_REPORT_SOURCE_CHECKED,
    }
)

RECEIVED_UNVERIFIED_EVIDENCE_CONDITIONS = frozenset(
    {
        EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
        EvidenceCondition.THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED,
    }
)

# CFG-03 (approved): the only canonical quantity units. Spelling aliases map onto
# them; no unit or quantity conversion is performed.
CANONICAL_QUANTITY_UNITS = frozenset(
    {"PIECE", "KILOGRAM", "METRIC_TONNE", "LITRE", "CARTON"}
)

# CFG-09 (approved): lead time is recorded and compared in whole calendar days only.
LEAD_TIME_UNIT_DAYS = "DAYS"

# CFG-08: capacity is compared only as monthly capacity, against a buyer quantity
# that represents one month of fulfilment.
MONTHLY_CAPACITY_PERIOD = "MONTH"

# Configuration Request v1.3 (BNCS, confirmed with comments): the only active MVP
# demonstration category. Every other recognised category is Phase 2: a requirement
# in one is refused before evaluation, and a candidate in one is reported as not
# included. Neither ever receives a Category Fail because the category is inactive.
ACTIVE_CATEGORY_CODES = frozenset({"AGRICULTURE_FOOD"})

# Reason code for a candidate the engine did not evaluate (v1.3 inactive category).
NOT_INCLUDED_CATEGORY_NOT_ACTIVE = "category_not_active"
# APR-16 (BNCS Decision and Approval Record v1.2 FINAL, 23 Dec 2026): the approved text for an
# inactive category, used for a candidate left out and for a refused requirement. Never a
# category failure. Django's Ready gate and run block use the same text (NEW-47).
INACTIVE_CATEGORY_TEXT = "Category is not active for the MVP demonstration (Phase 2)."

# BNCS Q5 (Mohan Das review comments, December 2026): product_type_code is a mandatory,
# dedicated registry field, separate from the category and declared attributes, with the
# MVP values CUMIN_SEEDS and BLACK_PEPPER (registry and demand ProductTypeCode). It is an
# exact-match eligibility gate that a buyer can never make Preferred, and a missing,
# unrecognised or different candidate value gives NOT_ELIGIBLE: an explicit BNCS exception
# to "missing = Unknown". Product types exist only for the categories listed here; a
# requirement in one of them must name one, and a requirement in any other category must
# not name one.
PRODUCT_TYPE_CODES_BY_CATEGORY: dict[str, frozenset[str]] = {
    "AGRICULTURE_FOOD": frozenset({"CUMIN_SEEDS", "BLACK_PEPPER"}),
}
PRODUCT_TYPE_CODE_KEY = "product_type_code"

# NEW-51 / APR-20 A7 (BNCS, 30 Dec 2026): finding reason codes for product type failures.
REASON_PRODUCT_TYPE_MISSING = "PRODUCT_TYPE_MISSING"
REASON_PRODUCT_TYPE_MISMATCH = "PRODUCT_TYPE_MISMATCH"

# NEW-40 / APR-48 (BNCS, 30–31 Dec 2026): 90-day laboratory report validity and
# evidence reason codes.
LAB_REPORT_MAX_AGE_DAYS = 90
REASON_MISSING_EVIDENCE = "MISSING_EVIDENCE"
REASON_EVIDENCE_EXPIRED = "EVIDENCE_EXPIRED"
REASON_EVIDENCE_SCOPE_MISMATCH = "EVIDENCE_SCOPE_MISMATCH"

# NEW-54 / APR-14 (BNCS, 31 Dec 2026): conditionally approved dictionary v0.9.2
# non-grade attributes; switched OFF by default until BNCS verifies and activates.
DICTIONARY_ENV = "MATCHING_DICTIONARY_ENABLED"
DICTIONARY_VERSION = "v0.9.2"
DICTIONARY_SHA256 = "f5f9d4f11fda27ca21117356265015f88c71358e66ff1de0ec5357055a5941b8"
DICTIONARY_PCT_UNIT = "PCT_MASS"
DICTIONARY_PCT_MIN = Decimal("0.0")
DICTIONARY_PCT_MAX = Decimal("100.0")
DICTIONARY_PRODUCT_FORM_CODES = frozenset({"WHOLE", "CRACKED", "GROUND"})
DICTIONARY_PACKAGING_TYPE_CODES = frozenset({"BAG", "CARTON", "DRUM", "BULK"})
# AGF-A-005 applies only to these product type / product form pairs (dictionary v0.9.2 §6).
DICTIONARY_EXTRANEOUS_MATTER_FORMS: dict[str, frozenset[str]] = {
    "CUMIN_SEEDS": frozenset({"WHOLE", "CRACKED"}),
    "BLACK_PEPPER": frozenset({"WHOLE"}),
}
# Dictionary v0.9.2 §13.3: one code for each attribute comparison.
REASON_VALUE_MATCH = "VALUE_MATCH"
REASON_VALUE_MISMATCH = "VALUE_MISMATCH"
REASON_VALUE_MISSING = "VALUE_MISSING"
REASON_VALUE_INVALID = "VALUE_INVALID"
REASON_UNIT_MISMATCH = "UNIT_MISMATCH"


# Operator emitted by Django for criteria recorded as free text. No rule can
# evaluate them, so they are always Unknown and a reviewer resolves them.
MANUAL_REVIEW_OPERATOR = "manual_review"


class QualityFlag(str, Enum):
    """
    Data-quality flags raised during preprocessing.

    Flags are informational. They never decide eligibility; they feed the
    missing-information warnings shown to reviewers.
    """

    MISSING_VALUE = "missing_value"
    MISSING_UNIT = "missing_unit"
    UNRECOGNISED_UNIT = "unrecognised_unit"
    UNRECOGNISED_CURRENCY = "unrecognised_currency"
    UNRECOGNISED_COUNTRY = "unrecognised_country"
    LEGACY_FREE_TEXT_VALUE = "legacy_free_text_value"
    UNRECOGNISED_CATEGORY = "unrecognised_category"
    UNRECOGNISED_EVIDENCE_CONDITION = "unrecognised_evidence_condition"
    INCOMPLETE_RANGE = "incomplete_range"
    NO_DESCRIPTIVE_TEXT = "no_descriptive_text"


# ---------------------------------------------------------------------------
# Technical payload bounds (THREAT_MODEL T-DS-01: processing exhaustion).
# Pilot volume is >=30 products, "at most hundreds" (ARCHITECTURE.md §2).
# ---------------------------------------------------------------------------
MAX_CANDIDATES_PER_REQUEST = 1000
MAX_SHORT_TEXT_LENGTH = 255
MAX_LONG_TEXT_LENGTH = 5000
MAX_CODE_LENGTH = 100
MAX_CRITERIA_PER_REQUIREMENT = 50
MAX_EVIDENCE_ITEMS_PER_CANDIDATE = 50
# Criterion / preference `value` objects and declared attributes (free JSON): bounded
# by serialised size and nesting depth (ISSUES.md ISSUE-034).
MAX_CRITERION_VALUE_CHARS = 4000
MAX_CRITERION_VALUE_DEPTH = 4
