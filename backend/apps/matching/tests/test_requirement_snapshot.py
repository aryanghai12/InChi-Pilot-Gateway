"""
Each new match run links to the stored copy of the requirement version it used
(ISSUE-008, ISSUE-042; Aryan's review of PR #174).

The link is MatchRun.requirement_snapshot -> demand.BuyerRequirementVersion. It is set by
DjangoMatchRunPersister.save_run in the same transaction as the run, its results and its audit
event, for completed and failed runs alike. The matching contract is unchanged: the engine still
receives only requirement_version.

Runs go through the real API (POST /api/v1/matching/runs/) with the rules-engine stub from
test_api.py. All users and records are synthetic.
"""

from datetime import date
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone
from rest_framework import status

from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirementVersion
from apps.matching.exceptions.matching_exceptions import MatchingEngineConnectionError
from apps.matching.models import MatchResult, MatchRun
from apps.matching.schemas.matching_request import CONTRACT_VERSION, RULES_VERSION
from apps.matching.services.persister import DjangoMatchRunPersister
from apps.matching.services.result_handler import MatchResultRecord, MatchRunRecord
from apps.matching.tests.test_api import RUNS, MatchRunApiBase, _RulesEngineStub
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import (
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductVersion,
    Supplier,
    SupplierStatus,
    SupplierVersion,
)


class RequirementSnapshotLinkTests(MatchRunApiBase):
    def record_version(self, requirement=None):
        """Store the requirement's current version, as the demand create/edit/status paths do."""
        return BuyerRequirementVersion.record(requirement or self.requirement)

    def run_from(self, response):
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        return MatchRun.objects.get(pk=response.json()["id"])

    def test_completed_run_links_to_the_version_it_used(self):
        version = self.record_version()

        run = self.run_from(self.start())

        self.assertEqual(run.status, MatchRun.Status.COMPLETED)
        self.assertEqual(run.requirement_snapshot, version)
        self.assertEqual(run.requirement_snapshot.version, run.requirement_version)
        self.assertEqual(
            run.requirement_snapshot.content["product_type_code"], "CUMIN_SEEDS"
        )

    def test_failed_run_links_to_the_version_it_used(self):
        """D-26: a failed run keeps its input version, so it is linked too."""
        version = self.record_version()
        self.engine = _RulesEngineStub(error=MatchingEngineConnectionError("synthetic"))

        run = self.run_from(self.start())

        self.assertEqual(run.status, MatchRun.Status.FAILED)
        self.assertFalse(run.results.exists())
        self.assertEqual(run.requirement_snapshot, version)

    def test_run_without_a_recorded_version_is_stored_with_an_empty_link(self):
        """Data from before version history: the run is still stored; nothing is guessed."""
        self.assertFalse(BuyerRequirementVersion.objects.exists())

        run = self.run_from(self.start())

        self.assertEqual(run.status, MatchRun.Status.COMPLETED)
        self.assertIsNone(run.requirement_snapshot)

    def test_a_different_version_number_is_never_linked(self):
        """Only the row with the run's own version number is used, never the latest one."""
        older = self.record_version()
        self.requirement.product_specifications = "Cumin seeds; whole; sortexed"
        self.requirement.version += 1
        self.requirement.save()  # a newer version that was never recorded

        run = self.run_from(self.start())

        self.assertEqual(run.requirement_version, older.version + 1)
        self.assertIsNone(run.requirement_snapshot)

    def test_each_run_keeps_its_own_version_after_an_edit(self):
        first_version = self.record_version()
        first_run = self.run_from(self.start())

        self.requirement.refresh_from_db()
        self.requirement.product_specifications = "Cumin seeds; whole; sortexed"
        self.requirement.version += 1
        self.requirement.save()
        second_version = self.record_version()
        second_run = self.run_from(self.start())

        first_run.refresh_from_db()
        self.assertEqual(first_run.requirement_snapshot, first_version)
        self.assertEqual(second_run.requirement_snapshot, second_version)
        self.assertEqual(
            first_run.requirement_snapshot.content["product_specifications"],
            "Cumin seeds; whole; machine cleaned",
        )
        self.assertEqual(
            second_run.requirement_snapshot.content["product_specifications"],
            "Cumin seeds; whole; sortexed",
        )

    def test_retry_links_the_new_run_and_leaves_the_failed_run_unchanged(self):
        version = self.record_version()
        self.engine = _RulesEngineStub(error=MatchingEngineConnectionError("synthetic"))
        failed = self.run_from(self.start())

        self.engine = _RulesEngineStub()
        retried = self.run_from(self.retry(failed.pk))

        failed.refresh_from_db()
        self.assertEqual(failed.status, MatchRun.Status.FAILED)
        self.assertEqual(failed.requirement_snapshot, version)
        self.assertEqual(retried.status, MatchRun.Status.COMPLETED)
        self.assertNotEqual(retried.pk, failed.pk)
        self.assertEqual(retried.requirement_snapshot, version)

    def test_audit_failure_stores_neither_the_run_nor_its_link(self):
        """The run, its link and its audit event are written together or not at all."""
        version = self.record_version()

        with patch(
            "apps.matching.services.result_handler.record_event",
            side_effect=RuntimeError("audit down"),
        ):
            response = self.start()

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertNotIn("audit down", response.content.decode())
        self.assertFalse(MatchRun.objects.exists())
        self.assertFalse(self.run_events().exists())
        self.assertFalse(AuditEvent.objects.filter(action="match_run").exists())
        self.assertTrue(BuyerRequirementVersion.objects.filter(pk=version.pk).exists())


