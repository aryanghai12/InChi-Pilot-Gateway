"""
Performance check for the application database. Results: performance-check.md, in this folder.

Creates synthetic data in an EMPTY database named "perfcheck", then times the real API endpoints.
It refuses any other database, so it cannot touch the application's data. The steps to run it
are in performance-check.md.

Usage (from backend/): python ../docs/data/check_performance.py pilot|ten|large

Each size needs its own empty database. "large" also compares the trial indexes and PostgreSQL's
JIT setting; those indexes exist only in the temporary database.
"""

import os
import random
import statistics
import sys
import time
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, os.getcwd())

import django

django.setup()

from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirement, RequirementStatus
from apps.matching.models import MatchResult, MatchRun
from apps.matching.views import _candidate_products
from apps.readiness.models import ReadinessAssessment, ReadinessOutcome, WorkflowState
from apps.registry.models import (
    EvidenceItem,
    Product,
    ProductTypeCode,
    Supplier,
    SupplierType,
    TranslationStatus,
)

# suppliers, products, requirements, assessments, evidence, audit events, runs, results per run
PILOT = (15, 30, 10, 20, 40, 300, 10, 10)
SIZES = {
    "pilot": [PILOT],
    "ten": [(150, 300, 100, 300, 600, 5000, 50, 20)],
    "large": [PILOT, (2000, 10000, 2000, 10000, 20000, 100000, 500, 20)],
}
CALLS = 6  # per endpoint and round; the first call is ignored
ROUNDS = 3  # "large" only: rounds with each set of indexes
BATCH = 2000

USEFUL_INDEXES = {
    "t_product_created": "registry_product (created_at DESC)",
    "t_evidence_created": "registry_evidenceitem (created_at DESC)",
    "t_assessment_created": "readiness_readinessassessment (created_at DESC)",
    "t_evidence_subject": "registry_evidenceitem (subject_type, subject_id)",
}
OTHER_INDEXES = {
    "t_assessment_state": "readiness_readinessassessment (workflow_state, updated_at DESC)",
    "t_requirement_status": "demand_buyerrequirement (requirement_status, updated_at DESC)",
    "t_audit_object": 'audit_auditevent (object_type, object_id, "timestamp" DESC, id DESC)',
    "t_audit_time": 'audit_auditevent ("timestamp" DESC, id DESC)',
    "t_supplier_created": "registry_supplier (created_at DESC)",
    "t_requirement_created": "demand_buyerrequirement (created_at DESC)",
    "t_run_started": "matching_matchrun (started_at DESC, id DESC)",
    "t_product_translation": "registry_product (translation_status, created_at DESC)",
}


def sql(statement):
    with connection.cursor() as cursor:
        cursor.execute(statement)
        return cursor.fetchall() if cursor.description else None


def some_time():
    return timezone.now() - timedelta(seconds=random.randint(0, 200 * 86400))


