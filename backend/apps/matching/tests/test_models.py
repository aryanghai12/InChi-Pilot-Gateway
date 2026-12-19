from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.demand.models import BuyerRequirement
from apps.matching.models import MatchDisposition, MatchResult, MatchRun


class MatchDispositionModelTests(TestCase):
    def setUp(self):
        requirement = BuyerRequirement.objects.create(
            buyer_organisation_name="Synthetic Buyer",
            product_category="Agriculture and Food",
        )
        run = MatchRun.objects.create(
            requirement=requirement,
            requirement_version=1,
            status=MatchRun.Status.COMPLETED,
            engine="synthetic-test-engine",
            rules_version="synthetic-test-rules",
            evaluation_date=date(2026, 12, 19),
            started_at=timezone.now(),
            finished_at=timezone.now(),
        )
        self.result = MatchResult.objects.create(
            run=run,
            candidate_id="synthetic-candidate",
            supplier_id="synthetic-supplier",
            eligibility_result=MatchResult.EligibilityResult.ELIGIBLE,
            mandatory_findings=[],
            explanation=[],
        )

    def test_disposition_persists_versioned_decision_history(self):
        disposition = MatchDisposition.objects.create(
            match_result=self.result,
            outcome=MatchDisposition.Outcome.ACCEPT_FOR_FOLLOW_UP,
            reason="Synthetic test reason.",
        )

        self.assertEqual(disposition.version, 1)
        self.assertIsNotNone(disposition.created_at)
        self.assertEqual(self.result.dispositions.get(), disposition)

        newer = MatchDisposition.objects.create(
            match_result=self.result,
            outcome=MatchDisposition.Outcome.HOLD_FOR_INFORMATION,
            reason="Synthetic follow-up reason.",
            version=2,
            supersedes=disposition,
        )
        self.assertEqual(
            list(self.result.dispositions.values_list("version", flat=True)),
            [1, 2],
        )
        self.assertEqual(newer.version, 2)
        self.assertEqual(newer.supersedes, disposition)
        self.assertEqual(disposition.superseded_by.get(), newer)

        disposition.reason = "Edited synthetic reason."
        with self.assertRaises(ValidationError):
            disposition.save()
        with self.assertRaises(ValidationError):
            disposition.delete()

    def test_disposition_rejects_empty_reason_and_duplicate_version(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            MatchDisposition.objects.create(
                match_result=self.result,
                outcome=MatchDisposition.Outcome.REJECT,
                reason="",
            )

        MatchDisposition.objects.create(
            match_result=self.result,
            outcome=MatchDisposition.Outcome.REJECT,
            reason="Synthetic test reason.",
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            MatchDisposition.objects.create(
                match_result=self.result,
                outcome=MatchDisposition.Outcome.REJECT,
                reason="Another synthetic test reason.",
            )