class ResultSnapshotAndValidationTests(MatchRunApiBase):
    """NEW-50 / APR-46: persister stores contract_version, snapshots, and validates results."""

    def _record_all_versions(self):
        with transaction.atomic():
            req_v = BuyerRequirementVersion.record(self.requirement)
            sup_v = SupplierVersion.record(self.product.supplier)
            prod_v = ProductVersion.record(self.product)
        return req_v, sup_v, prod_v

    def test_completed_run_persists_contract_version_and_immutable_snapshots(self):
        _, sup_v, prod_v = self._record_all_versions()
        supplier = self.product.supplier
        evidence = EvidenceItem.objects.create(
            subject_type=EvidenceSubjectType.PRODUCT,
            subject_id=self.product.pk,
            document_type="LAB_REPORT",
            evidence_reference="LAB-REF-001",
            presence_status="provided",
            review_status="THIRD_PARTY_REPORT_SOURCE_CHECKED",
            test_date=date(2026, 12, 1),
            lot_number="LOT-2026-01",
        )

        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        run = MatchRun.objects.get(pk=response.json()["id"])
        self.assertEqual(run.contract_version, CONTRACT_VERSION)
        self.assertEqual(run.dictionary_version, "")

        result = run.results.get(candidate_id=str(self.product.pk))
        self.assertEqual(result.supplier_snapshot, sup_v)
        self.assertEqual(result.product_snapshot, prod_v)
        self.assertEqual(len(result.evidence_snapshot), 1)
        self.assertEqual(result.evidence_snapshot[0]["lot_number"], "LOT-2026-01")
        self.assertEqual(result.evidence_snapshot[0]["test_date"], "2026-12-01")

        # Mutate live records afterward; stored snapshots must remain untouched.
        supplier.legal_name = "Changed Supplier Name"
        supplier.version += 1
        supplier.save()
        self.product.product_name = "Changed Product Name"
        self.product.version += 1
        self.product.save()
        evidence.lot_number = "LOT-CHANGED"
        evidence.save()

        result.refresh_from_db()
        self.assertNotEqual(
            result.supplier_snapshot.content["legal_name"], "Changed Supplier Name"
        )
        self.assertNotEqual(
            result.product_snapshot.content["product_name"], "Changed Product Name"
        )
        self.assertEqual(result.evidence_snapshot[0]["lot_number"], "LOT-2026-01")

    def test_failed_run_persists_contract_version(self):
        self._record_all_versions()
        self.engine = _RulesEngineStub(error=MatchingEngineConnectionError("synthetic"))
        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        run = MatchRun.objects.get(pk=response.json()["id"])
        self.assertEqual(run.status, MatchRun.Status.FAILED)
        self.assertEqual(run.contract_version, CONTRACT_VERSION)
        self.assertEqual(run.dictionary_version, "")
        self.assertEqual(run.results.count(), 0)

    def test_direct_persister_call_populates_snapshots_and_fallback_evidence(self):
        req_v, sup_v, prod_v = self._record_all_versions()
        supplier = self.product.supplier
        EvidenceItem.objects.create(
            subject_type=EvidenceSubjectType.PRODUCT,
            subject_id=self.product.pk,
            document_type="CERTIFICATE",
            evidence_reference="CERT-01",
            presence_status="provided",
            review_status="AUTHENTICITY_CHECKED",
            lot_number="LOT-SEED-1",
        )
        now = timezone.now()
        record = MatchRunRecord(
            status="completed",
            engine="deterministic_rules",
            rules_version=RULES_VERSION,
            evaluation_date=date(2026, 12, 30),
            requirement_id=str(self.requirement.pk),
            requirement_version=self.requirement.version,
            actor_id=None,
            correlation_id="corr-direct-1",
            started_at=now,
            finished_at=now,
            candidates_submitted=1,
            candidates_eligible=0,
            candidates_information_required=1,
            candidates_not_eligible=0,
            input_versions=(),
            results=(
                MatchResultRecord(
                    candidate_id=str(self.product.pk),
                    supplier_id=str(supplier.pk),
                    supplier_version=supplier.version,
                    product_version=self.product.version,
                    assessment_id=None,
                    assessment_version=None,
                    readiness_outcome=None,
                    eligibility_result="INFORMATION_REQUIRED",
                    mandatory_findings=(),
                    preferences_evaluated=False,
                    preference_findings=(),
                    preferences_met=0,
                    preferences_total=0,
                    explanation=(),
                    warnings=(),
                ),
            ),
        )

        run = DjangoMatchRunPersister().save_run(record)
        self.assertEqual(run.requirement_snapshot, req_v)
        self.assertEqual(run.contract_version, CONTRACT_VERSION)
        self.assertEqual(run.dictionary_version, "")
        result = run.results.get()
        self.assertEqual(result.supplier_snapshot, sup_v)
        self.assertEqual(result.product_snapshot, prod_v)
        self.assertEqual(len(result.evidence_snapshot), 1)
        self.assertEqual(result.evidence_snapshot[0]["lot_number"], "LOT-SEED-1")

    def test_persister_enforces_match_result_snapshot_consistency_checks(self):
        self._record_all_versions()
        supplier = self.product.supplier
        other_supplier = Supplier.objects.create(
            legal_name="Other Supplier",
            country_of_registration="IN",
            supplier_type="manufacturer",
            record_status=SupplierStatus.COMPLETE,
            version=1,
        )
        with transaction.atomic():
            other_sup_v = SupplierVersion.record(other_supplier)

        now = timezone.now()
        record = MatchRunRecord(
            status="completed",
            engine="deterministic_rules",
            rules_version=RULES_VERSION,
            evaluation_date=date(2026, 12, 30),
            requirement_id=str(self.requirement.pk),
            requirement_version=self.requirement.version,
            actor_id=None,
            correlation_id="corr-mismatch-1",
            started_at=now,
            finished_at=now,
            candidates_submitted=1,
            candidates_eligible=0,
            candidates_information_required=1,
            candidates_not_eligible=0,
            input_versions=(),
            results=(
                MatchResultRecord(
                    candidate_id=str(self.product.pk),
                    supplier_id=str(supplier.pk),
                    supplier_version=supplier.version,
                    product_version=self.product.version,
                    assessment_id=None,
                    assessment_version=None,
                    readiness_outcome=None,
                    eligibility_result="INFORMATION_REQUIRED",
                    mandatory_findings=(),
                    preferences_evaluated=False,
                    preference_findings=(),
                    preferences_met=0,
                    preferences_total=0,
                    explanation=(),
                    warnings=(),
                ),
            ),
        )

        with (
            patch(
                "apps.matching.services.persister._supplier_snapshots_for",
                return_value={(str(supplier.pk), supplier.version): other_sup_v},
            ),
            self.assertRaises(ValidationError) as ctx,
        ):
            DjangoMatchRunPersister().save_run(record)
        self.assertEqual(ctx.exception.code, "supplier_snapshot_mismatch")
        self.assertFalse(MatchRun.objects.exists())
        self.assertFalse(MatchResult.objects.exists())

    def test_saved_match_run_records_dictionary_version_only_when_switch_is_on(self):
        """NEW-54: saved MatchRun.dictionary_version is '' when off and 'v0.9.2' when on."""
        from apps.matching.tests.test_confirmed_failure_flow import (
            ENGINE_AVAILABLE,
            REQUIRE_ENGINE_TESTS,
            _InProcessRulesEngine,
        )

        if not (ENGINE_AVAILABLE or REQUIRE_ENGINE_TESTS):
            self.skipTest("FastAPI engine dependencies are not installed.")

        self._record_all_versions()
        self.engine = _InProcessRulesEngine()

        off_resp = self.start()
        self.assertEqual(
            off_resp.status_code, status.HTTP_201_CREATED, off_resp.content
        )
        off_run = MatchRun.objects.get(pk=off_resp.json()["id"])
        self.assertEqual(off_run.dictionary_version, "")

        with patch.dict("os.environ", {"MATCHING_DICTIONARY_ENABLED": "true"}):
            on_resp = self.start()
            self.assertEqual(
                on_resp.status_code, status.HTTP_201_CREATED, on_resp.content
            )
            on_run = MatchRun.objects.get(pk=on_resp.json()["id"])
            self.assertEqual(on_run.dictionary_version, "v0.9.2")

    def test_captured_empty_evidence_stays_empty(self):
        """Evidence added while the engine runs was not evaluated, so it is not in the result."""
        test = self

        class _EvidenceArrivesDuringRun(_RulesEngineStub):
            def match(self, request):
                EvidenceItem.objects.create(
                    subject_type=EvidenceSubjectType.PRODUCT,
                    subject_id=test.product.pk,
                    document_type="LAB_REPORT",
                    evidence_reference="LAB-LATE",
                )
                return super().match(request)

        self._record_all_versions()
        self.engine = _EvidenceArrivesDuringRun()
        response = self.start()

        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        self.assertTrue(EvidenceItem.objects.filter(product=self.product).exists())
        self.assertEqual(MatchResult.objects.get().evidence_snapshot, [])

    def test_version_never_recorded_is_stored_with_the_run(self):
        """Legacy ORM changes without a recorded version are backfilled once a run uses them."""
        client = self.client_as(self.analyst)
        url = f"/api/v1/products/{self.product.pk}/"
        Product.objects.filter(pk=self.product.pk).update(product_name="Edited before")
        self.product.refresh_from_db()
        self.assertFalse(ProductVersion.objects.exists())

        response = self.start()
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED, response.content
        )
        again = client.patch(url, {"product_name": "Edited after"}, format="json")
        self.assertEqual(again.status_code, status.HTTP_200_OK, again.content)

        result = MatchResult.objects.get()
        self.assertEqual(result.product_snapshot.version, result.product_version)
        self.assertEqual(
            result.product_snapshot.content["product_name"], "Edited before"
        )
        self.assertEqual(result.supplier_snapshot.version, result.supplier_version)

        # A second run after the edit links to the new version; the old link is unchanged.
        self.assertEqual(self.start().status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            list(
                self.product.versions.order_by("version").values_list(
                    "content__product_name", flat=True
                )
            ),
            ["Edited before", "Edited after"],
        )

    def test_unresolved_version_is_refused_and_nothing_is_stored(self):
        """The record changed during the run and its old content was never stored: 409, rollback."""
        cases = {"supplier": self.product.supplier, "product": self.product}
        for name, record in cases.items():
            with self.subTest(changed=name):

                class _RecordChangesDuringRun(_RulesEngineStub):
                    changed = record

                    def match(self, request):
                        model = type(self.changed)
                        model.objects.filter(pk=self.changed.pk).update(
                            version=models.F("version") + 1
                        )
                        return super().match(request)

                self.engine = _RecordChangesDuringRun()
                response = self.start()

                self.assertEqual(
                    response.status_code, status.HTTP_409_CONFLICT, response.content
                )
                self.assertEqual(response.json()["code"], "conflict")
                self.assertFalse(MatchRun.objects.exists())
                self.assertFalse(MatchResult.objects.exists())
                self.assertFalse(SupplierVersion.objects.exists())
                self.assertFalse(ProductVersion.objects.exists())
                self.assertFalse(self.run_events().exists())

    def test_result_without_a_version_is_refused(self):
        for field in ("supplier_version", "product_version"):
            with self.subTest(field=field):
                values = {"supplier_version": 1, "product_version": 1, field: None}
                now = timezone.now()
                record = MatchRunRecord(
                    status="completed",
                    engine="deterministic_rules",
                    rules_version=RULES_VERSION,
                    evaluation_date=date(2026, 12, 31),
                    requirement_id=str(self.requirement.pk),
                    requirement_version=self.requirement.version,
                    actor_id=None,
                    correlation_id="corr-no-version",
                    started_at=now,
                    finished_at=now,
                    candidates_submitted=1,
                    candidates_eligible=0,
                    candidates_information_required=1,
                    candidates_not_eligible=0,
                    input_versions=(),
                    results=(
                        MatchResultRecord(
                            candidate_id=str(self.product.pk),
                            supplier_id=str(self.product.supplier_id),
                            assessment_id=None,
                            assessment_version=None,
                            readiness_outcome=None,
                            eligibility_result="INFORMATION_REQUIRED",
                            mandatory_findings=(),
                            preferences_evaluated=False,
                            preference_findings=(),
                            preferences_met=0,
                            preferences_total=0,
                            explanation=(),
                            warnings=(),
                            **values,
                        ),
                    ),
                )
                with self.assertRaises(ValidationError):
                    DjangoMatchRunPersister().save_run(record)
                self.assertFalse(MatchRun.objects.exists())


