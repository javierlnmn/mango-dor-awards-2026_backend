import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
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

    def test_admin_creates_person_with_partial_details(self):
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.PERSON, 'name': 'Lucía', 'details': {'age': 29}},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Nominee.objects.get(name='Lucía').person_details.languages, '')

    def test_rejects_invalid_person_details(self):
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.PERSON, 'name': 'Lucía', 'details': {'linkedin_profile': 'no-es-una-url'}},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_admin_creates_image_with_people(self):
        person = Nominee.objects.create(type=NomineeType.PERSON, name='Lucía')
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.IMAGE, 'name': 'Foto de grupo', 'details': {'people': [person.id]}},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['details']['people'], [{'id': person.id, 'type': 'person', 'name': 'Lucía'}]
        )

    def test_rejects_image_with_non_person_people(self):
        moment = Nominee.objects.create(type=NomineeType.MOMENT, name='La boda')
        response = self.client.post(
            '/api/v1/nominees/nominees/',
            {'type': NomineeType.IMAGE, 'name': 'Foto de grupo', 'details': {'people': [moment.id]}},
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


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class NomineeImageEndpointTests(APITestCase):
    def setUp(self):
        admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.client.force_authenticate(admin)
        self.nominee = Nominee.objects.create(name='Lucía', type=NomineeType.IMAGE)

    def put_image(self, file_name):
        png_bytes = io.BytesIO()
        Image.new('RGB', (1, 1)).save(png_bytes, format='PNG')
        upload = SimpleUploadedFile(file_name, png_bytes.getvalue(), content_type='image/png')
        return self.client.put(
            f'/api/v1/nominees/nominees/{self.nominee.id}/image/', {'image': upload}, format='multipart'
        )

    def test_sets_the_nominee_image(self):
        response = self.put_image('first.png')
        self.assertEqual(response.status_code, 200)
        self.nominee.refresh_from_db()
        self.assertTrue(self.nominee.image.name.startswith('nominee_images/first'))

    def test_replaces_the_previous_image(self):
        self.put_image('first.png')
        self.put_image('second.png')
        self.nominee.refresh_from_db()
        self.assertTrue(self.nominee.image.name.startswith('nominee_images/second'))
