"""ISSUE-046: one documented criteria format, checked when a requirement is saved."""

from dataclasses import asdict

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from pydantic import ValidationError as PydanticValidationError
from rest_framework.test import APIClient

from ai_matching.core import constants
from ai_matching.core.exceptions import InvalidRequestError
from ai_matching.schemas.buyer import (
    BuyerRequirementInput,
    MandatoryCriteriaInput,
    PreferenceCriteriaInput,
)
from ai_matching.services.eligibility import (
    FIELD_REGISTRY,
    OPERATORS,
    parse_mandatory_criteria,
)
from ai_matching.services.preferences import parse_preferences
from ai_matching.services.preprocessing import prepare_requirement
from apps.accounts.models import Role
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.demand.services import (
    CRITERION_OPERATORS,
    MAX_CRITERIA,
    MAX_CRITERION_KEY_LENGTH,
    MAX_CRITERION_VALUE_CHARS,
    MAX_CRITERION_VALUE_DEPTH,
    PREFERENCE_ONLY_KEYS,
    criteria_errors,
)
from apps.matching.services.request_builder import (
    _mandatory_criteria,
    _preferences,
    requirement_payload_from_model,
)


class CriteriaFormatTests(SimpleTestCase):
    def test_vocabulary_equals_the_engine(self):
        self.assertEqual(
            {key: OPERATORS[spec.kind] for key, spec in FIELD_REGISTRY.items()},
            CRITERION_OPERATORS,
        )

    def test_readable_text_and_structured_entries_are_accepted(self):
        mandatory = [
            {"id": "m-1", "name": "Purity 99%", "type": "mandatory"},
            {
                "criterion_key": "moq",
                "operator": "lte",
                "value": {"value": 500, "unit": "KILOGRAM"},
            },
            {
                "criterion_key": "note",
                "operator": "manual_review",
                "value": {"text": "x"},
            },
        ]
        preferred = [
            {"name": "Export experience"},
            {
                "preference_key": "origin_country",
                "value": {"operator": "equals", "value": "IN"},
            },
            {"preference_key": "free", "value": {"text": "Prompt delivery"}},
        ]
        self.assertEqual(criteria_errors(mandatory, preferred), {})
        self.assertEqual(criteria_errors([], []), {})
        self.assertEqual(criteria_errors(None, None), {})

    def test_unreadable_or_unsupported_entries_are_refused(self):
        bad = [
            {"anything": "goes"},
            42,
            "free",
            {"name": "   "},
            {"criterion_key": 5},
            {"criterion_key": "moq"},
            {"criterion_key": "moq", "operator": "in", "value": {"value": 1}},
            {"criterion_key": "moq", "operator": "lte", "value": {}},
            {"criterion_key": "colour", "operator": "equals", "value": {"value": "x"}},
        ]
        for entry in bad:
            with self.subTest(entry=entry):
                self.assertIn("mandatory_criteria", criteria_errors([entry], []))
        self.assertIn("mandatory_criteria", criteria_errors({"name": "x"}, []))

    def test_country_and_export_conditions_are_never_mandatory(self):
        for key in (*PREFERENCE_ONLY_KEYS, "export.licence", "language.label"):
            entry = {
                "criterion_key": key,
                "operator": "equals",
                "value": {"value": "x"},
            }
            with self.subTest(key=key):
                self.assertIn("mandatory_criteria", criteria_errors([entry], []))


DAYS = {"value": 30, "unit": "DAYS"}
PRICE = {"value": 20, "currency": "USD", "basis": "FOB", "price_unit": "KILOGRAM"}


def _without(value, name):
    return {key: item for key, item in value.items() if key != name}


