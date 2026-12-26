from typing import ClassVar

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class EvidenceSubjectMigrationTests(TransactionTestCase):
    migrate_from: ClassVar[list] = [
        ("registry", "0003_confirmedevidencefailure_and_more")
    ]
    migrate_to: ClassVar[list] = [
        ("registry", "0004_evidence_subject_and_product_type_code")
    ]

    def setUp(self):
        executor = MigrationExecutor(connection)
        self.migrate_targets = executor.loader.graph.leaf_nodes()
        executor.migrate(self.migrate_from)

        old_apps = executor.loader.project_state(self.migrate_from).apps
        Supplier = old_apps.get_model("registry", "Supplier")
        Product = old_apps.get_model("registry", "Product")
        EvidenceItem = old_apps.get_model("registry", "EvidenceItem")

        supplier = Supplier.objects.create(legal_name="Migration Test Supplier")
        product = Product.objects.create(
            supplier=supplier,
            product_name="Migration Test Product",
            product_category="agriculture_food",
        )
        self.supplier_evidence_id = EvidenceItem.objects.create(
            supplier=supplier,
            document_type="CERTIFICATE",
            evidence_reference="MIGRATION-SUPPLIER-EVIDENCE",
        ).pk
        self.product_evidence_id = EvidenceItem.objects.create(
            product=product,
            document_type="CERTIFICATE",
            evidence_reference="MIGRATION-PRODUCT-EVIDENCE",
        ).pk
        self.supplier_id = supplier.pk
        self.product_id = product.pk

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)

    def test_existing_evidence_subjects_are_backfilled_without_data_loss(self):
        executor = MigrationExecutor(connection)
        new_apps = executor.loader.project_state(self.migrate_to).apps
        EvidenceItem = new_apps.get_model("registry", "EvidenceItem")
        supplier_evidence = EvidenceItem.objects.get(pk=self.supplier_evidence_id)
        product_evidence = EvidenceItem.objects.get(pk=self.product_evidence_id)
        self.assertEqual(supplier_evidence.subject_type, "supplier")
        self.assertEqual(supplier_evidence.subject_id, self.supplier_id)
        self.assertEqual(supplier_evidence.supplier_id, self.supplier_id)
        self.assertEqual(
            supplier_evidence.evidence_reference, "MIGRATION-SUPPLIER-EVIDENCE"
        )
        self.assertEqual(product_evidence.subject_type, "product")
        self.assertEqual(product_evidence.subject_id, self.product_id)
        self.assertEqual(product_evidence.product_id, self.product_id)
        self.assertEqual(
            product_evidence.evidence_reference, "MIGRATION-PRODUCT-EVIDENCE"
        )

    def tearDown(self):
        MigrationExecutor(connection).migrate(self.migrate_targets)
        super().tearDown()
