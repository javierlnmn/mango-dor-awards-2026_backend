from rest_framework.test import APITestCase

from .models import CustomUser, EmailWhitelist

WHITELIST_URL = '/api/v1/auth/whitelist/'


class EmailWhitelistEndpointTests(APITestCase):
    def setUp(self):
        self.admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.client.force_authenticate(self.admin)

    def test_admin_adds_emails_in_batch(self):
        response = self.client.post(
            WHITELIST_URL, {'emails': ['ana@example.com', 'Luis@Example.com']}, format='json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['added_emails'], ['ana@example.com', 'luis@example.com'])
        self.assertEqual(EmailWhitelist.objects.count(), 2)

    def test_skips_emails_already_whitelisted(self):
        EmailWhitelist.objects.create(email='ana@example.com')
        response = self.client.post(
            WHITELIST_URL, {'emails': ['ANA@example.com', 'luis@example.com']}, format='json'
        )
        self.assertEqual(response.data['added_emails'], ['luis@example.com'])
        self.assertEqual(response.data['skipped_emails'], ['ana@example.com'])
        self.assertEqual(EmailWhitelist.objects.count(), 2)

    def test_rejects_invalid_email(self):
        response = self.client.post(
            WHITELIST_URL, {'emails': ['ana@example.com', 'no-es-un-correo']}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(EmailWhitelist.objects.exists())

    def test_admin_removes_email(self):
        whitelisted_email = EmailWhitelist.objects.create(email='ana@example.com')
        response = self.client.delete(f'{WHITELIST_URL}{whitelisted_email.id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(EmailWhitelist.objects.exists())

    def test_non_staff_cannot_list_whitelist(self):
        voter = CustomUser.objects.create_user(username='voter@example.com')
        self.client.force_authenticate(voter)
        self.assertEqual(self.client.get(WHITELIST_URL).status_code, 403)
