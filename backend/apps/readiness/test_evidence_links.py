"""
Readiness evidence is linked to the registry record by ID (NEW-36, BNCS APR-18).

A reference is valid only when the evidence ID, criterion, subject type and subject ID all
match. The document name is a label. All records are synthetic.
"""

import uuid
from unittest import skipUnless

from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.models import RestrictedError
from django.test import TransactionTestCase
from rest_framework import status

from apps.audit.models import AuditEvent
from apps.readiness.models import AssessmentEvidence, WorkflowState
from apps.readiness.test_api import ASSESSMENTS, EVIDENCE, ReadinessApiBase
from apps.registry.models import EvidenceItem, Product, Supplier

LABEL = "Synthetic test report"


class EvidenceLinkBase(ReadinessApiBase):
    def setUp(self):
        super().setUp()
        self.other_product = Product.objects.create(
            supplier=self.supplier,
            product_name="Synthetic product outside the assessment",
            product_category="AGRICULTURE_FOOD",
        )
        self.record = self.registry_evidence(product=self.product)
        self.assessment = self.make_assessment()
        self.client_api = self.client_as(self.analyst)

    def registry_evidence(self, **parent):
        return EvidenceItem.objects.create(
            document_type="TEST_REPORT",
            evidence_reference="SYN-REF",
            document_name=LABEL,
            **parent,
        )

    def attach(self, record=None, criterion="CR-13", **extra):
        return self.client_api.post(
            EVIDENCE,
            {
                "assessment": str(self.assessment.pk),
                "criterion_id": criterion,
                "evidence_item": str((record or self.record).pk),
                "document_name": LABEL,
                **extra,
            },
            format="json",
        )

    def refer(self, **reference):
        """Save the reference in the CR-13 answer, as the screen will."""
        answers = {**self.assessment.answers}
        answers["CR-13"] = {"response": "Test report available", **reference}
        response = self.client_api.patch(
            f"{ASSESSMENTS}{self.assessment.pk}/", {"answers": answers}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def submit(self):
        return self.client_api.post(
            f"{ASSESSMENTS}{self.assessment.pk}/submit/", {}, format="json"
        )

    def assert_submitted(self):
        response = self.submit()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)

    def assert_refused(self, text):
        response = self.submit()
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        reasons = response.json()["blocking_reasons"]
        self.assertEqual(len(reasons), 1, reasons)
        self.assertIn(text, reasons[0])
        self.assertIn("CR-13", reasons[0])
        self.assessment.refresh_from_db()
        self.assertEqual(self.assessment.workflow_state, WorkflowState.DRAFT)


