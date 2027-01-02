import os
import uuid
from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.audit.services import record_event
from apps.demand.models import (
    BuyerRequirement,
    BuyerRequirementVersion,
    RequirementStatus,
)
from apps.matching.models import MatchResult, MatchRun
from apps.matching.services.persister import DjangoMatchRunPersister
from apps.matching.services.result_handler import MatchResultRecord, MatchRunRecord
from apps.matching.services.supplier_selector import SUPPLIER_STATUS_MAPPING_VERSION
from apps.readiness.models import (
    AssessmentEvidence,
    EvidenceCondition,
    ReadinessAssessment,
    ReadinessOutcome,
    WorkflowState,
)
from apps.registry.controlled_values import ProductCategoryCode
from apps.registry.models import (
    CapacityPeriod,
    EvidenceItem,
    EvidenceSubjectType,
    Product,
    ProductStatus,
    ProductTypeCode,
    ProductVersion,
    Supplier,
    SupplierStatus,
    SupplierType,
    SupplierVersion,
)

SYNTHETIC_ENGINE = "issue_029_synthetic_fixture"
SYNTHETIC_RULES_VERSION = "issue-029-fixture-v1"
LEGACY_PHASE_TWO_PRODUCT_ID = "20000000-0000-4000-8000-000000000007"
LEGACY_PHASE_TWO_ASSESSMENT_ID = "40000000-0000-4000-8000-000000000006"

SUPPLIERS = (
    ("10000000-0000-4000-8000-000000000001", "Demo Cumin and Spice Exports"),
    ("10000000-0000-4000-8000-000000000002", "Demo Pepper Cooperative"),
    ("10000000-0000-4000-8000-000000000003", "Demo Spice Producers"),
)


def _sequence_uuid(base, offset):
    return str(uuid.UUID(int=uuid.UUID(base).int + offset))


PRODUCTS = (
    {
        "id": "20000000-0000-4000-8000-000000000001",
        "supplier_id": SUPPLIERS[0][0],
        "name": "Cumin seeds",
        "product_type_code": ProductTypeCode.CUMIN_SEEDS,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "800",
        "price_max": "1000",
    },
    {
        "id": "20000000-0000-4000-8000-000000000002",
        "supplier_id": SUPPLIERS[0][0],
        "name": "Black pepper",
        "product_type_code": ProductTypeCode.BLACK_PEPPER,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "800",
        "price_max": "1000",
    },
    {
        "id": "20000000-0000-4000-8000-000000000003",
        "supplier_id": SUPPLIERS[1][0],
        "name": "Cumin seeds",
        "product_type_code": ProductTypeCode.CUMIN_SEEDS,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "900",
        "price_max": "1100",
    },
    {
        "id": "20000000-0000-4000-8000-000000000004",
        "supplier_id": SUPPLIERS[1][0],
        "name": "Black pepper",
        "product_type_code": ProductTypeCode.BLACK_PEPPER,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "900",
        "price_max": "1150",
    },
    {
        "id": "20000000-0000-4000-8000-000000000005",
        "supplier_id": SUPPLIERS[2][0],
        "name": "Cumin seeds",
        "product_type_code": ProductTypeCode.CUMIN_SEEDS,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "1500",
        "price_max": "1800",
    },
    {
        "id": "20000000-0000-4000-8000-000000000006",
        "supplier_id": SUPPLIERS[2][0],
        "name": "Black pepper",
        "product_type_code": ProductTypeCode.BLACK_PEPPER,
        "category": ProductCategoryCode.AGRICULTURE_FOOD,
        "price_min": "800",
        "price_max": "1000",
    },
)

REQUIREMENTS = (
    {
        "id": "30000000-0000-4000-8000-000000000001",
        "title": "Synthetic cumin seeds - buyer requirement",
        "product": "Cumin seeds",
        "product_type_code": ProductTypeCode.CUMIN_SEEDS,
        "evidence_type": "PHYTOSANITARY_CERTIFICATE",
        "price_max": "1200",
        "status": RequirementStatus.READY_FOR_MATCHING,
    },
    {
        "id": "30000000-0000-4000-8000-000000000002",
        "title": "Synthetic black pepper - buyer requirement",
        "product": "Black pepper",
        "product_type_code": ProductTypeCode.BLACK_PEPPER,
        "evidence_type": "QUALITY_CERTIFICATE",
        "price_max": "1300",
        "status": RequirementStatus.READY_FOR_MATCHING,
    },
    {
        "id": "30000000-0000-4000-8000-000000000003",
        "title": "Synthetic requirement with incomplete evidence criteria",
        "product": "Cumin seeds",
        "product_type_code": ProductTypeCode.CUMIN_SEEDS,
        "evidence_type": "ORGANIC_CERTIFICATE",
        "price_max": "1200",
        "status": RequirementStatus.DRAFT,
    },
)

