from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from common.models import SiteParameters
from nominees.models import Nominee, NomineeType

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


class CategoryManagementEndpointTests(APITestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.person = Nominee.objects.create(type=NomineeType.PERSON, name='Lucía')
        self.moment = Nominee.objects.create(type=NomineeType.MOMENT, name='La paella')
        self.client.force_authenticate(self.admin)

    def category_payload(self, **overrides):
        return {
            'code': 'DRA',
            'name': 'El Más Dramático',
            'nominee_type': NomineeType.PERSON,
            'description': '',
            'nominees': [self.person.id],
            **overrides,
        }

    def test_admin_creates_category_with_generated_slug(self):
        response = self.client.post('/api/v1/categories/categories/', self.category_payload(), format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Category.objects.get(code='DRA').slug, 'el-mas-dramatico')

    def test_rejects_nominee_of_another_type(self):
        payload = self.category_payload(nominees=[self.person.id, self.moment.id])
        response = self.client.post('/api/v1/categories/categories/', payload, format='json')
        self.assertEqual(response.status_code, 400)

    def test_rejects_editing_a_live_category(self):
        category = Category.objects.create(
            code='DRA', name='Drama', nominee_type=NomineeType.PERSON, voting_status=CategoryVotingStatus.OPEN
        )
        response = self.client.put(
            f'/api/v1/categories/categories/{category.id}/', self.category_payload(), format='json'
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_voter(self):
        self.client.force_authenticate(CustomUser.objects.create_user(username='voter@example.com'))
        response = self.client.post('/api/v1/categories/categories/', self.category_payload(), format='json')
        self.assertEqual(response.status_code, 403)


class CategoryOrderEndpointTests(APITestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.client.force_authenticate(
            CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        )
        self.revealed_category = self.create_category('REV', 0, CategoryVotingStatus.REVEALED)
        self.first_locked_category = self.create_category('FST', 1, CategoryVotingStatus.LOCKED)
        self.second_locked_category = self.create_category('SND', 2, CategoryVotingStatus.LOCKED)

    def create_category(self, code, display_order, voting_status):
        return Category.objects.create(
            code=code,
            name=code,
            nominee_type=NomineeType.PERSON,
            display_order=display_order,
            voting_status=voting_status,
        )

    def put_order(self, categories):
        return self.client.put(
            '/api/v1/categories/categories/order/', {'categories': categories}, format='json'
        )

    def test_swaps_locked_categories(self):
        response = self.put_order(
            [self.revealed_category.id, self.second_locked_category.id, self.first_locked_category.id]
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(Category.objects.values_list('code', flat=True)), ['REV', 'SND', 'FST'])

    def test_rejects_moving_a_revealed_category(self):
        response = self.put_order(
            [self.first_locked_category.id, self.revealed_category.id, self.second_locked_category.id]
        )
        self.assertEqual(response.status_code, 400)

    def test_appends_new_category_at_the_end(self):
        response = self.client.post(
            '/api/v1/categories/categories/',
            {'code': 'NEW', 'name': 'Nueva', 'nominee_type': NomineeType.PERSON, 'nominees': []},
            format='json',
        )
        self.assertEqual(response.data['display_order'], 3)
