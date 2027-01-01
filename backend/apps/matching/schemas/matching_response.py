"""
Matching Response Payload Schemas.

Represents data payloads received by Django from the FastAPI matching engine:
MatchingResponsePayload, CandidateResultPayload, MandatoryFindingPayload,
PreferenceFindingPayload, MatchWarningPayload and EngineErrorPayload.

from_dict() validates the response against the contract before anything is
handed to the result handler. Django re-checks the Baseline v2.2 §9.3 result
logic and the rule-10 preference boundary itself, so a response that breaks
them can never be persisted. A violation raises InvalidMatchingPayloadError,
which run_matching() records as a failed run (D-26).

Author: Alok Tiwari (C7 — AI Matching and Data Intelligence Engineer)
Architecture: Component A (Django Integration Layer)
Status: Contract 0.6.0 (docs/ai/MATCHING_CONTRACT.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.matching.exceptions.matching_exceptions import InvalidMatchingPayloadError
from apps.matching.schemas.matching_request import CONTRACT_VERSION, RULES_VERSION

ENGINE = "deterministic_rules"
ELIGIBILITY_RESULTS = ("ELIGIBLE", "INFORMATION_REQUIRED", "NOT_ELIGIBLE")
CRITERION_OUTCOMES = {"PASS", "UNKNOWN", "FAIL"}
PREFERENCE_OUTCOMES = {"MET", "NOT_MET", "UNKNOWN"}
MATCHING_RULES = {
    "CATEGORY_FIT",
    "PRODUCT_TYPE",
    "TECHNICAL_SPECIFICATION",
    "QUANTITY_CAPACITY",
    "MOQ",
    "LEAD_TIME_DELIVERY",
    "REQUIRED_EVIDENCE",
    "COMMERCIAL_FIT",
    "EXPORT_LANGUAGE",
    "UNSTRUCTURED_CRITERION",
}


def _require(data: Any, key: str, kind: type | tuple[type, ...], where: str) -> Any:
    if not isinstance(data, dict) or key not in data:
        raise InvalidMatchingPayloadError(
            f"Engine response is missing '{where}.{key}'."
        )
    value = data[key]
    # bool is a subclass of int; reject it wherever a number is expected.
    if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
        raise InvalidMatchingPayloadError(
            f"Engine response field '{where}.{key}' has the wrong type."
        )
    return value


def _optional_int(data: dict, key: str, where: str) -> int | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise InvalidMatchingPayloadError(
            f"Engine response field '{where}.{key}' must be a positive integer."
        )
    return value


def _optional_str(data: dict, key: str) -> str | None:
    value = data.get(key)
    return None if value is None else str(value)


def _optional_list(data: dict, key: str, where: str) -> list:
    """A list field the engine may omit (default empty). Any other type is a contract violation."""
    value = data.get(key, [])
    if not isinstance(value, list):
        raise InvalidMatchingPayloadError(
            f"Engine response field '{where}.{key}' must be a list."
        )
    return value


def result_for(outcomes: set[str]) -> str:
    """v2.2 §9.3: any FAIL -> NOT_ELIGIBLE; else any UNKNOWN -> INFORMATION_REQUIRED; else ELIGIBLE."""
    if "FAIL" in outcomes:
        return "NOT_ELIGIBLE"
    if "UNKNOWN" in outcomes:
        return "INFORMATION_REQUIRED"
    return "ELIGIBLE"


@dataclass(frozen=True)
class MandatoryFindingPayload:
    rule: str
    criterion_key: str
    outcome: str
    detail: str
    reason_code: str | None = None

    @classmethod
    def from_dict(cls, data: Any, where: str) -> MandatoryFindingPayload:
        rule = _require(data, "rule", str, where)
        outcome = _require(data, "outcome", str, where)
        if rule not in MATCHING_RULES:
            raise InvalidMatchingPayloadError(f"Unknown rule at '{where}'.")
        if outcome not in CRITERION_OUTCOMES:
            raise InvalidMatchingPayloadError(
                f"Unknown criterion outcome at '{where}'."
            )
        reason_code = data.get("reason_code")
        if reason_code is not None and not isinstance(reason_code, str):
            raise InvalidMatchingPayloadError(
                f"Engine response field '{where}.reason_code' must be a string or null."
            )
        return cls(
            rule,
            _require(data, "criterion_key", str, where),
            outcome,
            str(data.get("detail", "")),
            reason_code=reason_code or None,
        )


@dataclass(frozen=True)
class PreferenceFindingPayload:
    preference_key: str
    outcome: str
    detail: str

    @classmethod
    def from_dict(cls, data: Any, where: str) -> PreferenceFindingPayload:
        outcome = _require(data, "outcome", str, where)
        if outcome not in PREFERENCE_OUTCOMES:
            raise InvalidMatchingPayloadError(
                f"Unknown preference outcome at '{where}'."
            )
        return cls(
            _require(data, "preference_key", str, where),
            outcome,
            str(data.get("detail", "")),
        )


@dataclass(frozen=True)
class MatchWarningPayload:
    flag: str
    field: str
    message: str

    @classmethod
    def from_dict(cls, data: Any, where: str) -> MatchWarningPayload:
        return cls(
            _require(data, "flag", str, where),
            _require(data, "field", str, where),
            _require(data, "message", str, where),
        )


@dataclass(frozen=True)
class NotIncludedPayload:
    """A candidate the engine did not evaluate (configuration v1.3: Phase 2 category). No result."""

    candidate_id: str
    supplier_id: str
    reason_code: str
    detail: str

    @classmethod
    def from_dict(cls, data: Any, where: str) -> NotIncludedPayload:
        return cls(
            _require(data, "candidate_id", str, where),
            _require(data, "supplier_id", str, where),
            _require(data, "reason_code", str, where),
            _require(data, "detail", str, where),
        )


@dataclass(frozen=True)
class CandidateResultPayload:
    candidate_id: str
    supplier_id: str
    supplier_version: int | None
    product_version: int | None
    assessment_id: str | None
    assessment_version: int | None
    readiness_outcome: str | None
    eligibility_result: str
    mandatory_findings: tuple[MandatoryFindingPayload, ...]
    preferences_evaluated: bool
    preference_findings: tuple[PreferenceFindingPayload, ...]
    preferences_met: int
    preferences_total: int
    explanation: tuple[str, ...]
    warnings: tuple[MatchWarningPayload, ...]

    @classmethod
    def from_dict(cls, data: Any, where: str) -> CandidateResultPayload:
        result = _require(data, "eligibility_result", str, where)
        if result not in ELIGIBILITY_RESULTS:
            raise InvalidMatchingPayloadError(
                f"Unknown eligibility result at '{where}'."
            )
        findings = tuple(
            MandatoryFindingPayload.from_dict(item, f"{where}.mandatory_findings[{i}]")
            for i, item in enumerate(_require(data, "mandatory_findings", list, where))
        )
        if not findings:
            raise InvalidMatchingPayloadError(f"'{where}' has no mandatory findings.")
        if result != result_for({f.outcome for f in findings}):
            raise InvalidMatchingPayloadError(
                f"'{where}' result does not follow the v2.2 §9.3 logic."
            )

        evaluated = _require(data, "preferences_evaluated", bool, where)
        preferences = tuple(
            PreferenceFindingPayload.from_dict(
                item, f"{where}.preference_findings[{i}]"
            )
            for i, item in enumerate(_require(data, "preference_findings", list, where))
        )
        if result != "ELIGIBLE" and (evaluated or preferences):
            raise InvalidMatchingPayloadError(
                f"'{where}' has preferences but is not ELIGIBLE (v2.2 §9.2 rule 10)."
            )
        met = _require(data, "preferences_met", int, where)
        total = _require(data, "preferences_total", int, where)
        if total != len(preferences) or met != sum(
            1 for p in preferences if p.outcome == "MET"
        ):
            raise InvalidMatchingPayloadError(
                f"'{where}' preference counts do not match its findings."
            )
        explanation = tuple(
            str(line) for line in _require(data, "explanation", list, where)
        )
        if not explanation:
            raise InvalidMatchingPayloadError(
                f"'{where}' has no explanation (v2.2 §9.4)."
            )

        return cls(
            candidate_id=_require(data, "candidate_id", str, where),
            supplier_id=_require(data, "supplier_id", str, where),
            supplier_version=_optional_int(data, "supplier_version", where),
            product_version=_optional_int(data, "product_version", where),
            assessment_id=_optional_str(data, "assessment_id"),
            assessment_version=_optional_int(data, "assessment_version", where),
            readiness_outcome=_optional_str(data, "readiness_outcome"),
            eligibility_result=result,
            mandatory_findings=findings,
            preferences_evaluated=evaluated,
            preference_findings=preferences,
            preferences_met=met,
            preferences_total=total,
            explanation=explanation,
            warnings=tuple(
                MatchWarningPayload.from_dict(item, f"{where}.warnings[{i}]")
                for i, item in enumerate(_optional_list(data, "warnings", where))
            ),
        )


@dataclass(frozen=True)
class MatchingResponsePayload:
    contract_version: str
    status: str
    engine: str
    rules_version: str
    evaluation_date: str
    requirement_id: str
    requirement_version: int
    results: tuple[CandidateResultPayload, ...]
    run_warnings: tuple[str, ...]
    metrics: dict[str, int]
    not_included: tuple[NotIncludedPayload, ...] = ()
    dictionary_version: str = ""

    def count(self, eligibility_result: str) -> int:
        return sum(
            1 for r in self.results if r.eligibility_result == eligibility_result
        )

    @classmethod
    def from_dict(cls, data: Any) -> MatchingResponsePayload:
        if _require(data, "contract_version", str, "response") != CONTRACT_VERSION:
            raise InvalidMatchingPayloadError(
                "Engine response uses an unsupported contract version."
            )
        if _require(data, "status", str, "response") != "completed":
            raise InvalidMatchingPayloadError(
                "A successful engine response must have status 'completed'."
            )
        if _require(data, "engine", str, "response") != ENGINE:
            raise InvalidMatchingPayloadError(
                "Engine response does not come from the deterministic rules engine."
            )
        if _require(data, "rules_version", str, "response") != RULES_VERSION:
            raise InvalidMatchingPayloadError(
                "Engine response uses an unexpected rules version."
            )

        results = tuple(
            CandidateResultPayload.from_dict(item, f"results[{i}]")
            for i, item in enumerate(_require(data, "results", list, "response"))
        )
        not_included = tuple(
            NotIncludedPayload.from_dict(item, f"response.not_included[{i}]")
            for i, item in enumerate(_optional_list(data, "not_included", "response"))
        )
        ids = [r.candidate_id for r in results] + [n.candidate_id for n in not_included]
        if len(ids) != len(set(ids)):
            raise InvalidMatchingPayloadError(
                "Engine response lists a candidate more than once."
            )
        run_warnings = _optional_list(data, "run_warnings", "response")
        if not all(isinstance(w, str) for w in run_warnings):
            raise InvalidMatchingPayloadError(
                "Engine response field 'response.run_warnings' must list text only."
            )
        dictionary_version = data.get("dictionary_version", "")
        if dictionary_version is None:
            dictionary_version = ""
        if not isinstance(dictionary_version, str):
            raise InvalidMatchingPayloadError(
                "Engine response field 'response.dictionary_version' must be a string."
            )

        return cls(
            contract_version=data["contract_version"],
            status=data["status"],
            engine=data["engine"],
            rules_version=data["rules_version"],
            evaluation_date=_require(data, "evaluation_date", str, "response"),
            requirement_id=_require(data, "requirement_id", str, "response"),
            requirement_version=_require(data, "requirement_version", int, "response"),
            results=results,
            run_warnings=tuple(run_warnings),
            metrics=dict(_require(data, "metrics", dict, "response")),
            not_included=not_included,
            dictionary_version=dictionary_version,
        )

    def check_matches_request(self, request) -> None:
        """
        Reject a response that does not answer the request that was sent (AC-18, D-26).

        The run record must cite the requirement, rules version, evaluation date and
        candidate input versions Django submitted, so the engine's copies are checked:
        every submitted candidate appears exactly once, either as a result (with that
        candidate's IDs and versions) or as not included (with its supplier ID), and
        nothing else appears.
        """
        req = request.requirement
        if (self.requirement_id, self.requirement_version) != (
            req.requirement_id,
            req.requirement_version,
        ):
            raise InvalidMatchingPayloadError(
                "Engine response is for a different requirement or requirement version."
            )
        if self.rules_version != request.rules_version:
            raise InvalidMatchingPayloadError(
                "Engine response uses a different rules version from the request."
            )
        if self.evaluation_date != request.evaluation_date:
            raise InvalidMatchingPayloadError(
                "Engine response uses a different evaluation date from the request."
            )

        submitted = {c.candidate_id: c for c in request.candidates}
        answered = [r.candidate_id for r in self.results] + [
            n.candidate_id for n in self.not_included
        ]
        if set(answered) != set(submitted) or len(answered) != len(submitted):
            raise InvalidMatchingPayloadError(
                "Engine response does not account for each submitted candidate exactly once."
            )
        for n in self.not_included:
            if n.supplier_id != submitted[n.candidate_id].supplier_id:
                raise InvalidMatchingPayloadError(
                    "Engine response changes a not-included candidate's supplier."
                )
        for r in self.results:
            c = submitted[r.candidate_id]
            sent = (
                c.supplier_id,
                c.supplier_version,
                c.product_version,
                c.assessment_id,
                c.assessment_version,
                c.readiness_outcome,
            )
            got = (
                r.supplier_id,
                r.supplier_version,
                r.product_version,
                r.assessment_id,
                r.assessment_version,
                r.readiness_outcome,
            )
            if sent != got:
                raise InvalidMatchingPayloadError(
                    "Engine response changes a candidate's input versions."
                )


@dataclass(frozen=True)
class EngineErrorPayload:
    """The error envelope the engine returns on any non-2xx response (D-26: carries an error reference)."""

    code: str
    message: str
    field_errors: dict[str, list[str]]
    correlation_id: str
    error_reference: str = ""

    @classmethod
    def from_dict(cls, data: Any) -> EngineErrorPayload:
        if not isinstance(data, dict):
            return cls(
                "matching_engine_error",
                "The matching engine returned an unreadable error.",
                {},
                "",
            )
        field_errors = (
            data.get("field_errors")
            if isinstance(data.get("field_errors"), dict)
            else {}
        )
        return cls(
            code=str(data.get("code", "matching_engine_error")),
            message=str(data.get("message", "The matching engine returned an error.")),
            field_errors=field_errors,
            correlation_id=str(data.get("correlation_id", "")),
            error_reference=str(data.get("error_reference", ""))[:100],
        )