ASSESSMENT_IDS = {
    product["id"]: _sequence_uuid("40000000-0000-4000-8000-000000000000", index)
    for index, product in enumerate(PRODUCTS)
    if product["id"] != "20000000-0000-4000-8000-000000000002"
}

RUN_IDS = tuple(
    _sequence_uuid("50000000-0000-4000-8000-000000000001", index) for index in range(7)
)
LEGACY_PHASE_TWO_RUN_ID = "50000000-0000-4000-8000-000000000006"
PRODUCT_TYPE_RUN_ID = "50000000-0000-4000-8000-000000000007"
# Stored by earlier versions of this command; the engine's rule code is PRODUCT_TYPE.
OLD_PRODUCT_TYPE_RULE = "PRODUCT_TYPE_MISMATCH"

DEMO_ACCOUNT_ROLES = (
    ("demo-platform-admin@bncs.local", Role.PLATFORM_ADMIN),
    ("demo-commercial-analyst@bncs.local", Role.COMMERCIAL_ANALYST),
    ("demo-reviewer@bncs.local", Role.REVIEWER),
)

MATCH_RESULT_FIELDS = (
    "candidate_id",
    "supplier_id",
    "supplier_version",
    "product_version",
    "assessment_id",
    "assessment_version",
    "readiness_outcome",
    "eligibility_result",
    "mandatory_findings",
    "preferences_evaluated",
    "preference_findings",
    "preferences_met",
    "preferences_total",
    "explanation",
    "warnings",
)


def _result(
    product,
    assessment,
    eligibility,
    finding_outcome,
    rule,
    detail,
    *,
    supplier_version=None,
    product_version=None,
):
    return MatchResultRecord(
        candidate_id=str(product.id),
        supplier_id=str(product.supplier_id),
        supplier_version=(
            product.supplier.version if supplier_version is None else supplier_version
        ),
        product_version=(
            product.version if product_version is None else product_version
        ),
        assessment_id=str(assessment.id),
        assessment_version=assessment.version,
        readiness_outcome=assessment.readiness_outcome,
        eligibility_result=eligibility,
        mandatory_findings=(
            {
                "rule": rule,
                "criterion_key": "synthetic_demo_finding",
                "outcome": finding_outcome,
                "detail": detail,
            },
        ),
        preferences_evaluated=False,
        preference_findings=(),
        preferences_met=0,
        preferences_total=0,
        explanation=(detail,),
        warnings=(),
    )


def _result_values(record):
    return {
        field: list(value) if isinstance(value, tuple) else value
        for field, value in asdict(record).items()
    }


