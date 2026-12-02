"""
Engine Constants and Status Enumerations.

Shared constants for the FastAPI matching engine: the contract version, the
deterministic rules version, the Baseline v2.2 result vocabularies, quality-flag
codes and technical payload bounds.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component B (FastAPI AI Matching Engine)
Status: Contract 0.3.0-proposed (docs/ai/MATCHING_CONTRACT.md).

NOTE ON ARCHITECTURE & DECISIONS:
# D-21 (30 Nov 2026): the MVP engine IS the Baseline v2.2 deterministic rules
#   engine (§9.2–§9.4). There are no weights, scores or percentages (D-05).
# D-26: if deterministic rule evaluation cannot complete, the run fails with an
#   error reference and no results; no alternative engine is ever invoked.
# The vocabularies below are the v2.2 codes (§5.1, §7, §9.2, §9.3). The payload
# bounds are technical limits (THREAT_MODEL T-DS-01), not commercial policy.
"""

from enum import Enum

# Django <-> engine contract version. Bump on any breaking change and record it
# in docs/ai/MATCHING_CONTRACT.md. "-proposed" until Abhishek (C5) agrees it.
# 0.3.0: v2.2 deterministic rules engine (D-21, D-26); scores and weights removed.
CONTRACT_VERSION = "0.3.0-proposed"

# Version of the deterministic rule set implemented in services/eligibility.py and
# services/preferences.py (Baseline v2.2 §9.2–§9.4). Bump whenever a rule's
# behaviour changes. Django sends it with every request and stores it on every
# run, including failed runs (AC-18, D-26).
RULES_VERSION = "v2.2-rules-r1"

# Version of the deterministic text template for embedding-ready records
# (docs/ai/PREPROCESSING.md). Used only by the optional semantic module, which is
# out of MVP scope (v2.2 §3 "Could").
EMBEDDING_TEXT_TEMPLATE_VERSION = "embedding-text-v0"

SERVICE_NAME = "inchi-ai-matching"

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
    """

    CATEGORY_FIT = "CATEGORY_FIT"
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


# Conditions under which a recorded item can satisfy an evidence requirement. The
# condition is always shown with the finding: receipt is not verification (§7).
# NOT_PROVIDED and EXPIRED cannot satisfy a current requirement; DISCREPANCY needs
# reviewer resolution; NOT_APPLICABLE needs a reason and reviewer confirmation for a
# mandatory criterion (§7). Those four therefore give Unknown, never Pass.
USABLE_EVIDENCE_CONDITIONS = frozenset({
    EvidenceCondition.SELF_DECLARED,
    EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
    EvidenceCondition.OFFICIAL_SOURCE_CHECKED,
    EvidenceCondition.THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED,
    EvidenceCondition.THIRD_PARTY_REPORT_SOURCE_CHECKED,
})

UNVERIFIED_EVIDENCE_CONDITIONS = frozenset({
    EvidenceCondition.SELF_DECLARED,
    EvidenceCondition.DOCUMENT_RECEIVED_UNVERIFIED,
    EvidenceCondition.THIRD_PARTY_REPORT_RECEIVED_UNVERIFIED,
})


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
