from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from common.models import SiteParameters
from nominees.models import NomineeType

from .models import Category, CategoryVotingStatus


class CategoryVotingStatusRulesTests(TestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.first_category = self.create_category('FST')
        self.second_category = self.create_category('SND')

    def create_category(self, code):
        return Category.objects.create(code=code, name=code, nominee_type=NomineeType.PERSON, slug=code.lower())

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