class Command(BaseCommand):
    help = "Seed the backend with the synthetic ISSUE-029 demo dataset."

    def handle(self, *args, **options):
        password = os.environ.get("DEMO_USER_PASSWORD", "")
        password = password if password.strip() else None

        with transaction.atomic():
            users = self._seed_users(password)
            suppliers = self._seed_suppliers(users[Role.COMMERCIAL_ANALYST])
            self._remove_legacy_phase_two_fixture()
            products = self._seed_products(suppliers, users[Role.COMMERCIAL_ANALYST])
            assessments = self._seed_assessments(products, users)
            self._seed_evidence(products, assessments)
            requirements = self._seed_requirements(users[Role.COMMERCIAL_ANALYST])
            self._seed_runs(
                requirements, products, assessments, users[Role.COMMERCIAL_ANALYST]
            )

        if password is None:
            self.stderr.write(
                self.style.WARNING(
                    "DEMO_USER_PASSWORD is not set. Demo role accounts have unusable passwords; "
                    "set the variable and rerun seed_demo to enable login."
                )
            )
        self.stdout.write(
            self.style.SUCCESS(
                "ISSUE-029 demo data is ready: 3 suppliers, 6 products, 3 requirements, "
                "7 match runs, and one account for each implemented role."
            )
        )

    def _seed_users(self, password):
        users = {}
        for email, role in DEMO_ACCOUNT_ROLES:
            user, _ = User.objects.update_or_create(
                email=email,
                defaults={
                    "role": role,
                    "first_name": "Demo",
                    "last_name": role.replace("_", " ").title(),
                    "is_active": True,
                    "is_verified": True,
                },
            )
            if password is None:
                user.set_unusable_password()
            else:
                user.set_password(password)
            user.save(update_fields=["password"])
            users[role] = user
        return users

    def _seed_suppliers(self, analyst):
        suppliers = {}
        for supplier_id, name in SUPPLIERS:
            supplier, _ = Supplier.objects.update_or_create(
                id=supplier_id,
                defaults={
                    "legal_name": name,
                    "country_of_registration": "IN",
                    "supplier_type": SupplierType.MANUFACTURER,
                    "record_status": SupplierStatus.COMPLETE,
                    "created_by": analyst,
                },
            )
            self._record_model_version(supplier, SupplierVersion)
            suppliers[supplier_id] = supplier
        return suppliers

    def _seed_products(self, suppliers, analyst):
        products = {}
        for values in PRODUCTS:
            product, _ = Product.objects.update_or_create(
                id=values["id"],
                defaults={
                    "supplier": suppliers[values["supplier_id"]],
                    "product_name": values["name"],
                    "product_category": values["category"],
                    "product_type_code": values["product_type_code"],
                    "description": "Synthetic product record for ISSUE-029 demonstration.",
                    "record_status": ProductStatus.ACTIVE,
                    "origin": "IN",
                    "specifications": values["name"],
                    "moq_value": Decimal(1),
                    "moq_unit": "METRIC_TONNE",
                    "price_min": Decimal(values["price_min"]),
                    "price_max": Decimal(values["price_max"]),
                    "currency": "USD",
                    "price_basis": "FOB",
                    "price_unit": "METRIC_TONNE",
                    "capacity_quantity": Decimal(10),
                    "capacity_unit": "METRIC_TONNE",
                    "capacity_period": CapacityPeriod.MONTH,
                    "lead_time_value": 15,
                    "lead_time_unit": "DAYS",
                    "created_by": analyst,
                },
            )
            self._record_model_version(product, ProductVersion)
            products[str(product.id)] = product
        return products

    def _remove_legacy_phase_two_fixture(self):
        product = Product.objects.filter(pk=LEGACY_PHASE_TWO_PRODUCT_ID).first()
        assessment = ReadinessAssessment.objects.filter(
            pk=LEGACY_PHASE_TWO_ASSESSMENT_ID,
        ).first()
        if product is None and assessment is None:
            return
        if product is None or assessment is None:
            raise CommandError(
                "The legacy Phase 2 demo fixture is incomplete; inspect the product "
                "and assessment before reseeding."
            )

        linked_product_ids = {
            str(product_id)
            for product_id in assessment.linked_products.values_list("id", flat=True)
        }
        if not (
            str(product.supplier_id) == SUPPLIERS[2][0]
            and product.product_name == "Synthetic Phase 2 candidate"
            and product.product_category == "Textiles"
            and product.description
            == "Synthetic product record for ISSUE-029 demonstration."
            and product.specifications == "Synthetic Phase 2 candidate"
            and product.version == 1
            and assessment.supplier_id == product.supplier_id
            and assessment.workflow_state == WorkflowState.REVIEW_COMPLETE
            and assessment.readiness_outcome == ReadinessOutcome.READY_FOR_MATCHING
            and assessment.submission_notes == "Synthetic ISSUE-029 demo assessment."
            and assessment.reviewer_notes
            == "Synthetic demo assessment; not a real supplier review."
            and linked_product_ids == {str(product.id)}
            and not assessment.evidence_items.exists()
            and not product.evidence_items.exists()
            and not MatchResult.objects.filter(candidate_id=str(product.id)).exists()
        ):
            raise CommandError(
                "The legacy Phase 2 demo fixture contains unexpected data; inspect it "
                "before reseeding."
            )

        if product.versions.exists():
            raise CommandError(
                "The legacy Phase 2 demo product has stored versions and cannot be deleted "
                "because version history is append-only (NEW-50, APR-46). "
                "Reset the demo database before reseeding."
            )

        assessment.delete()
        product.delete()

    def _seed_assessments(self, products, users):
        assessments = {}
        for product_id, assessment_id in ASSESSMENT_IDS.items():
            product = products[product_id]
            assessment, _ = ReadinessAssessment.objects.update_or_create(
                id=assessment_id,
                defaults={
                    "supplier": product.supplier,
                    "questionnaire_version": "2.2",
                    "workflow_state": WorkflowState.REVIEW_COMPLETE,
                    "readiness_outcome": ReadinessOutcome.READY_FOR_MATCHING,
                    "assigned_analyst": users[Role.COMMERCIAL_ANALYST],
                    "submitted_by": users[Role.COMMERCIAL_ANALYST],
                    "reviewer": users[Role.REVIEWER],
                    "answers": {},
                    "submission_notes": "Synthetic ISSUE-029 demo assessment.",
                    "reviewer_notes": "Synthetic demo assessment; not a real supplier review.",
                    "version": 1,
                    "created_by": users[Role.COMMERCIAL_ANALYST],
                },
            )
            assessment.linked_products.set([product])
            assessments[product_id] = assessment
        return assessments

    def _seed_evidence(self, products, assessments):
        today = timezone.localdate()
        evidence_definitions = (
            (
                "60000000-0000-4000-8000-000000000001",
                "20000000-0000-4000-8000-000000000001",
                "PHYTOSANITARY_CERTIFICATE",
                "official_source_checked",
                None,
            ),
            (
                "60000000-0000-4000-8000-000000000002",
                "20000000-0000-4000-8000-000000000003",
                "PHYTOSANITARY_CERTIFICATE",
                "expired",
                today - timedelta(days=1),
            ),
            (
                "60000000-0000-4000-8000-000000000003",
                "20000000-0000-4000-8000-000000000004",
                "QUALITY_CERTIFICATE",
                "discrepancy",
                None,
            ),
            (
                "60000000-0000-4000-8000-000000000004",
                "20000000-0000-4000-8000-000000000006",
                "QUALITY_CERTIFICATE",
                "official_source_checked",
                None,
            ),
        )
        for (
            evidence_id,
            product_id,
            document_type,
            review_status,
            expiry_date,
        ) in evidence_definitions:
            product = products[product_id]
            EvidenceItem.objects.update_or_create(
                id=evidence_id,
                defaults={
                    "supplier": None,
                    "product": product,
                    "document_type": document_type,
                    "evidence_reference": f"DEMO-{evidence_id[-4:]}",
                    "document_name": document_type.replace("_", " ").title(),
                    "expiry_date": expiry_date,
                    "presence_status": "provided",
                    "review_status": review_status,
                },
            )

        for (
            product_id,
            criterion_id,
            document_type,
            condition,
            expiry_date,
            evidence_id,
            evidence_item_id,
        ) in (
            (
                "20000000-0000-4000-8000-000000000003",
                "CR-06",
                "Phytosanitary certificate",
                EvidenceCondition.EXPIRED,
                today - timedelta(days=1),
                "70000000-0000-4000-8000-000000000001",
                "60000000-0000-4000-8000-000000000002",
            ),
            (
                "20000000-0000-4000-8000-000000000004",
                "CR-08",
                "Quality certificate",
                EvidenceCondition.DISCREPANCY,
                None,
                "70000000-0000-4000-8000-000000000002",
                "60000000-0000-4000-8000-000000000003",
            ),
        ):
            assessment = assessments[product_id]
            AssessmentEvidence.objects.update_or_create(
                id=evidence_id,
                defaults={
                    "assessment": assessment,
                    "criterion_id": criterion_id,
                    "evidence_item_id": evidence_item_id,
                    "subject_type": EvidenceSubjectType.PRODUCT,
                    "subject_id": product_id,
                    "document_name": document_type,
                    "evidence_condition": condition,
                    "expiry_date": expiry_date,
                    "notes": "Synthetic evidence condition for ISSUE-029 demonstration.",
                },
            )

    def _seed_requirements(self, analyst):
        requirements = {}
        for values in REQUIREMENTS:
            is_incomplete = values["status"] == RequirementStatus.DRAFT
            evidence = {
                "evidence_type": values["evidence_type"],
                "classification": "mandatory",
            }
            if not is_incomplete:
                evidence["verification"] = "presence"
                evidence["declaration_permitted"] = False  # APR-15 (NEW-34)
            requirement, _ = BuyerRequirement.objects.update_or_create(
                id=values["id"],
                defaults={
                    "buyer_organisation_name": "Synthetic China Buyer",
                    "buyer_reference": f"DEMO-{values['id'][-4:]}",
                    "owner": analyst,
                    "requirement_title": values["title"],
                    "target_market": "CN",
                    "product_category": ProductCategoryCode.AGRICULTURE_FOOD,
                    "product_type_code": values["product_type_code"],
                    "product_specifications": values["product"],
                    "quantity_value": Decimal(5),
                    "quantity_unit": "METRIC_TONNE",
                    "target_price_min": Decimal(700),
                    "target_price_max": Decimal(values["price_max"]),
                    "currency_code": "USD",
                    "price_basis": "FOB",
                    "price_unit": "METRIC_TONNE",
                    "delivery_location": "Shanghai",
                    "required_lead_time_value": 30,
                    "required_lead_time_unit": "DAYS",
                    "required_evidence": [evidence],
                    "requirement_status": values["status"],
                    "created_by": analyst,
                },
            )
            self._record_version(requirement)
            requirements[str(requirement.id)] = requirement
        return requirements

    def _record_model_version(self, record, version_model):
        """Version history is append-only: restoring a changed demo record adds a version."""
        record.refresh_from_db()
        latest = record.versions.order_by("-version").first()
        if latest is not None:
            if (latest.version, latest.content) == (
                record.version,
                record.content(),
            ):
                return
            record.version = max(latest.version, record.version) + 1
            record.save(update_fields=["version", "updated_at"])
        version_model.record(record)

    def _record_version(self, requirement):
        """Version history is append-only: restoring a changed demo requirement adds a version."""
        self._record_model_version(requirement, BuyerRequirementVersion)

    def _seed_runs(self, requirements, products, assessments, actor):
        run_specs = (
            {
                "requirement": "30000000-0000-4000-8000-000000000001",
                "product": "20000000-0000-4000-8000-000000000001",
                "eligibility": "ELIGIBLE",
                "finding": "PASS",
                "rule": "REQUIRED_EVIDENCE",
                "detail": "Synthetic required evidence is recorded as source checked.",
                "excluded": (
                    "20000000-0000-4000-8000-000000000002",
                    "no_review_complete_assessment",
                    "No Review Complete assessment is linked to this product.",
                ),
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000001",
                "product": "20000000-0000-4000-8000-000000000003",
                "eligibility": "INFORMATION_REQUIRED",
                "finding": "UNKNOWN",
                "rule": "REQUIRED_EVIDENCE",
                "detail": "The required certificate is expired; reviewer information is required.",
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000001",
                "product": "20000000-0000-4000-8000-000000000005",
                "eligibility": "NOT_ELIGIBLE",
                "finding": "FAIL",
                "rule": "COMMERCIAL_FIT",
                "detail": "The supplier minimum price exceeds the buyer maximum.",
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000002",
                "product": "20000000-0000-4000-8000-000000000006",
                "eligibility": "ELIGIBLE",
                "finding": "PASS",
                "rule": "REQUIRED_EVIDENCE",
                "detail": "Synthetic required evidence is recorded as source checked.",
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000002",
                "product": "20000000-0000-4000-8000-000000000004",
                "eligibility": "INFORMATION_REQUIRED",
                "finding": "UNKNOWN",
                "rule": "REQUIRED_EVIDENCE",
                "detail": "The evidence has a recorded discrepancy; reviewer information is required.",
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000002",
                "product": "20000000-0000-4000-8000-000000000006",
                "eligibility": "ELIGIBLE",
                "finding": "PASS",
                "rule": "REQUIRED_EVIDENCE",
                "detail": "Synthetic required evidence is recorded as source checked.",
            },
            {
                "requirement": "30000000-0000-4000-8000-000000000001",
                "product": "20000000-0000-4000-8000-000000000006",
                "eligibility": "NOT_ELIGIBLE",
                "finding": "FAIL",
                "rule": "PRODUCT_TYPE",
                "detail": "Black pepper does not match the cumin seeds requirement.",
            },
        )

        persister = DjangoMatchRunPersister()
        now = timezone.now()
        for index, spec in enumerate(run_specs):
            run_id = RUN_IDS[index]
            requirement = requirements[spec["requirement"]]
            product = products[spec["product"]]
            assessment = assessments[spec["product"]]
            existing = MatchRun.objects.filter(pk=run_id).first()
            existing_result = (
                existing.results.filter(candidate_id=spec["product"]).first()
                if existing
                else None
            )
            supplier_version = (
                existing_result.supplier_version
                if existing_result and existing_result.supplier_version is not None
                else product.supplier.version
            )
            product_version = (
                existing_result.product_version
                if existing_result and existing_result.product_version is not None
                else product.version
            )
            result = _result(
                product,
                assessment,
                spec["eligibility"],
                spec["finding"],
                spec["rule"],
                spec["detail"],
                supplier_version=supplier_version,
                product_version=product_version,
            )
            included_ids = [spec["product"]]
            input_versions = tuple(
                {
                    "candidate_id": product_id,
                    "supplier_id": str(products[product_id].supplier_id),
                    "supplier_version": supplier_version,
                    "product_version": product_version,
                    "assessment_id": str(assessments[product_id].id),
                    "assessment_version": assessments[product_id].version,
                }
                for product_id in included_ids
            )
            excluded = ()
            if "excluded" in spec:
                excluded_product_id, reason_code, detail = spec["excluded"]
                excluded_product = products[excluded_product_id]
                excluded = (
                    {
                        "candidate_id": str(excluded_product.id),
                        "supplier_id": str(excluded_product.supplier_id),
                        "reason_code": reason_code,
                        "detail": detail,
                    },
                )
            record = MatchRunRecord(
                status="completed",
                engine=SYNTHETIC_ENGINE,
                rules_version=SYNTHETIC_RULES_VERSION,
                evaluation_date=existing.evaluation_date
                if existing
                else timezone.localdate(),
                requirement_id=str(requirement.id),
                requirement_version=existing.requirement_version
                if existing
                else requirement.version,
                actor_id=str(actor.id),
                correlation_id=f"DEMO-ISSUE-029-{index + 1:02d}",
                started_at=now,
                finished_at=now,
                candidates_submitted=len(included_ids),
                candidates_eligible=int(spec["eligibility"] == "ELIGIBLE"),
                candidates_information_required=int(
                    spec["eligibility"] == "INFORMATION_REQUIRED"
                ),
                candidates_not_eligible=int(spec["eligibility"] == "NOT_ELIGIBLE"),
                input_versions=input_versions,
                run_warnings=(
                    "Synthetic fixture data; not a live matching evaluation.",
                ),
                results=(result,),
                excluded_candidates=excluded,
                supplier_status_mapping_version=SUPPLIER_STATUS_MAPPING_VERSION,
            )
            run, created = self._save_or_verify_run(persister, record, run_id)
            if (
                created
                or not AuditEvent.objects.filter(
                    action="match_run",
                    object_id=str(run.id),
                    correlation_id=record.correlation_id,
                ).exists()
            ):
                record_event(
                    actor=actor,
                    action="match_run",
                    obj=run,
                    outcome="success",
                    reason="Synthetic ISSUE-029 demonstration run.",
                    changes={
                        "engine": record.engine,
                        "rules_version": record.rules_version,
                        "evaluation_date": record.evaluation_date.isoformat(),
                        "requirement_id": record.requirement_id,
                        "candidates_submitted": record.candidates_submitted,
                        "candidates_eligible": record.candidates_eligible,
                        "candidates_information_required": record.candidates_information_required,
                        "candidates_not_eligible": record.candidates_not_eligible,
                        "candidates_not_included": len(record.excluded_candidates),
                        "supplier_status_mapping_version": record.supplier_status_mapping_version,
                    },
                    correlation_id=record.correlation_id,
                    raise_on_error=True,
                )

    def _save_or_verify_run(self, persister, record, run_id):
        existing = MatchRun.objects.filter(id=run_id).first()
        if existing is None:
            return persister.save_run(record, run_id=run_id), True

        expected_results = sorted(
            (_result_values(result) for result in record.results),
            key=lambda result: result["candidate_id"],
        )
        stored_results = list(
            existing.results.order_by("candidate_id").values(*MATCH_RESULT_FIELDS)
        )
        run_matches = (
            str(existing.requirement_id) == str(record.requirement_id)
            and existing.requirement_version == record.requirement_version
            and existing.status == record.status
            and existing.engine == record.engine
            and existing.rules_version == record.rules_version
            and existing.evaluation_date == record.evaluation_date
            and (str(existing.actor_id) if existing.actor_id is not None else None)
            == record.actor_id
            and existing.correlation_id == record.correlation_id
            and existing.candidates_submitted == record.candidates_submitted
            and existing.candidates_eligible == record.candidates_eligible
            and existing.candidates_information_required
            == record.candidates_information_required
            and existing.candidates_not_eligible == record.candidates_not_eligible
            and existing.input_versions == list(record.input_versions)
            and existing.error_code == record.error_code
            and existing.error_message == record.error_message
            and existing.error_reference == record.error_reference
            and existing.run_warnings == list(record.run_warnings)
            and existing.excluded_candidates == list(record.excluded_candidates)
            and existing.supplier_status_mapping_version
            == record.supplier_status_mapping_version
        )
        if not run_matches and self._is_legacy_phase_two_run(
            existing,
            record,
            run_id,
            expected_results,
            stored_results,
        ):
            if connection.vendor == "postgresql":
                raise CommandError(
                    f"Demo match run {run_id} is a legacy Phase-2 fixture and cannot be "
                    "updated in place because matching_matchrun is immutable (NEW-50, APR-46). "
                    "Reset the demo database before reseeding."
                )
            MatchRun.objects.filter(pk=existing.pk).update(
                candidates_submitted=record.candidates_submitted,
                input_versions=list(record.input_versions),
                excluded_candidates=list(record.excluded_candidates),
            )
            return existing, False

        if run_matches and self._correct_old_product_type_rule(
            existing, run_id, expected_results, stored_results
        ):
            return existing, False

        if not run_matches or stored_results != expected_results:
            raise CommandError(
                f"Demo match run {run_id} already exists with different data; "
                "resolve the existing fixture before reseeding."
            )
        return existing, False

    def _correct_old_product_type_rule(
        self, existing, run_id, expected_results, stored_results
    ):
        """Rename the old rule code on the demo mismatch result, if nothing else differs."""
        if run_id != PRODUCT_TYPE_RUN_ID:
            return False
        [expected] = expected_results
        old_findings = [
            {**finding, "rule": OLD_PRODUCT_TYPE_RULE}
            for finding in expected["mandatory_findings"]
        ]
        if stored_results != [{**expected, "mandatory_findings": old_findings}]:
            return False
        if connection.vendor == "postgresql":
            raise CommandError(
                f"Demo match run {run_id} uses the old product-type rule code and cannot be "
                "updated in place because matching_matchresult is immutable (NEW-50, APR-46). "
                "Reset the demo database before reseeding."
            )
        existing.results.update(mandatory_findings=expected["mandatory_findings"])
        return True

    def _is_legacy_phase_two_run(
        self,
        existing,
        record,
        run_id,
        expected_results,
        stored_results,
    ):
        legacy_exclusion = [
            {
                "candidate_id": LEGACY_PHASE_TWO_PRODUCT_ID,
                "supplier_id": SUPPLIERS[2][0],
                "reason_code": "category_not_active",
                "detail": "The product category is inactive for the MVP and was not evaluated.",
            }
        ]
        legacy_input_versions = [
            item
            for item in existing.input_versions
            if item.get("candidate_id") == LEGACY_PHASE_TWO_PRODUCT_ID
        ]
        current_input_versions = [
            item
            for item in existing.input_versions
            if item.get("candidate_id") != LEGACY_PHASE_TWO_PRODUCT_ID
        ]
        return (
            run_id == LEGACY_PHASE_TWO_RUN_ID
            and existing.candidates_submitted == record.candidates_submitted + 1
            and len(legacy_input_versions) == 1
            and current_input_versions == list(record.input_versions)
            and existing.excluded_candidates == legacy_exclusion
            and str(existing.requirement_id) == str(record.requirement_id)
            and existing.requirement_version == record.requirement_version
            and existing.status == record.status
            and existing.engine == record.engine
            and existing.rules_version == record.rules_version
            and existing.evaluation_date == record.evaluation_date
            and (str(existing.actor_id) if existing.actor_id is not None else None)
            == record.actor_id
            and existing.correlation_id == record.correlation_id
            and existing.candidates_eligible == record.candidates_eligible
            and existing.candidates_information_required
            == record.candidates_information_required
            and existing.candidates_not_eligible == record.candidates_not_eligible
            and existing.run_warnings == list(record.run_warnings)
            and existing.supplier_status_mapping_version
            == record.supplier_status_mapping_version
            and stored_results == expected_results
        )