class RegistryVersionAndSnapshotApiTests(MatchRunApiBase):
    """NEW-50 / APR-46: registry API records every version and match-run API exposes snapshots."""

    def test_supplier_and_product_api_writes_record_append_only_versions(self):
        client = self.client_as(self.analyst)

        created_sup = client.post(
            "/api/v1/suppliers/",
            {
                "legal_name": "Versioned Exports Ltd",
                "country_of_registration": "IN",
                "supplier_type": "manufacturer",
            },
            format="json",
        )
        self.assertEqual(
            created_sup.status_code, status.HTTP_201_CREATED, created_sup.json()
        )
        supplier_id = created_sup.json()["id"]

        edited_sup = client.patch(
            f"/api/v1/suppliers/{supplier_id}/",
            {"version": 1, "trade_name": "Versioned Trade"},
            format="json",
        )
        self.assertEqual(edited_sup.status_code, status.HTTP_200_OK, edited_sup.json())

        completed_sup = client.post(
            f"/api/v1/suppliers/{supplier_id}/complete/", {}, format="json"
        )
        self.assertEqual(
            completed_sup.status_code, status.HTTP_200_OK, completed_sup.json()
        )

        created_prod = client.post(
            "/api/v1/products/",
            {
                "supplier": supplier_id,
                "product_name": "Versioned Cumin",
                "product_category": "Agriculture and Food",
                "product_type_code": "CUMIN_SEEDS",
            },
            format="json",
        )
        self.assertEqual(
            created_prod.status_code, status.HTTP_201_CREATED, created_prod.json()
        )
        product_id = created_prod.json()["id"]

        edited_prod = client.patch(
            f"/api/v1/products/{product_id}/",
            {"version": 1, "product_name": "Updated Cumin"},
            format="json",
        )
        self.assertEqual(
            edited_prod.status_code, status.HTTP_200_OK, edited_prod.json()
        )

        archived_sup = client.post(
            f"/api/v1/suppliers/{supplier_id}/archive/", {}, format="json"
        )
        self.assertEqual(
            archived_sup.status_code, status.HTTP_200_OK, archived_sup.json()
        )

        supplier_versions = list(
            SupplierVersion.objects.filter(supplier_id=supplier_id)
            .order_by("version")
            .values_list("version", "content__record_status", "content__trade_name")
        )
        self.assertEqual(
            supplier_versions,
            [
                (1, "draft", ""),
                (2, "draft", "Versioned Trade"),
                (3, "complete", "Versioned Trade"),
                (4, "archived", "Versioned Trade"),
            ],
        )

        product_versions = list(
            ProductVersion.objects.filter(product_id=product_id)
            .order_by("version")
            .values_list("version", "content__product_name")
        )
        self.assertEqual(
            product_versions, [(1, "Versioned Cumin"), (2, "Updated Cumin")]
        )

    def test_run_api_returns_immutable_snapshots_and_versions_after_edits_and_archive(
        self,
    ):
        client = self.client_as(self.analyst)

        supplier_res = client.post(
            "/api/v1/suppliers/",
            {
                "legal_name": "Initial Spice Co",
                "country_of_registration": "IN",
                "supplier_type": "manufacturer",
            },
            format="json",
        ).json()
        supplier_id = supplier_res["id"]
        client.post(f"/api/v1/suppliers/{supplier_id}/complete/", {}, format="json")

        product_res = client.post(
            "/api/v1/products/",
            {
                "supplier": supplier_id,
                "product_name": "Initial Cumin Lot",
                "product_category": "Agriculture and Food",
                "product_type_code": "CUMIN_SEEDS",
            },
            format="json",
        ).json()
        product_id = product_res["id"]

        evidence_res = client.post(
            "/api/v1/evidence/",
            {
                "subject_type": "product",
                "subject_id": product_id,
                "document_type": "LAB_REPORT",
                "evidence_reference": "LAB-NEW50-1",
                "test_date": "2026-12-01",
                "lot_number": "LOT-ORIG",
            },
            format="json",
        )
        self.assertEqual(evidence_res.status_code, status.HTTP_201_CREATED)
        evidence_id = evidence_res.json()["id"]

        assessment = ReadinessAssessment.objects.create(
            supplier_id=supplier_id,
            created_by=self.analyst,
            workflow_state=WorkflowState.REVIEW_COMPLETE,
            readiness_outcome=ReadinessOutcome.READY_FOR_MATCHING,
        )
        assessment.linked_products.add(product_id)

        req_res = client.post(
            "/api/v1/requirements/",
            {
                "buyer_organisation_name": "Snapshot Buyer",
                "target_market": "CN",
                "product_category": "Agriculture and Food",
                "product_type_code": "CUMIN_SEEDS",
                "product_specifications": "Initial spec",
                "quantity_value": "10.00",
                "quantity_unit": "METRIC_TONNE",
                "delivery_location": "Shanghai",
            },
            format="json",
        )
        self.assertEqual(req_res.status_code, status.HTTP_201_CREATED)
        req_id = req_res.json()["id"]
        self.assertEqual(
            client.post(f"/api/v1/requirements/{req_id}/mark-ready/").status_code,
            status.HTTP_200_OK,
        )

        run_response = client.post(RUNS, {"requirement_id": req_id}, format="json")
        self.assertEqual(run_response.status_code, status.HTTP_201_CREATED)
        run_id = run_response.json()["id"]

        # Mutate every live input after the run.
        client.patch(
            f"/api/v1/suppliers/{supplier_id}/",
            {"version": 2, "legal_name": "Edited Spice Co"},
            format="json",
        )
        client.post(f"/api/v1/suppliers/{supplier_id}/archive/", {}, format="json")
        client.patch(
            f"/api/v1/products/{product_id}/",
            {"version": 1, "product_name": "Edited Cumin Product"},
            format="json",
        )
        client.patch(
            f"/api/v1/evidence/{evidence_id}/",
            {"lot_number": "LOT-MUTATED"},
            format="json",
        )
        client.patch(
            f"/api/v1/requirements/{req_id}/",
            {"version": 2, "product_specifications": "Updated spec"},
            format="json",
        )

        fetched = client.get(f"{RUNS}{run_id}/")
        self.assertEqual(fetched.status_code, status.HTTP_200_OK)
        body = fetched.json()
        self.assertEqual(body["contract_version"], CONTRACT_VERSION)
        self.assertEqual(body["dictionary_version"], "")
        self.assertEqual(body["requirement_snapshot"]["version"], 2)
        self.assertEqual(
            body["requirement_snapshot"]["content"]["product_specifications"],
            "Initial spec",
        )

        result = next(r for r in body["results"] if r["candidate_id"] == product_id)
        self.assertEqual(result["supplier_snapshot"]["version"], 2)
        self.assertEqual(
            result["supplier_snapshot"]["content"]["legal_name"], "Initial Spice Co"
        )
        self.assertEqual(result["product_snapshot"]["version"], 1)
        self.assertEqual(
            result["product_snapshot"]["content"]["product_name"], "Initial Cumin Lot"
        )
        self.assertEqual(len(result["evidence_snapshot"]), 1)
        self.assertEqual(result["evidence_snapshot"][0]["lot_number"], "LOT-ORIG")
        self.assertEqual(result["evidence_snapshot"][0]["test_date"], "2026-12-01")
