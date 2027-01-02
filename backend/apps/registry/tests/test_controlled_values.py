"""NEW-04 and ISSUE-030: approved codes are stored, older values are kept and flagged."""

import unittest
from typing import ClassVar

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.demand.models import BuyerRequirement
from apps.registry.controlled_values import (
    APPROVED_UNITS,
    UNIT_SPELLINGS,
    ProductCategoryCode,
    normalise_lead_time_unit,
    normalise_unit,
)
from apps.registry.models import Product, Supplier

try:
    from ai_matching.core.constants import CANONICAL_QUANTITY_UNITS
    from ai_matching.services import preprocessing

    ENGINE_AVAILABLE = True
except ImportError:  # pragma: no cover - depends on the environment
    ENGINE_AVAILABLE = False


class NormalisationTests(SimpleTestCase):
    def test_spellings_of_approved_units_are_normalised(self):
        for value, code in {
            "MT": "METRIC_TONNE",
            "tonnes": "METRIC_TONNE",
            "metric tonnes": "METRIC_TONNE",
            "kg": "KILOGRAM",
            "PIECES": "PIECE",
            "METRIC_TONNE": "METRIC_TONNE",
        }.items():
            with self.subTest(value=value):
                self.assertEqual(normalise_unit(value), code)

    def test_other_values_are_never_converted(self):
        for value in ("BOXES", "CONTAINERS", "quintal", "MT per month", "", None, 5):
            with self.subTest(value=value):
                self.assertEqual(normalise_unit(value), value)
        for value in ("weeks", "MONTHS", "", None):
            with self.subTest(value=value):
                self.assertEqual(normalise_lead_time_unit(value), value)
        self.assertEqual(normalise_lead_time_unit("days"), "DAYS")


@unittest.skipUnless(ENGINE_AVAILABLE, "matching engine dependencies not installed")
class EngineAgreementTests(SimpleTestCase):
    def test_units_match_the_engine(self):
        self.assertEqual(APPROVED_UNITS, CANONICAL_QUANTITY_UNITS)
        self.assertEqual(UNIT_SPELLINGS, preprocessing.QUANTITY_UNIT_ALIASES)

    def test_engine_recognises_every_category_code_as_a_different_category(self):
        codes = {
            value: preprocessing.normalise_category(value).code
            for value in ProductCategoryCode.values
        }
        self.assertNotIn(None, codes.values())
        self.assertEqual(len(set(codes.values())), 5)
        self.assertEqual(codes["AGRICULTURE_FOOD"], "AGRICULTURE_FOOD")


class ApiTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            email="nv04_analyst@example.com",
            password="synthetic-test-only",
            role=Role.COMMERCIAL_ANALYST,
        )
        self.client = APIClient()
        self.client.force_authenticate(user)
        self.supplier = Supplier.objects.create(
            legal_name="Synthetic Spice Supplier", created_by=user
        )

    def create_product(self, **values):
        response = self.client.post(
            "/api/v1/products/",
            {
                "supplier": str(self.supplier.pk),
                "product_name": "Synthetic cumin",
                "product_category": "AGRICULTURE_FOOD",
                "product_type_code": "CUMIN_SEEDS",
                **values,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.json())
        return response.json()

    def create_requirement(self, **values):
        response = self.client.post(
            "/api/v1/requirements/",
            {
                "buyer_organisation_name": "Synthetic Buyer",
                "product_category": "AGRICULTURE_FOOD",
                "product_type_code": "CUMIN_SEEDS",
                **values,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.json())
        return response.json()

    def test_product_without_origin_is_stored_and_returned_as_unknown(self):
        product = self.create_product()
        self.assertEqual(product["origin"], "")
        self.assertEqual(Product.objects.get(pk=product["id"]).origin, "")
        self.assertEqual(product["legacy_fields"], [])

    def test_product_with_approved_values_is_not_flagged(self):
        product = self.create_product(
            origin="IN",
            moq_value="1",
            moq_unit="MT",
            price_unit="kg",
            lead_time_value=15,
            lead_time_unit="DAYS",
        )
        self.assertEqual(product["moq_unit"], "METRIC_TONNE")
        self.assertEqual(product["price_unit"], "KILOGRAM")
        self.assertEqual(product["legacy_fields"], [])

    def test_product_older_values_are_kept_and_flagged(self):
        older = {
            "product_category": "Agriculture & Food",
            "origin": "India",
            "moq_unit": "BOXES",
            "capacity_unit": "CONTAINERS",
            "lead_time_unit": "WEEKS",
        }
        product = self.create_product(**older)
        for field, value in older.items():
            with self.subTest(field=field):
                self.assertEqual(product[field], value)
        self.assertCountEqual(product["legacy_fields"], older)

    def test_correcting_a_flagged_value_clears_the_flag(self):
        product = self.create_product(origin="India")
        response = self.client.patch(
            f"/api/v1/products/{product['id']}/",
            {"origin": "IN", "version": product["version"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json()["legacy_fields"], [])

    def test_requirement_with_approved_values_is_not_flagged(self):
        requirement = self.create_requirement(target_market="CN", quantity_unit="kg")
        self.assertEqual(requirement["quantity_unit"], "KILOGRAM")
        self.assertEqual(requirement["required_lead_time_unit"], "DAYS")
        self.assertEqual(requirement["legacy_fields"], [])

    def test_requirement_default_market_is_flagged(self):
        requirement = self.create_requirement()
        self.assertEqual(requirement["target_market"], "China")
        self.assertEqual(requirement["legacy_fields"], ["target_market"])

    def test_requirement_units_are_normalised_and_older_values_flagged(self):
        requirement = self.create_requirement(
            product_category="Agriculture and Food",
            target_market="China",
            quantity_unit="tonnes",
            required_lead_time_unit="weeks",
        )
        self.assertEqual(requirement["quantity_unit"], "METRIC_TONNE")
        self.assertEqual(requirement["product_category"], "Agriculture and Food")
        self.assertEqual(requirement["target_market"], "China")
        self.assertEqual(requirement["required_lead_time_unit"], "weeks")
        self.assertCountEqual(
            requirement["legacy_fields"],
            ["product_category", "target_market", "required_lead_time_unit"],
        )

    def test_requirement_accepts_only_known_categories(self):
        for code in ProductCategoryCode.values:
            with self.subTest(code=code):
                self.create_requirement(product_category=code)
        response = self.client.post(
            "/api/v1/requirements/",
            {
                "buyer_organisation_name": "Synthetic Buyer",
                "product_category": "Spaceships",
                "product_type_code": "CUMIN_SEEDS",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(BuyerRequirement.objects.count(), 5)


class ControlledValuesMigrationTests(TransactionTestCase):
    before: ClassVar[list] = [
        ("registry", "0004_evidence_subject_and_product_type_code"),
        ("demand", "0003_buyerrequirement_product_type_code"),
    ]
    after: ClassVar[list] = [
        ("registry", "0005_controlled_values"),
        ("demand", "0004_controlled_values"),
    ]

    def setUp(self):
        executor = MigrationExecutor(connection)
        self.latest = executor.loader.graph.leaf_nodes()
        executor.migrate(self.before)

    def tearDown(self):
        MigrationExecutor(connection).migrate(self.latest)
        super().tearDown()

    def test_existing_rows_keep_every_value_except_unit_spelling(self):
        old = MigrationExecutor(connection).loader.project_state(self.before).apps
        supplier = old.get_model("registry", "Supplier").objects.create(
            legal_name="Old"
        )
        product = old.get_model("registry", "Product").objects.create(
            supplier=supplier,
            product_name="Old product",
            product_category="spices",
            moq_unit="MT",
            capacity_unit="BOXES",
            price_unit="per bag",
            lead_time_unit="WEEKS",
        )
        requirement = old.get_model("demand", "BuyerRequirement").objects.create(
            buyer_organisation_name="Old buyer",
            product_category="Textiles",
            quantity_unit="metric tonnes",
        )
        weeks = old.get_model("demand", "BuyerRequirement").objects.create(
            buyer_organisation_name="Old buyer 2",
            product_category="Textiles",
            quantity_unit="CONTAINERS",
            required_lead_time_unit="weeks",
        )

        MigrationExecutor(connection).migrate(self.after)
        new = MigrationExecutor(connection).loader.project_state(self.after).apps
        product_model = new.get_model("registry", "Product")
        requirement_model = new.get_model("demand", "BuyerRequirement")

        product = product_model.objects.get(pk=product.pk)
        self.assertEqual(product.moq_unit, "METRIC_TONNE")
        self.assertEqual(product.capacity_unit, "BOXES")
        self.assertEqual(product.price_unit, "per bag")
        self.assertEqual(product.lead_time_unit, "WEEKS")
        self.assertEqual(product.origin, "India")
        self.assertEqual(product.product_category, "spices")
        self.assertEqual(product.version, 1)

        requirement = requirement_model.objects.get(pk=requirement.pk)
        self.assertEqual(requirement.quantity_unit, "METRIC_TONNE")
        self.assertEqual(requirement.required_lead_time_unit, "DAYS")
        self.assertEqual(requirement.target_market, "China")
        self.assertEqual(requirement.product_category, "Textiles")
        weeks = requirement_model.objects.get(pk=weeks.pk)
        self.assertEqual(weeks.quantity_unit, "CONTAINERS")
        self.assertEqual(weeks.required_lead_time_unit, "weeks")
