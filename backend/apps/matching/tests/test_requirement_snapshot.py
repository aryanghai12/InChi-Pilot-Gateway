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

from unittest.mock import patch

from rest_framework import status

from apps.audit.models import AuditEvent
from apps.demand.models import BuyerRequirementVersion
from apps.matching.exceptions.matching_exceptions import MatchingEngineConnectionError
from apps.matching.models import MatchRun
from apps.matching.tests.test_api import MatchRunApiBase, _RulesEngineStub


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
