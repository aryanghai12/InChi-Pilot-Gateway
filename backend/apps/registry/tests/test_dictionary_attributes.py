"""NEW-54 / APR-14: dictionary v0.9.2 attributes in Django. Off unless a test turns them on."""

import os
from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APITestCase

from ai_matching.core import constants as engine
from ai_matching.services.eligibility import APPROVED_DICTIONARY_ATTRIBUTES
from apps.accounts.models import Role, User
from apps.demand.services import criteria_errors
from apps.matching.services.supplier_selector import candidate_from_product
from apps.registry.dictionary_attributes import (
    ATTRIBUTES,
    CODE_OPERATORS,
    DICTIONARY_ENV,
    DICTIONARY_VERSION,
    NUMBER_OPERATORS,
    PCT_UNIT,
    declared_attribute_errors,
)
from apps.registry.models import (
    Product,
    ProductTypeCode,
    ProductVersion,
    Supplier,
    SupplierStatus,
)

ON = patch.dict(os.environ, {DICTIONARY_ENV: "true"})
OFF = patch.dict(os.environ, {DICTIONARY_ENV: "false"})
MOISTURE = {"spec.moisture_content": {"value": 9.5, "unit": PCT_UNIT}}


class DictionaryAttributesTests(APITestCase):
    def setUp(self):
        self.analyst = User.objects.create_user(
            email="dictionary-analyst@bncs.local", role=Role.COMMERCIAL_ANALYST
        )
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Dictionary Supplier",
            country_of_registration="IN",
            record_status=SupplierStatus.COMPLETE,
        )
        self.product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic cumin",
            product_category="AGRICULTURE_FOOD",
            product_type_code=ProductTypeCode.CUMIN_SEEDS,
        )
        self.url = f"/api/v1/products/{self.product.id}/"
        self.client.force_authenticate(self.analyst)

    def save(self, declared, version=1):
        return self.client.patch(
            self.url,
            {"declared_attributes": declared, "version": version},
            format="json",
        )

    def test_vocabulary_equals_the_engine(self):
        self.assertEqual(DICTIONARY_ENV, engine.DICTIONARY_ENV)
        self.assertEqual(DICTIONARY_VERSION, engine.DICTIONARY_VERSION)
        self.assertEqual(set(ATTRIBUTES), set(APPROVED_DICTIONARY_ATTRIBUTES))
        for key, (_, codes) in ATTRIBUTES.items():
            _, operators, unit, engine_codes = APPROVED_DICTIONARY_ATTRIBUTES[key]
            self.assertEqual(
                set(CODE_OPERATORS if codes else NUMBER_OPERATORS), operators
            )
            self.assertEqual(None if codes else PCT_UNIT, unit)
            self.assertEqual(set(codes) if codes else None, engine_codes)

    @OFF
    def test_off_refuses_values_hides_the_list_and_sends_nothing(self):
        self.assertEqual(self.save(MOISTURE).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.save({}).status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get("/api/v1/dictionary-attributes/").json(),
            {"enabled": False, "dictionary_version": "", "attributes": []},
        )
        self.product.declared_attributes = MOISTURE
        self.assertEqual(candidate_from_product(self.product).declared_attributes, {})
        criterion = {
            "criterion_key": "spec.moisture_content",
            "operator": "lte",
            "value": {"value": 10, "unit": PCT_UNIT},
        }
        self.assertIn("mandatory_criteria", criteria_errors([criterion], []))

    @ON
    def test_on_stores_versions_and_sends_the_value(self):
        response = self.save(MOISTURE)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.json())
        self.product.refresh_from_db()
        self.assertEqual(self.product.declared_attributes, MOISTURE)
        version = ProductVersion.objects.get(product=self.product, version=2)
        self.assertEqual(version.content["declared_attributes"], MOISTURE)
        self.assertEqual(
            candidate_from_product(self.product).declared_attributes, MOISTURE
        )
        listed = self.client.get("/api/v1/dictionary-attributes/").json()
        self.assertEqual([a["key"] for a in listed["attributes"]], list(ATTRIBUTES))

    @ON
    def test_invalid_declared_values_are_refused(self):
        bad = [
            {"spec.grade": {"value": "A"}},
            {"spec.foreign_matter": {"value": 1, "unit": PCT_UNIT}},
            {"spec.product_form": {"value": "POWDER"}},
            {"spec.product_form": {"value": "whole"}},
            {"spec.product_form": "WHOLE"},
            {"spec.packaging_type": {"value": "BAG", "unit": "KG"}},
            {"spec.moisture_content": {"value": 9.55, "unit": PCT_UNIT}},
            {"spec.moisture_content": {"value": 100.1, "unit": PCT_UNIT}},
            {"spec.moisture_content": {"value": -1, "unit": PCT_UNIT}},
            {"spec.moisture_content": {"value": True, "unit": PCT_UNIT}},
            {"spec.moisture_content": {"value": 9}},
            [],
        ]
        for declared in bad:
            with self.subTest(declared=declared):
                self.assertTrue(declared_attribute_errors(declared) or declared == [])
                self.assertEqual(
                    self.save(declared).status_code, status.HTTP_400_BAD_REQUEST
                )
        for value in (0, "0.0", 100, "100.0", 9.5):
            with self.subTest(value=value):
                declared = {
                    "spec.extraneous_matter": {"value": value, "unit": PCT_UNIT}
                }
                self.assertEqual(declared_attribute_errors(declared), [])

    @ON
    def test_buyer_criteria_are_checked(self):
        def errors(key, operator, value):
            entry = {"criterion_key": key, "operator": operator, "value": value}
            return criteria_errors([entry], [])

        good = [
            ("spec.product_form", "in", {"value": ["WHOLE", "CRACKED"]}),
            ("spec.packaging_type", "equals", {"value": "BAG"}),
            ("spec.moisture_content", "lte", {"value": 10, "unit": PCT_UNIT}),
            ("spec.moisture_content", "between", {"value": [5, 9.5], "unit": PCT_UNIT}),
        ]
        bad = [
            ("spec.grade", "equals", {"value": "A"}),
            ("spec.product_form", "lte", {"value": "WHOLE"}),
            ("spec.product_form", "in", {"value": []}),
            ("spec.product_form", "in", {"value": "WHOLE"}),
            ("spec.moisture_content", "lte", {"value": 10}),
            ("spec.moisture_content", "lte", {"value": 10.05, "unit": PCT_UNIT}),
            ("spec.moisture_content", "between", {"value": [9, 5], "unit": PCT_UNIT}),
            ("spec.moisture_content", "between", {"value": [9], "unit": PCT_UNIT}),
        ]
        for args in good:
            with self.subTest(args=args):
                self.assertEqual(errors(*args), {})
        for args in bad:
            with self.subTest(args=args):
                self.assertIn("mandatory_criteria", errors(*args))

    def test_sign_in_is_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(
            self.client.get("/api/v1/dictionary-attributes/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
