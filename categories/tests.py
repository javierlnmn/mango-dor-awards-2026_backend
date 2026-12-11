from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from common.models import SiteParameters
from nominees.models import NomineeType

from .models import Category, CategoryVotingStatus


class CategoryVotingStatusRulesTests(TestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.first_category = self.create_category('FST')
        self.second_category = self.create_category('SND')

    def create_category(self, code):
        return Category.objects.create(
            code=code, name=code, nominee_type=NomineeType.PERSON, slug=code.lower()
        )

    def test_rejects_opening_before_voting_unlock(self):
        SiteParameters(voting_unlock_datetime=timezone.now() + timedelta(days=1)).save()
        self.first_category.voting_status = CategoryVotingStatus.OPEN
        with self.assertRaises(ValidationError):
            self.first_category.clean()

    def test_rejects_second_live_category(self):
        self.first_category.voting_status = CategoryVotingStatus.CLOSED
        self.first_category.save()
        self.second_category.voting_status = CategoryVotingStatus.OPEN
        with self.assertRaises(ValidationError):
            self.second_category.clean()

    def test_allows_opening_after_previous_category_is_revealed(self):
        self.first_category.voting_status = CategoryVotingStatus.REVEALED
        self.first_category.save()
        self.second_category.voting_status = CategoryVotingStatus.OPEN
        self.second_category.clean()


class CategoryListVisibilityTests(APITestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.open_category = Category.objects.create(
            code='OPN',
            name='Open',
            nominee_type=NomineeType.PERSON,
            slug='open',
            voting_status=CategoryVotingStatus.OPEN,
        )
        self.locked_category = Category.objects.create(
            code='LCK', name='Locked', nominee_type=NomineeType.PERSON, slug='locked'
        )

    def get_listed_category_ids(self):
        return [category['id'] for category in self.client.get('/api/v1/categories/categories/').data]

    def test_hides_locked_categories_from_voters(self):
        voter = CustomUser.objects.create_user(username='voter@example.com')
        self.client.force_authenticate(voter)
        self.assertEqual(self.get_listed_category_ids(), [self.open_category.id])

    def test_shows_every_category_to_admin(self):
        admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.client.force_authenticate(admin)
        self.assertEqual(self.get_listed_category_ids(), [self.open_category.id, self.locked_category.id])
