"""
Matching Request Builder.

Assembles and validates the MatchingRequestPayload sent to the FastAPI engine
from a buyer requirement and the candidate payloads prepared by
supplier_selector.py. Validation here is a fast pre-flight check; the engine's
Pydantic schemas remain the authority on the contract.

requirement_payload_from_model() adapts the backend BuyerRequirement model
(apps.demand, owned by Abhishek/Vishal) READ-ONLY. Its criteria are free JSON
lists; the adapter maps each entry without inventing rules:

* {"criterion_key", "operator", "value"} entries pass through as configured
  criteria (docs/ai/MATCHING_CONTRACT.md §6).
* Anything else — e.g. the frontend's {"id", "name", "type"} free-text entries —
  becomes a "manual_review" criterion. The engine never passes it: the result is
  INFORMATION_REQUIRED until a reviewer resolves it (v2.2 §9.3).
* Structured preferences ({"preference_key", "value": {"operator", ...}}) pass
  through; free-text preferences are carried and always reported as Unknown.
* Evidence entries carry the CFG-01 reading: "verification" ("presence" or
  "source_check") and "declaration_permitted", when the entry states them. An
  entry that does not state a recognised assurance level is sent with
  verification None: configuration v1.3 makes it incomplete, so its finding is
  Unknown. (Blocking such a requirement from becoming Ready for Matching is the
  demand app's readiness gate, owned by Abhishek/Vishal.) No self-declaration is
  accepted unless the entry permits it explicitly. The two are sent separately and
  "declaration_permitted" never stands in for "verification" (APR-15, NEW-34).
* price_unit (CFG-07) is read from BuyerRequirement and compared exactly by the engine.
* delivery_window_start/end are the fulfilment window for CFG-08.
* product_type_code (BNCS Q5) is read from BuyerRequirement and compared by the engine
  with the product's by exact equality. The demand Ready gate requires it.

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.6.0.

NOTE ON ARCHITECTURE & DECISIONS:
# The requirement must be Ready for Matching (v2.2 §9.2 rule 1, AC-12).
# matching_service.py checks it before any run exists, and the engine checks
# requirement_status again; the API layer (Abhishek, C5) remains the primary gate.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from datetime import date
from typing import Any

from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.schemas.matching_request import (
    EVIDENCE_PRESENCE,
    EVIDENCE_SOURCE_CHECK,
    RULES_VERSION,
    BuyerRequirementPayload,
    EvidenceCriterionPayload,
    MandatoryCriteriaPayload,
    MatchingRequestPayload,
    PreferenceCriteriaPayload,
    SupplierCandidatePayload,
)

# Must equal the engine constants (checked by test_contract.py).
MAX_CANDIDATES_PER_REQUEST = 1000
MAX_LONG_TEXT_LENGTH = 5000
MANUAL_REVIEW_OPERATOR = "manual_review"
# Free-text criteria are display-only; capped so they stay within the engine's
# MAX_CRITERION_VALUE_CHARS bound (ai_matching/core/constants.py).
MAX_FREE_TEXT_CHARS = 500


def build_matching_request(
    requirement: BuyerRequirementPayload,
    candidates: Sequence[SupplierCandidatePayload],
    evaluation_date: date,
    correlation_id: str = "",
    rules_version: str = RULES_VERSION,
) -> MatchingRequestPayload:
    """Build a self-contained, versioned matching request (v2.2 AC-18)."""
    if not requirement.requirement_id:
        raise InvalidMatchingPayloadError("Requirement ID is required.")
    if requirement.requirement_version < 1:
        raise InvalidMatchingPayloadError("Requirement version must be 1 or greater.")
    if not rules_version or not rules_version.strip():
        raise InvalidMatchingPayloadError(
            "A rules version is required so the run can be traced."
        )
    if not isinstance(evaluation_date, date):
        raise InvalidMatchingPayloadError("An evaluation date is required.")
    if len(candidates) > MAX_CANDIDATES_PER_REQUEST:
        raise InvalidMatchingPayloadError(
            f"Too many candidates ({len(candidates)}); the engine accepts at most {MAX_CANDIDATES_PER_REQUEST}."
        )
    ids = [candidate.candidate_id for candidate in candidates]
    if len(ids) != len(set(ids)):
        raise InvalidMatchingPayloadError(
            "Candidate IDs must be unique within a request."
        )

    return MatchingRequestPayload(
        evaluation_date=evaluation_date.isoformat(),
        requirement=requirement,
        candidates=tuple(candidates),
        correlation_id=correlation_id or "",
        rules_version=rules_version.strip(),
    )


# ---------------------------------------------------------------------------
# Adapter: apps.demand.models.BuyerRequirement -> BuyerRequirementPayload
# ---------------------------------------------------------------------------


def _entry_text(entry: Any) -> str:
    """Display text of a free-text entry, capped (the engine only shows the first 200 characters)."""
    if isinstance(entry, dict):
        for key in ("name", "text", "description", "document_name", "label"):
            if isinstance(entry.get(key), str) and entry[key].strip():
                return entry[key].strip()[:MAX_FREE_TEXT_CHARS]
        return ""
    return str(entry).strip()[:MAX_FREE_TEXT_CHARS] if entry is not None else ""


def _mandatory_criteria(entries: Any) -> tuple[MandatoryCriteriaPayload, ...]:
    result = []
    for i, entry in enumerate(entries or []):
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("criterion_key"), str)
            and isinstance(entry.get("operator"), str)
            and isinstance(entry.get("value"), dict)
        ):
            result.append(
                MandatoryCriteriaPayload(
                    entry["criterion_key"], entry["operator"], entry["value"]
                )
            )
        else:
            result.append(
                MandatoryCriteriaPayload(
                    criterion_key=f"manual_review_{i + 1}",
                    operator=MANUAL_REVIEW_OPERATOR,
                    value={"text": _entry_text(entry)},
                )
            )
    return tuple(result)


def _preferences(entries: Any) -> tuple[PreferenceCriteriaPayload, ...]:
    result = []
    for i, entry in enumerate(entries or []):
        if (
            isinstance(entry, dict)
            and isinstance(entry.get("preference_key"), str)
            and isinstance(entry.get("value"), dict)
        ):
            result.append(
                PreferenceCriteriaPayload(entry["preference_key"], entry["value"])
            )
        else:
            # Free text: carried for transparency, always reported as Unknown.
            result.append(
                PreferenceCriteriaPayload(
                    f"free_text_{i + 1}", {"text": _entry_text(entry)}
                )
            )
    return tuple(result)


def _verification(entry: dict) -> str | None:
    """CFG-01 assurance level of an evidence entry; None when it is missing or not recognised (v1.3)."""
    value = (
        str(entry.get("verification") or "")
        .strip()
        .lower()
        .replace("-", "_")
        .replace(" ", "_")
    )
    return value if value in (EVIDENCE_PRESENCE, EVIDENCE_SOURCE_CHECK) else None


def _evidence(entries: Any) -> tuple[EvidenceCriterionPayload, ...]:
    result = []
    for entry in entries or []:
        verification, declaration_permitted = None, False
        if isinstance(entry, dict):
            evidence_type = (
                entry.get("evidence_type")
                or entry.get("document_type")
                or entry.get("document_name")
            )
            if "classification" in entry:
                classification = str(entry["classification"])
            else:
                classification = (
                    "preferred" if entry.get("is_mandatory") is False else "mandatory"
                )
            verification = _verification(entry)
            # Only an explicit True permits a declaration, and never with a source check (CFG-01).
            declaration_permitted = (
                entry.get("declaration_permitted") is True
                and verification != EVIDENCE_SOURCE_CHECK
            )
        else:
            evidence_type, classification = entry, "mandatory"
        if isinstance(evidence_type, str) and evidence_type.strip():
            lot_number = (
                str(entry.get("lot_number") or "").strip()
                if isinstance(entry, dict)
                else ""
            )
            result.append(
                EvidenceCriterionPayload(
                    evidence_type=evidence_type.strip(),
                    classification=classification,
                    verification=verification,
                    declaration_permitted=declaration_permitted,
                    lot_number=lot_number,
                )
            )
    return tuple(result)


_TOKEN_SEPARATORS = re.compile(r"[\s\-/&]+")


def evidence_type_token(value: str) -> str:
    """The form in which the engine compares evidence types (checked by test_contract.py)."""
    text = "".join(
        " " if unicodedata.category(ch).startswith("C") else ch
        for ch in unicodedata.normalize("NFKC", value or "")
    )
    return _TOKEN_SEPARATORS.sub("_", text.strip().upper()).strip("_")


def mandatory_evidence_types(requirement) -> set[str]:
    """The evidence types a requirement makes mandatory, as the engine compares them."""
    return {
        evidence_type_token(item.evidence_type)
        for item in _evidence(requirement.required_evidence)
        if item.classification.strip().lower() == "mandatory"
    }


def preferred_evidence_keys(required_evidence: Any) -> set[str]:
    """
    The preference keys ("evidence.<TYPE>") that the engine makes from preferred evidence. A type
    that is also mandatory gets none (checked by apps/demand/test_criteria_validation.py).
    """
    if not isinstance(required_evidence, list):
        return set()
    types: dict[bool, set[str]] = {True: set(), False: set()}
    for item in _evidence(required_evidence):
        mandatory = item.classification.strip().lower() == "mandatory"
        types[mandatory].add(evidence_type_token(item.evidence_type))
    return {f"evidence.{name}" for name in types[False] - types[True]}


def _iso(value) -> str | None:
    return value.isoformat() if value else None


def requirement_payload_from_model(requirement) -> BuyerRequirementPayload:
    """Map a BuyerRequirement instance (read-only) to the engine payload."""
    specification = requirement.product_specifications or ""
    if len(specification) > MAX_LONG_TEXT_LENGTH:
        raise InvalidMatchingPayloadError(
            f"Product specifications exceed {MAX_LONG_TEXT_LENGTH} characters and cannot be matched."
        )
    return BuyerRequirementPayload(
        requirement_id=str(requirement.id),
        requirement_version=int(requirement.version),
        requirement_status=requirement.requirement_status or "",
        title=requirement.requirement_title or "",
        product_category=requirement.product_category or "",
        product_type_code=requirement.product_type_code or "",
        specification_text=specification,
        target_market=requirement.target_market or "",
        quantity_value=requirement.quantity_value,
        quantity_unit=requirement.quantity_unit or "",
        target_price_min=requirement.target_price_min,
        target_price_max=requirement.target_price_max,
        currency_code=requirement.currency_code or "",
        price_basis=requirement.price_basis or "",
        price_unit=requirement.price_unit or "",
        required_lead_time_value=requirement.required_lead_time_value,
        required_lead_time_unit=requirement.required_lead_time_unit or "",
        delivery_window_start=_iso(requirement.delivery_window_start),
        delivery_window_end=_iso(requirement.delivery_window_end),
        mandatory_criteria=_mandatory_criteria(requirement.mandatory_criteria),
        preference_criteria=_preferences(requirement.preferred_criteria),
        evidence_criteria=_evidence(requirement.required_evidence),
    )