def load(suppliers, products, requirements, assessments, evidence, events, runs, per_run):
    users = list(User.objects.all())
    suppliers = Supplier.objects.bulk_create(
        [
            Supplier(
                legal_name=f"Synthetic Supplier {i}",
                country_of_registration="IN",
                supplier_type=random.choice(SupplierType.values),
                record_status=random.choices(["draft", "complete", "archived"], [3, 6, 1])[0],
            )
            for i in range(suppliers)
        ],
        BATCH,
    )
    products = Product.objects.bulk_create(
        [
            Product(
                supplier=random.choice(suppliers),
                product_name=f"Synthetic product {i}",
                product_category="AGRICULTURE_FOOD",
                product_type_code=random.choice(ProductTypeCode.values),
                translation_status=random.choice(TranslationStatus.values),
            )
            for i in range(products)
        ],
        BATCH,
    )
    requirements = BuyerRequirement.objects.bulk_create(
        [
            BuyerRequirement(
                buyer_organisation_name=f"Synthetic Buyer {i}",
                requirement_title=f"Synthetic requirement {i}",
                product_category="AGRICULTURE_FOOD",
                product_type_code=random.choice(ProductTypeCode.values),
                requirement_status=random.choice(RequirementStatus.values),
            )
            for i in range(requirements)
        ],
        BATCH,
    )

    by_supplier = defaultdict(list)
    for product in products:
        by_supplier[product.supplier_id].append(product.id)
    answers = {f"CR-{n:02}": {"response": "yes"} for n in range(1, 19)}
    link = ReadinessAssessment.linked_products.through
    rows, links = [], []
    for _ in range(assessments):
        supplier_id = random.choice(list(by_supplier))
        state = random.choices(WorkflowState.values, [2, 1, 1, 1, 5, 1])[0]
        reviewed = state == WorkflowState.REVIEW_COMPLETE
        row = ReadinessAssessment(
            supplier_id=supplier_id,
            workflow_state=state,
            answers=answers,
            readiness_outcome=random.choice(ReadinessOutcome.values) if reviewed else None,
        )
        rows.append(row)
        owned = by_supplier[supplier_id]
        links += [
            link(readinessassessment_id=row.id, product_id=product_id)
            for product_id in random.sample(owned, min(2, len(owned)))
        ]
    ReadinessAssessment.objects.bulk_create(rows, BATCH)
    link.objects.bulk_create(links, BATCH)

    rows = []
    for i in range(evidence):
        kind, subject = (
            ("product", random.choice(products)) if i % 3 else ("supplier", random.choice(suppliers))
        )
        rows.append(
            EvidenceItem(
                subject_type=kind,
                subject_id=subject.id,
                document_type="certificate",
                evidence_reference=f"SYNTHETIC-{i}",
                **{kind: subject},
            )
        )
    EvidenceItem.objects.bulk_create(rows, BATCH)

    records = [("supplier", s.id) for s in suppliers]
    records += [("product", p.id) for p in products]
    records += [("buyerrequirement", r.id) for r in requirements]
    rows = []
    for i in range(events):
        kind, object_id = random.choice(records) if i % 5 else ("user", random.choice(users).id)
        rows.append(
            AuditEvent(
                actor=random.choice(users),
                action=random.choice(["create", "update"]),
                object_type=kind,
                object_id=str(object_id),
                timestamp=some_time(),
            )
        )
    AuditEvent.objects.bulk_create(rows, BATCH)

    rows, results = [], []
    for _ in range(runs):
        started = some_time()
        run = MatchRun(
            requirement=random.choice(requirements),
            requirement_version=1,
            status="completed",
            engine="synthetic",
            rules_version="synthetic",
            evaluation_date=date.today(),
            started_at=started,
            finished_at=started,
        )
        rows.append(run)
        results += [
            MatchResult(
                run=run,
                candidate_id=str(product.id),
                supplier_id=str(product.supplier_id),
                eligibility_result="ELIGIBLE",
            )
            for product in random.sample(products, min(per_run, len(products)))
        ]
    MatchRun.objects.bulk_create(rows, BATCH)
    MatchResult.objects.bulk_create(results, BATCH)


def spread_dates():
    for model in (Supplier, Product, EvidenceItem, BuyerRequirement, ReadinessAssessment):
        table = model._meta.db_table
        sql(f"UPDATE {table} SET created_at = now() - random() * interval '200 days'")
        sql(f"UPDATE {table} SET updated_at = created_at + random() * (now() - created_at)")
    sql("VACUUM FULL ANALYZE")


def endpoints():
    product = EvidenceItem.objects.filter(product__isnull=False).first().product_id
    supplier = Product.objects.first().supplier_id
    requirement = MatchRun.objects.first().requirement_id
    record = AuditEvent.objects.filter(object_type="supplier").first().object_id
    last_page = AuditEvent.objects.count() // 25
    return {
        "suppliers": "suppliers/",
        "suppliers, by status": "suppliers/?status=complete",
        "suppliers, search": "suppliers/?search=supplier 12",
        "products": "products/",
        "products, one supplier": f"products/?supplier_id={supplier}",
        "products, by translation": "products/?category=AGRICULTURE_FOOD&translation_status=reviewed",
        "evidence": "evidence/",
        "evidence, one product": f"evidence/?product_id={product}",
        "evidence, by subject": f"evidence/?subject_type=product&subject_id={product}",
        "requirements": "requirements/",
        "requirements, ready": "requirements/?status=ready_for_matching",
        "assessments": "assessments/",
        "assessments, submitted": "assessments/?state=submitted",
        "match runs": "matching/runs/",
        "match runs, one requirement": f"matching/runs/?requirement_id={requirement}",
        "dispositions": "matching/dispositions/",
        "audit, first page": "audit/events/",
        "audit, first page (analyst)": "audit/events/",
        "audit, one record": f"audit/events/?object_type=supplier&object_id={record}",
        "audit, last page": f"audit/events/?page={last_page}",
        "dashboard": "dashboard/summary/",
    }


