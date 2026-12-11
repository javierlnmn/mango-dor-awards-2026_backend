from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import SiteParameters


class WinnersRevealDatetimePassedTests(TestCase):
    def test_is_not_passed_when_unset(self):
        site_parameters = SiteParameters(winners_reveal_datetime=None)
        self.assertFalse(site_parameters.is_winners_reveal_datetime_passed)

    def test_is_not_passed_before_reveal(self):
        site_parameters = SiteParameters(winners_reveal_datetime=timezone.now() + timedelta(hours=1))
        self.assertFalse(site_parameters.is_winners_reveal_datetime_passed)

    def test_is_passed_after_reveal(self):
        site_parameters = SiteParameters(winners_reveal_datetime=timezone.now() - timedelta(hours=1))
        self.assertTrue(site_parameters.is_winners_reveal_datetime_passed)
