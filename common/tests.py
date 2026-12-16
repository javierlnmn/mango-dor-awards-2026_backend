from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import CustomUser

from .models import SiteParameters

SITE_PARAMETERS_URL = '/api/v1/common/site-parameters/'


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


class SiteParametersEndpointTests(APITestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.client.force_authenticate(self.admin)

    def test_admin_sets_voting_unlock_datetime(self):
        response = self.client.put(
            SITE_PARAMETERS_URL, {'voting_unlock_datetime': '2026-12-20T21:00:00+01:00'}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            SiteParameters.load().voting_unlock_datetime.isoformat(), '2026-12-20T20:00:00+00:00'
        )

    def test_admin_clears_voting_unlock_datetime(self):
        SiteParameters(voting_unlock_datetime=timezone.now()).save()
        response = self.client.put(SITE_PARAMETERS_URL, {'voting_unlock_datetime': None}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(SiteParameters.load().voting_unlock_datetime)

    def test_non_staff_cannot_read_site_parameters(self):
        voter = CustomUser.objects.create_user(username='voter@example.com')
        self.client.force_authenticate(voter)
        self.assertEqual(self.client.get(SITE_PARAMETERS_URL).status_code, 403)