def timed(action):
    """Total and database time of one call, in milliseconds, measured together."""
    spent = []

    def record(execute, statement, params, many, context):
        start = time.perf_counter()
        try:
            return execute(statement, params, many, context)
        finally:
            spent.append(time.perf_counter() - start)

    start = time.perf_counter()
    with connection.execute_wrapper(record):
        action()
    return (time.perf_counter() - start) * 1000, sum(spent) * 1000


def call(client, url):
    response = client.get(url)
    if response.status_code != 200:
        raise SystemExit(f"{url} answered {response.status_code}")


def measure(only=None):
    """{screen: [(total ms, database ms), ...]}, without the first call of each screen."""
    clients = {}
    for user in User.objects.all():
        clients[user.role] = APIClient()
        clients[user.role].force_authenticate(user)
    times = {}
    for name, path in endpoints().items():
        if only in (None, name):
            role = Role.COMMERCIAL_ANALYST if "analyst" in name else Role.PLATFORM_ADMIN
            times[name] = [
                timed(lambda role=role, path=path: call(clients[role], "/api/v1/" + path))
                for _ in range(CALLS)
            ][1:]
    return times


def median(times, column):
    return statistics.median(row[column] for row in times)


def compare_indexes():
    sets = {
        "none": {},
        "useful": USEFUL_INDEXES,
        "all": {**USEFUL_INDEXES, **OTHER_INDEXES},
    }
    times = {name: defaultdict(list) for name in sets}
    uses = defaultdict(int)
    for _ in range(ROUNDS):
        for name, indexes in sets.items():
            for index, columns in indexes.items():
                sql(f"CREATE INDEX {index} ON {columns}")
            sql("ANALYZE")
            for screen, rows in measure().items():
                times[name][screen] += rows
            sql("SELECT pg_stat_force_next_flush()")
            for index, scans in sql(
                "SELECT indexrelname, idx_scan FROM pg_stat_user_indexes "
                "WHERE starts_with(indexrelname, 't_')"
            ):
                uses[index] += scans
            for index in indexes:
                sql(f"DROP INDEX {index}")
    return times, uses


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in SIZES:
        raise SystemExit(__doc__)
    if connection.vendor != "postgresql" or connection.settings_dict["NAME"] != "perfcheck":
        raise SystemExit('Refused: this script runs only on a PostgreSQL database named "perfcheck".')
    if User.objects.exists() or Supplier.objects.exists():
        raise SystemExit("Refused: the database is not empty.")

    size = sys.argv[1]
    random.seed(7)
    for role in Role.values:
        User.objects.create(email=f"{role}@example.test", role=role, is_verified=True)
    for counts in SIZES[size]:
        load(*counts)
    spread_dates()
    models = (Supplier, Product, BuyerRequirement, ReadinessAssessment, EvidenceItem, AuditEvent, MatchRun)
    print(size, {model.__name__: model.objects.count() for model in models})

    uses = {}
    if size == "large":
        times, uses = compare_indexes()
    else:
        times = {"none": measure()}
    current = times["none"]
    current["load products for a match run"] = [timed(_candidate_products)]

    print(f"\n{'milliseconds (median)':32}{'total':>9}{'database':>10}")
    for screen, rows in current.items():
        print(f"{screen:32}{median(rows, 0):9.1f}{median(rows, 1):10.1f}")

    if size == "large":
        print(f"\n{'database ms, with indexes':32}" + "".join(f"{name:>9}" for name in times))
        for screen in times["useful"]:
            print(f"{screen:32}" + "".join(f"{median(t[screen], 1):9.1f}" for t in times.values()))
        print("\nTimes each trial index was used:")
        for index in (*USEFUL_INDEXES, *OTHER_INDEXES):
            print(f"  {index:24}{uses[index]:6}")
        print("\nDashboard with JIT on and off (total, database):")
        for setting in ("on", "off", "on", "off"):
            sql(f"SET jit = {setting}")
            rows = measure("dashboard")["dashboard"]
            print(f"  {setting:4}{median(rows, 0):9.1f}{median(rows, 1):9.1f}")


main()