# (key, operator, value). Both sides must refuse every one of these (MATCHING_CONTRACT §6).
REFUSED = [
    ("lead_time", "lte", {"value": 7, "unit": "WEEKS"}),
    ("lead_time", "lte", {"value": 7}),
    ("lead_time", "lte", {"value": "soon", "unit": "DAYS"}),
    ("moq", "lte", {"value": 5}),
    ("moq", "lte", {"value": 5, "unit": "BOXES"}),
    ("moq", "lte", {"value": 5, "unit": []}),
    ("capacity", "gte", {"value": 5, "unit": {}}),
    ("price_max", "lte", {**PRICE, "price_unit": {}}),
    ("price_max", "lte", {**PRICE, "price_unit": ["KILOGRAM"]}),
    ("moq", "lte", {"value": "many", "unit": "KILOGRAM"}),
    ("moq", "lte", {"value": None, "unit": "KILOGRAM"}),
    ("moq", "lte", {"value": True, "unit": "KILOGRAM"}),
    ("moq", "lte", {"value": "NaN", "unit": "KILOGRAM"}),
    ("capacity", "gte", {"value": 5, "unit": "KILOGRAM", "period": "YEAR"}),
    ("capacity", "gte", {"value": 5}),
    ("price_max", "lte", _without(PRICE, "currency")),
    ("price_max", "lte", _without(PRICE, "basis")),
    ("price_max", "lte", _without(PRICE, "price_unit")),
    ("price_min", "gte", {**PRICE, "currency": "DOLLAR"}),
    ("product_category", "equals", {"value": "food"}),
    ("product_category", "equals", {"value": ["AGRICULTURE_FOOD"]}),
    ("product_category", "in", {"value": []}),
    ("product_type_code", "equals", {"value": "CUMIN_SEEDS"}),
    ("product_type_code", "manual_review", {"text": "x"}),
    ("x" * 101, "manual_review", {"text": "x"}),
    ("note", "manual_review", {"text": "x" * 4001}),
    ("note", "manual_review", {"text": [[[["x"]]]]}),
]
ACCEPTED = [
    ("lead_time", "lte", DAYS),
    ("lead_time", "gte", {"value": "30", "unit": "day"}),
    ("moq", "lte", {"value": 500, "unit": "KILOGRAM"}),
    ("moq", "equals", {"value": 0.5, "unit": "MT"}),
    ("capacity", "gte", {"value": 5, "unit": "KILOGRAM"}),
    ("capacity", "gte", {"value": 5, "unit": "KILOGRAM", "period": "month"}),
    ("price_max", "lte", PRICE),
    ("price_min", "gte", PRICE),
    ("product_category", "equals", {"value": "AGRICULTURE_FOOD"}),
    ("product_category", "in", {"value": ["Agriculture and Food", "CHEMICALS"]}),
    ("note", "manual_review", {"text": "x"}),
]
# The same for preferences that can never be mandatory (CFG-10).
REFUSED_PREFERENCES = [
    ("origin_country", "equals", {"value": "India"}),
    ("supplier_country", "in", {"value": []}),
    ("export.", "equals", {"value": "x"}),
    ("export.licence", "like", {"value": "x"}),
    ("export.licence", "equals", {"value": "  "}),
    ("export.licence", "equals", {"value": ["x"]}),
    ("export.years", "gte", {"value": "many"}),
    ("export.years", "between", {"value": [5, 1]}),
    ("language.label", "in", {"value": []}),
]
ACCEPTED_PREFERENCES = [
    ("origin_country", "equals", {"value": "in"}),
    ("supplier_country", "in", {"value": ["IN", "CN"]}),
    ("export.licence", "equals", {"value": True}),
    ("export.years", "between", {"value": [1, 5]}),
    ("language.label", "in", {"value": ["zh", "en"]}),
]


def _mandatory(key, operator, value):
    return {"criterion_key": key, "operator": operator, "value": value}


def _preference(key, operator, value):
    return {"preference_key": key, "value": {"operator": operator, **value}}


def _engine_refuses(mandatory, preferred):
    """What the engine does with these criteria, sent the way Django sends them."""
    try:
        parse_mandatory_criteria(
            [
                MandatoryCriteriaInput(**asdict(item))
                for item in _mandatory_criteria(mandatory)
            ]
        )
        parse_preferences(
            [
                PreferenceCriteriaInput(**asdict(item))
                for item in _preferences(preferred)
            ],
            [],
        )
    except (InvalidRequestError, PydanticValidationError):
        return True
    return False


