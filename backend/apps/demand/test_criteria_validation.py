"""ISSUE-046: one documented criteria format, checked when a requirement is saved."""

from django.test import SimpleTestCase

from ai_matching.services.eligibility import FIELD_REGISTRY, OPERATORS
from apps.demand.services import (
    CRITERION_OPERATORS,
    PREFERENCE_ONLY_KEYS,
    criteria_errors,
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
