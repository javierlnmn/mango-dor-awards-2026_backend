from unittest.mock import patch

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

    def test_admin_grants_staff_to_existing_user(self):
        whitelisted_email = EmailWhitelist.objects.create(email='ana@example.com')
        guest = CustomUser.objects.create_user(username='ana@example.com')
        response = self.client.patch(
            f'{WHITELIST_URL}{whitelisted_email.id}/', {'is_staff': True}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        guest.refresh_from_db()
        self.assertTrue(guest.is_staff)

    def test_admin_cannot_remove_own_staff(self):
        whitelisted_email = EmailWhitelist.objects.create(email='admin@example.com', is_staff=True)
        response = self.client.patch(
            f'{WHITELIST_URL}{whitelisted_email.id}/', {'is_staff': False}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_staff)

    def test_non_staff_cannot_list_whitelist(self):
        voter = CustomUser.objects.create_user(username='voter@example.com')
        self.client.force_authenticate(voter)
        self.assertEqual(self.client.get(WHITELIST_URL).status_code, 403)


class GoogleAuthEndpointTests(APITestCase):
    @patch('accounts.views.id_token.verify_oauth2_token', return_value={'email': 'ana@example.com'})
    def test_first_login_takes_staff_from_whitelist(self, _verify_token):
        EmailWhitelist.objects.create(email='ana@example.com', is_staff=True)
        response = self.client.post('/api/v1/auth/google-auth/', {'credential': 'token'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(CustomUser.objects.get(username='ana@example.com').is_staff)