class CriteriaValueTests(SimpleTestCase):
    """The contents of 'value' and repeated keys (found by Harish on 2 January 2027)."""

    def check(self, mandatory, preferred, refused):
        self.assertEqual(bool(criteria_errors(mandatory, preferred)), refused)
        self.assertEqual(_engine_refuses(mandatory, preferred), refused)

    def test_mandatory_values_are_judged_as_the_engine_judges_them(self):
        for cases, refused in ((REFUSED, True), (ACCEPTED, False)):
            for case in cases:
                with self.subTest(case=str(case)[:120]):
                    self.check([_mandatory(*case)], [], refused)

    def test_preference_values_are_judged_as_the_engine_judges_them(self):
        for cases, refused in (
            (REFUSED + REFUSED_PREFERENCES, True),
            (ACCEPTED + ACCEPTED_PREFERENCES, False),
        ):
            for case in cases:
                with self.subTest(case=str(case)[:120]):
                    self.check([], [_preference(*case)], refused)

    def test_a_key_can_be_used_only_once_in_each_list(self):
        lead_time = ("lead_time", "lte", DAYS)
        text = {"name": "Clean bags"}
        self.check([_mandatory(*lead_time)] * 2, [], True)
        self.check([], [_preference(*lead_time)] * 2, True)
        self.check([_mandatory("manual_review_2", *ACCEPTED[-1][1:]), text], [], True)
        # Text entries have no key, and the two lists are separate.
        self.check([text, text], [text, text], False)
        self.check([_mandatory(*lead_time)], [_preference(*lead_time)], False)

    def test_size_limits_equal_the_engine(self):
        self.assertEqual(
            (
                MAX_CRITERIA,
                MAX_CRITERION_KEY_LENGTH,
                MAX_CRITERION_VALUE_CHARS,
                MAX_CRITERION_VALUE_DEPTH,
            ),
            (
                constants.MAX_CRITERIA_PER_REQUIREMENT,
                constants.MAX_CODE_LENGTH,
                constants.MAX_CRITERION_VALUE_CHARS,
                constants.MAX_CRITERION_VALUE_DEPTH,
            ),
        )
        text = {"name": "Clean bags"}
        self.assertEqual(criteria_errors([text] * MAX_CRITERIA, []), {})
        self.assertIn(
            "mandatory_criteria", criteria_errors([text] * (MAX_CRITERIA + 1), [])
        )


# Valid alone. Together the engine gets the key evidence.TEST_REPORT twice.
EVIDENCE_PREFERENCE = [
    {"preference_key": "evidence.TEST_REPORT", "value": {"text": "x"}}
]
PREFERRED_EVIDENCE = [{"document_name": "Test Report", "classification": "preferred"}]


