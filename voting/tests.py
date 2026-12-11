from datetime import timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from categories.models import Category, CategoryVotingStatus
from common.models import SiteParameters
from nominees.models import Nominee, NomineeType

from .models import Vote, VotingPointChoice


class VotingTestCase(APITestCase):
    def setUp(self):
        self.unlock_voting()
        self.voter = CustomUser.objects.create_user(username='voter@example.com')
        self.other_voter = CustomUser.objects.create_user(username='other@example.com')
        self.first_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='First')
        self.second_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Second')
        self.third_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Third')
        self.outsider_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Outsider')
        self.category = Category.objects.create(
            code='TST',
            name='Test category',
            nominee_type=NomineeType.PERSON,
            slug='test-category',
            voting_status=CategoryVotingStatus.OPEN,
        )
        self.category.nominees.set([self.first_nominee, self.second_nominee, self.third_nominee])

    def unlock_voting(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()

    def lock_voting(self):
        SiteParameters(voting_unlock_datetime=timezone.now() + timedelta(days=1)).save()

    def set_category_voting_status(self, voting_status):
        self.category.voting_status = voting_status
        self.category.save()

    def cast_vote(self, user, nominee, points):
        return Vote.objects.create(user=user, nominee=nominee, category=self.category, points=points)


class VoteModelRulesTests(VotingTestCase):
    def assert_vote_rejected_on(self, field, nominee, points):
        vote = Vote(user=self.voter, nominee=nominee, category=self.category, points=points)
        with self.assertRaises(ValidationError) as raised:
            vote.clean()
        self.assertIn(field, raised.exception.message_dict)

    def test_rejects_vote_when_category_not_open(self):
        self.set_category_voting_status(CategoryVotingStatus.CLOSED)
        self.assert_vote_rejected_on('__all__', self.first_nominee, VotingPointChoice.ONE_POINT)

    def test_rejects_nominee_not_running_in_category(self):
        self.assert_vote_rejected_on('nominee', self.outsider_nominee, VotingPointChoice.ONE_POINT)

    def test_rejects_repeated_nominee(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.assert_vote_rejected_on('nominee', self.first_nominee, VotingPointChoice.TWO_POINTS)

    def test_rejects_repeated_points(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.assert_vote_rejected_on('points', self.second_nominee, VotingPointChoice.ONE_POINT)

    def test_rejects_fourth_vote(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.cast_vote(self.voter, self.second_nominee, VotingPointChoice.TWO_POINTS)
        self.cast_vote(self.voter, self.third_nominee, VotingPointChoice.FOUR_POINTS)
        fourth_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Fourth')
        self.category.nominees.add(fourth_nominee)
        self.assert_vote_rejected_on('__all__', fourth_nominee, VotingPointChoice.ONE_POINT)


class CategoryVoteEndpointTests(VotingTestCase):
    def vote_url(self):
        return f'/api/v1/voting/categories/{self.category.id}/vote/'

    def test_creates_vote_for_request_user(self):
        self.client.force_authenticate(self.voter)
        response = self.client.post(
            self.vote_url(),
            {'nominee': self.first_nominee.id, 'points': VotingPointChoice.FOUR_POINTS, 'user': self.other_voter.id},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Vote.objects.filter(user=self.voter, nominee=self.first_nominee).exists())
        self.assertFalse(Vote.objects.filter(user=self.other_voter).exists())

    def test_rejects_nominee_not_running_in_category(self):
        self.client.force_authenticate(self.voter)
        response = self.client.post(
            self.vote_url(), {'nominee': self.outsider_nominee.id, 'points': VotingPointChoice.ONE_POINT}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nominee', response.data)

    def test_rejects_vote_when_category_closed(self):
        self.set_category_voting_status(CategoryVotingStatus.CLOSED)
        self.client.force_authenticate(self.voter)
        response = self.client.post(
            self.vote_url(), {'nominee': self.first_nominee.id, 'points': VotingPointChoice.ONE_POINT}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_vote_before_voting_unlock(self):
        self.lock_voting()
        self.client.force_authenticate(self.voter)
        response = self.client.post(
            self.vote_url(), {'nominee': self.first_nominee.id, 'points': VotingPointChoice.ONE_POINT}
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_rejects_anonymous_vote(self):
        response = self.client.post(
            self.vote_url(), {'nominee': self.first_nominee.id, 'points': VotingPointChoice.ONE_POINT}
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class VoteOwnershipEndpointTests(VotingTestCase):
    def test_lists_only_own_votes(self):
        own_vote = self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.cast_vote(self.other_voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.client.force_authenticate(self.voter)
        response = self.client.get('/api/v1/voting/votes/')
        self.assertEqual([vote['id'] for vote in response.data], [own_vote.id])

    def test_cannot_delete_vote_of_other_user(self):
        other_vote = self.cast_vote(self.other_voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.client.force_authenticate(self.voter)
        response = self.client.delete(f'/api/v1/voting/votes/{other_vote.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Vote.objects.filter(id=other_vote.id).exists())

    def test_cannot_delete_vote_once_category_closed(self):
        own_vote = self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.set_category_voting_status(CategoryVotingStatus.CLOSED)
        self.client.force_authenticate(self.voter)
        response = self.client.delete(f'/api/v1/voting/votes/{own_vote.id}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Vote.objects.filter(id=own_vote.id).exists())

    def test_cannot_bulk_delete_vote_of_other_user(self):
        other_vote = self.cast_vote(self.other_voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.client.force_authenticate(self.voter)
        response = self.client.delete(f'/api/v1/voting/votes/bulk-delete/?ids[]={other_vote.id}')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Vote.objects.filter(id=other_vote.id).exists())


class CategoryResultsEndpointTests(VotingTestCase):
    def results_url(self):
        return f'/api/v1/voting/categories/{self.category.id}/results/'

    def test_ranks_every_nominee_by_points(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.cast_vote(self.voter, self.second_nominee, VotingPointChoice.FOUR_POINTS)
        self.cast_vote(self.other_voter, self.second_nominee, VotingPointChoice.TWO_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        response = self.client.get(self.results_url())
        ranking = [(entry['nominee']['id'], entry['total_points']) for entry in response.data['nominees']]
        self.assertEqual(
            ranking, [(self.second_nominee.id, 6), (self.first_nominee.id, 1), (self.third_nominee.id, 0)]
        )

    def test_hides_results_while_category_open(self):
        self.client.force_authenticate(self.voter)
        response = self.client.get(self.results_url())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_rejects_anonymous_request_while_category_open(self):
        response = self.client.get(self.results_url())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