class SubmissionGateTests(EvidenceLinkBase):
    def setUp(self):
        super().setUp()
        self.link = AssessmentEvidence.objects.get(pk=self.attach().json()["id"])
        self.refer(evidence_id=str(self.record.pk), evidence_reference=LABEL)

    def test_all_four_ids_match(self):
        self.assert_submitted()

    def test_supplier_evidence_is_accepted(self):
        record = self.registry_evidence(supplier=self.supplier)
        self.assertEqual(self.attach(record).status_code, status.HTTP_201_CREATED)
        self.refer(evidence_id=str(record.pk))
        self.assert_submitted()

    def test_renaming_the_document_changes_nothing(self):
        for url, pk in (
            (EVIDENCE, self.link.pk),
            ("/api/v1/evidence/", self.record.pk),
        ):
            response = self.client_api.patch(
                f"{url}{pk}/", {"document_name": "Renamed document"}, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assert_submitted()

    def test_different_evidence_id_with_the_same_name_is_refused(self):
        same_name = self.registry_evidence(product=self.product)
        self.refer(evidence_id=str(same_name.pk), evidence_reference=LABEL)
        self.assert_refused("is not linked")

    def test_different_criterion_is_refused(self):
        AssessmentEvidence.objects.filter(pk=self.link.pk).update(criterion_id="CR-12")
        self.assert_refused("is not linked")

    def test_different_subject_id_is_refused(self):
        """The registry record was moved to another product after it was linked."""
        response = self.client_api.patch(
            f"/api/v1/evidence/{self.record.pk}/",
            {"subject_type": "product", "subject_id": str(self.other_product.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assert_refused("no longer about")

    def test_different_subject_type_is_refused_until_linked_again(self):
        """Moved to the assessment's own supplier: allowed, but the user must link it again."""
        response = self.client_api.patch(
            f"/api/v1/evidence/{self.record.pk}/",
            {"subject_type": "supplier", "subject_id": str(self.supplier.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
        self.assert_refused("no longer about")

        response = self.client_api.patch(
            f"{EVIDENCE}{self.link.pk}/",
            {"evidence_item": str(self.record.pk)},
            format="json",
        )
        self.assertEqual(response.json()["subject_type"], "supplier")
        self.assert_submitted()

    def test_product_removed_from_the_assessment_is_refused(self):
        self.assessment.linked_products.set([self.other_product])
        self.assert_refused("no longer about")

    def test_evidence_linked_to_another_assessment_is_refused(self):
        self.link.assessment = self.make_assessment()
        self.link.save()
        self.assert_refused("is not linked")

    def test_a_name_without_an_id_is_refused(self):
        """Covers answers and evidence rows saved before NEW-36."""
        AssessmentEvidence.objects.create(
            assessment=self.assessment, criterion_id="CR-13", document_name=LABEL
        )
        self.refer(evidence_reference=LABEL)
        self.assert_refused("Select the evidence record")

    def test_an_invalid_id_is_refused(self):
        for value in ("not-an-id", str(uuid.uuid4()), str(self.link.pk), 7, ["x"]):
            with self.subTest(value=value):
                self.refer(evidence_id=value)
                self.assert_refused("is not linked")

    def test_an_answer_without_evidence_is_accepted(self):
        self.refer(evidence_id=None, evidence_reference="none")
        self.assert_submitted()


class LinkApiTests(EvidenceLinkBase):
    def test_subject_is_copied_from_the_registry_and_cannot_be_chosen(self):
        response = self.attach(subject_type="supplier", subject_id=str(uuid.uuid4()))
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        self.assertEqual(response.json()["evidence_item"], str(self.record.pk))
        self.assertEqual(response.json()["subject_type"], "product")
        self.assertEqual(response.json()["subject_id"], str(self.product.pk))

    def test_evidence_about_something_else_is_refused(self):
        other_supplier = Supplier.objects.create(legal_name="Synthetic Other Supplier")
        for parent in ({"product": self.other_product}, {"supplier": other_supplier}):
            with self.subTest(parent=parent):
                response = self.attach(self.registry_evidence(**parent))
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("evidence_item", response.json()["field_errors"])
        self.assertFalse(self.assessment.evidence_items.exists())

    def test_the_same_link_twice_is_refused(self):
        self.assertEqual(self.attach().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.attach().status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            self.attach(criterion="CR-12").status_code, status.HTTP_201_CREATED
        )

    def test_evidence_without_a_registry_record_can_still_be_added(self):
        for _ in range(2):
            response = self.client_api.post(
                EVIDENCE,
                {
                    "assessment": str(self.assessment.pk),
                    "criterion_id": "CR-13",
                    "document_name": LABEL,
                },
                format="json",
            )
            self.assertEqual(
                response.status_code, status.HTTP_201_CREATED, response.content
            )
            self.assertIsNone(response.json()["evidence_item"])

    def test_linking_and_unlinking_are_audited(self):
        link = AssessmentEvidence.objects.create(
            assessment=self.assessment, criterion_id="CR-13", document_name=LABEL
        )
        for value in (str(self.record.pk), None):
            response = self.client_api.patch(
                f"{EVIDENCE}{link.pk}/", {"evidence_item": value}, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.content)
            event = AuditEvent.objects.filter(object_id=str(link.pk)).latest(
                "timestamp"
            )
            self.assertIn("evidence_item", event.changes)
            self.assertIn("subject_id", event.changes)
        self.assertEqual(response.json()["subject_type"], "")

    def test_moving_a_link_to_an_unrelated_assessment_is_refused(self):
        link_id = self.attach().json()["id"]
        other = self.make_assessment()
        other.linked_products.set([self.other_product])
        response = self.client_api.patch(
            f"{EVIDENCE}{link_id}/", {"assessment": str(other.pk)}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class DatabaseRuleTests(EvidenceLinkBase):
    def test_a_partly_filled_link_is_refused(self):
        for values in (
            {"evidence_item": self.record},
            {"subject_type": "product", "subject_id": self.product.pk},
            {"evidence_item": self.record, "subject_type": "product"},
            {
                "evidence_item": self.record,
                "subject_type": "x",
                "subject_id": self.product.pk,
            },
        ):
            with (
                self.subTest(values=values),
                self.assertRaises(IntegrityError),
                transaction.atomic(),
            ):
                self.make_evidence(self.assessment, **values)

    def test_linked_evidence_cannot_be_deleted_on_its_own(self):
        self.attach()
        with self.assertRaises(RestrictedError):
            self.record.delete()
        with self.assertRaises(RestrictedError):
            self.product.delete()

    def test_deleting_the_supplier_still_removes_everything_below_it(self):
        self.attach()
        self.supplier.delete()
        self.assertFalse(AssessmentEvidence.objects.exists())
        self.assertFalse(EvidenceItem.objects.exists())


@skipUnless(connection.vendor == "postgresql", "The application and CI use PostgreSQL.")
class MigrationTests(TransactionTestCase):
    """Rows made before NEW-36 are kept as they were and are not linked by name."""

    def setUp(self):
        self.addCleanup(self.migrate, None)

    def migrate(self, name):
        executor = MigrationExecutor(connection)
        targets = [
            ("readiness", name) if name and app == "readiness" else (app, leaf)
            for app, leaf in executor.loader.graph.leaf_nodes()
        ]
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def test_existing_rows_are_kept_and_stay_unlinked(self):
        old = self.migrate("0001_initial")
        supplier = old.get_model("registry", "Supplier").objects.create(
            legal_name="Synthetic"
        )
        old.get_model("registry", "EvidenceItem").objects.create(
            supplier=supplier,
            subject_type="supplier",
            subject_id=supplier.pk,
            document_type="TEST_REPORT",
            evidence_reference="SYN-REF",
            document_name=LABEL,
        )
        assessment = old.get_model("readiness", "ReadinessAssessment").objects.create(
            supplier=supplier
        )
        before = old.get_model("readiness", "AssessmentEvidence").objects.create(
            assessment=assessment, criterion_id="CR-13", document_name=LABEL
        )

        new = self.migrate("0002_evidence_link_by_id")
        after = new.get_model("readiness", "AssessmentEvidence").objects.get(
            pk=before.pk
        )
        self.assertEqual(
            (after.document_name, after.updated_at), (LABEL, before.updated_at)
        )
        self.assertEqual(
            (after.evidence_item_id, after.subject_type, after.subject_id),
            (None, "", None),
        )

        self.migrate("0001_initial")
        self.assertTrue(
            old.get_model("readiness", "AssessmentEvidence")
            .objects.filter(pk=before.pk)
            .exists()
        )
