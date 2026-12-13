from rest_framework.test import APITestCase

from accounts.models import CustomUser
from categories.models import Category, CategoryVotingStatus

from .models import Nominee, NomineeType

PERSON_DETAILS = {
    'age': 29,
    'gender': 'Mujer',
    'nationalities': 'España',
    'education': 'Grado',
    'experience': 'Fundadora del grupo',
    'skills': 'Audios largos',
    'languages': 'Español',
    'linkedin_profile': 'https://example.com',
}


class NomineeManagementEndpointTests(APITestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.client.force_authenticate(self.admin)

    def test_admin_creates_person_with_details(self):
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.PERSON, 'name': 'Lucía', 'details': PERSON_DETAILS},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Nominee.objects.get(name='Lucía').person_details.age, 29)

    def test_admin_creates_person_without_details(self):
        response = self.client.post(
            '/api/v1/nominees/nominees/', {'type': NomineeType.PERSON, 'name': 'Lucía'}, format='json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.data['details'])

    def test_rejects_incomplete_person_details(self):
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.PERSON, 'name': 'Lucía', 'details': {'age': 29}},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_type_change(self):
        nominee = Nominee.objects.create(type=NomineeType.IMAGE, name='El gato')
        response = self.client.patch(
            f'/api/v1/nominees/nominees/{nominee.id}/', {'type': NomineeType.PERSON}, format='json'
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_deleting_nominee_of_live_category(self):
        nominee = Nominee.objects.create(type=NomineeType.IMAGE, name='El gato')
        category = Category.objects.create(
            code='MEM',
            name='Memes',
            nominee_type=NomineeType.IMAGE,
            voting_status=CategoryVotingStatus.REVEALED,
        )
        category.nominees.add(nominee)
        response = self.client.delete(f'/api/v1/nominees/nominees/{nominee.id}/')
        self.assertEqual(response.status_code, 400)

    def test_rejects_voter(self):
        self.client.force_authenticate(CustomUser.objects.create_user(username='voter@example.com'))
        self.assertEqual(self.client.get('/api/v1/nominees/nominees/').status_code, 403)