class CriteriaApiTests(TestCase):
    """Refused on save and, for a requirement stored earlier, at the Ready gate."""

    BAD = (
        [_mandatory("lead_time", "lte", {"value": 7, "unit": "WEEKS"})],
        [_mandatory("lead_time", "lte", DAYS)] * 2,
        [_mandatory("moq", "lte", {"value": 5, "unit": []})],
        [_mandatory("price_max", "lte", {**PRICE, "price_unit": {}})],
    )

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="criteria@example.test",
            password="Synthetic-Pass-6!",
            role=Role.COMMERCIAL_ANALYST,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.fields = {
            "buyer_organisation_name": "Synthetic Buyer",
            "target_market": "CN",
            "product_category": "AGRICULTURE_FOOD",
            "product_type_code": "CUMIN_SEEDS",
            "product_specifications": "Whole",
            "quantity_value": "10",
            "quantity_unit": "METRIC_TONNE",
            "delivery_location": "Shanghai",
        }

    def mark_ready(self, requirement):
        return self.client.post(
            f"/api/v1/requirements/{requirement.pk}/mark-ready/",
            {"version": requirement.version},
            format="json",
        )

    def test_a_bad_value_or_repeated_key_is_refused_on_save(self):
        for criteria in self.BAD:
            with self.subTest(criteria=criteria):
                response = self.client.post(
                    "/api/v1/requirements/",
                    {**self.fields, "mandatory_criteria": criteria},
                    format="json",
                )
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn("mandatory_criteria", response.json()["field_errors"])
        self.assertFalse(BuyerRequirement.objects.exists())

    def test_a_requirement_stored_earlier_stays_draft(self):
        for criteria in self.BAD:
            with self.subTest(criteria=criteria):
                requirement = BuyerRequirement.objects.create(
                    **self.fields, mandatory_criteria=criteria, created_by=self.user
                )
                response = self.mark_ready(requirement)
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn("mandatory_criteria", response.json()["field_errors"])
                requirement.refresh_from_db()
                self.assertEqual(
                    requirement.requirement_status, RequirementStatus.DRAFT
                )

    def test_a_preference_and_preferred_evidence_cannot_share_a_key(self):
        both = {
            "preferred_criteria": EVIDENCE_PREFERENCE,
            "required_evidence": PREFERRED_EVIDENCE,
        }
        url = "/api/v1/requirements/"
        response = self.client.post(url, {**self.fields, **both}, format="json")
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn("preferred_criteria", response.json()["field_errors"])

        # The second input is refused when it arrives in a later edit, in either order.
        for first, second in (tuple(both), tuple(both)[::-1]):
            with self.subTest(second=second):
                created = self.client.post(
                    url, {**self.fields, first: both[first]}, format="json"
                )
                self.assertEqual(created.status_code, 201, created.content)
                body = created.json()
                response = self.client.patch(
                    f"{url}{body['id']}/",
                    {second: both[second], "version": body["version"]},
                    format="json",
                )
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn("preferred_criteria", response.json()["field_errors"])

        stored = BuyerRequirement.objects.create(
            **self.fields, **both, created_by=self.user
        )
        response = self.mark_ready(stored)
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn("preferred_criteria", response.json()["field_errors"])
        stored.refresh_from_db()
        self.assertEqual(stored.requirement_status, RequirementStatus.DRAFT)

    def test_the_shared_key_is_found_exactly_when_the_engine_finds_it(self):
        mandatory = {
            "document_name": "test-report",
            "classification": "mandatory",
            "verification": "presence",
            "declaration_permitted": False,
        }
        for evidence, refused in (
            ([], False),
            (PREFERRED_EVIDENCE, True),
            ([{"evidence_type": "TEST_REPORT", "is_mandatory": False}], True),
            ([{"document_name": "Other", "classification": "preferred"}], False),
            ([mandatory], False),
            # A type that is mandatory and preferred counts only as mandatory.
            ([mandatory, *PREFERRED_EVIDENCE], False),
        ):
            with self.subTest(evidence=evidence):
                requirement = BuyerRequirement.objects.create(
                    **self.fields,
                    preferred_criteria=EVIDENCE_PREFERENCE,
                    required_evidence=evidence,
                    created_by=self.user,
                )
                payload = asdict(requirement_payload_from_model(requirement))
                prepared = prepare_requirement(BuyerRequirementInput(**payload))
                try:
                    parse_preferences(
                        BuyerRequirementInput(**payload).preference_criteria,
                        prepared.values["preferred_evidence"],
                    )
                    engine_refuses = False
                except InvalidRequestError:
                    engine_refuses = True
                self.assertEqual(engine_refuses, refused)
                self.assertEqual(
                    self.mark_ready(requirement).status_code, 400 if refused else 200
                )

    def test_a_valid_criterion_reaches_ready(self):
        response = self.client.post(
            "/api/v1/requirements/",
            {
                **self.fields,
                "mandatory_criteria": [_mandatory("lead_time", "lte", DAYS)],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        requirement = BuyerRequirement.objects.get()
        self.assertEqual(self.mark_ready(requirement).status_code, 200)
