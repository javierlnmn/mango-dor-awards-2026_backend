from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import SiteParameters


class VotingUnlockedTests(TestCase):
    def test_is_locked_when_unset(self):
        site_parameters = SiteParameters(voting_unlock_datetime=None)
        self.assertFalse(site_parameters.is_voting_unlocked)

    def test_is_locked_before_unlock(self):
        site_parameters = SiteParameters(voting_unlock_datetime=timezone.now() + timedelta(hours=1))
        self.assertFalse(site_parameters.is_voting_unlocked)

    def test_is_unlocked_after_unlock(self):
        site_parameters = SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(hours=1))
        self.assertTrue(site_parameters.is_voting_unlocked)
