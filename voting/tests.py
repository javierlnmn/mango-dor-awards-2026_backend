from datetime import timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from categories.models import Category, CategoryVotingStatus
from common.models import SiteParameters
from nominees.models import ImageDetails, Nominee, NomineeType

from .models import Vote, VotingPointChoice


class VotingTestCase(APITestCase):
    def setUp(self):
        SiteParameters(voting_unlock_datetime=timezone.now() - timedelta(days=1)).save()
        self.voter = CustomUser.objects.create_user(username='voter@example.com')
        self.other_voter = CustomUser.objects.create_user(username='other@example.com')
        self.admin = CustomUser.objects.create_user(username='admin@example.com', is_staff=True)
        self.first_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='First')
        self.second_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Second')
        self.third_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Third')
        self.outsider_nominee = Nominee.objects.create(type=NomineeType.PERSON, name='Outsider')
        self.category = self.create_category('TST', CategoryVotingStatus.OPEN, display_order=1)
        self.category.nominees.set([self.first_nominee, self.second_nominee, self.third_nominee])

    def create_category(self, code, voting_status, display_order=0):
        return Category.objects.create(
            code=code,
            name=code,
            nominee_type=NomineeType.PERSON,
            slug=code.lower(),
            voting_status=voting_status,
            display_order=display_order,
        )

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


class BallotEndpointTests(VotingTestCase):
    def ballot_url(self):
        return f'/api/v1/voting/categories/{self.category.id}/ballot/'

    def put_ballot(self, picks):
        return self.client.put(self.ballot_url(), picks, format='json')

    def test_replaces_previous_votes(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.client.force_authenticate(self.voter)
        response = self.put_ballot(
            [
                {'nominee': self.second_nominee.id, 'points': VotingPointChoice.FOUR_POINTS},
                {'nominee': self.first_nominee.id, 'points': VotingPointChoice.TWO_POINTS},
            ]
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ballot = set(Vote.objects.filter(user=self.voter).values_list('nominee', 'points'))
        self.assertEqual(
            ballot,
            {
                (self.second_nominee.id, VotingPointChoice.FOUR_POINTS),
                (self.first_nominee.id, VotingPointChoice.TWO_POINTS),
            },
        )

    def test_keeps_previous_votes_when_ballot_is_invalid(self):
        previous_vote = self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.client.force_authenticate(self.voter)
        response = self.put_ballot(
            [
                {'nominee': self.second_nominee.id, 'points': VotingPointChoice.ONE_POINT},
                {'nominee': self.third_nominee.id, 'points': VotingPointChoice.ONE_POINT},
            ]
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(list(Vote.objects.filter(user=self.voter)), [previous_vote])

    def test_empty_ballot_removes_votes(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.client.force_authenticate(self.voter)
        response = self.put_ballot([])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Vote.objects.filter(user=self.voter).exists())

    def test_leaves_votes_of_other_users_untouched(self):
        other_vote = self.cast_vote(self.other_voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.client.force_authenticate(self.voter)
        self.put_ballot([])
        self.assertTrue(Vote.objects.filter(id=other_vote.id).exists())

    def test_rejects_ballot_when_category_closed(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.CLOSED)
        self.client.force_authenticate(self.voter)
        response = self.put_ballot([])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Vote.objects.filter(user=self.voter).exists())

    def test_rejects_anonymous_ballot(self):
        response = self.put_ballot([])
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class BoardEndpointTests(VotingTestCase):
    def get_board(self, category):
        return self.client.get(f'/api/v1/voting/categories/{category.id}/board/')

    def cast_sample_votes(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.cast_vote(self.voter, self.second_nominee, VotingPointChoice.FOUR_POINTS)
        self.cast_vote(self.other_voter, self.second_nominee, VotingPointChoice.TWO_POINTS)

    def test_hides_nominees_in_tally_while_open(self):
        self.cast_sample_votes()
        response = self.get_board(self.category)
        self.assertEqual(
            [(entry['nominee'], entry['total_points']) for entry in response.data['tally']],
            [(None, 6), (None, 1), (None, 0)],
        )

    def test_ranks_every_nominee_once_revealed(self):
        self.cast_sample_votes()
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        response = self.get_board(self.category)
        self.assertEqual(
            [(entry['nominee'], entry['total_points']) for entry in response.data['tally']],
            [(self.second_nominee.id, 6), (self.first_nominee.id, 1), (self.third_nominee.id, 0)],
        )

    def test_counts_distinct_voters(self):
        self.cast_sample_votes()
        response = self.get_board(self.category)
        self.assertEqual(response.data['voter_count'], 2)

    def test_lists_only_own_votes(self):
        self.cast_sample_votes()
        self.client.force_authenticate(self.other_voter)
        response = self.get_board(self.category)
        self.assertEqual(
            response.data['user_votes'],
            [{'nominee': self.second_nominee.id, 'points': VotingPointChoice.TWO_POINTS}],
        )

    def test_hides_locked_category_from_voters(self):
        locked_category = self.create_category('LCK', CategoryVotingStatus.LOCKED)
        self.client.force_authenticate(self.voter)
        response = self.get_board(locked_category)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class LiveVotingEndpointTests(VotingTestCase):
    def get_live_category_id(self):
        return self.client.get('/api/v1/voting/live/').data['live_category_id']

    def test_points_to_open_category(self):
        self.create_category('REV', CategoryVotingStatus.REVEALED, display_order=0)
        self.assertEqual(self.get_live_category_id(), self.category.id)

    def test_falls_back_to_last_revealed_category(self):
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.create_category('OLD', CategoryVotingStatus.REVEALED, display_order=0)
        self.assertEqual(self.get_live_category_id(), self.category.id)

    def test_is_empty_before_any_category_opens(self):
        self.set_category_voting_status(CategoryVotingStatus.LOCKED)
        self.assertIsNone(self.get_live_category_id())

    def test_reports_gala_finished_when_every_category_is_revealed(self):
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.assertTrue(self.client.get('/api/v1/voting/live/').data['is_gala_finished'])

    def test_reports_category_count(self):
        self.create_category('NXT', CategoryVotingStatus.LOCKED, display_order=1)
        self.assertEqual(self.client.get('/api/v1/voting/live/').data['category_count'], 2)

    def test_reports_gala_running_while_a_category_is_not_revealed(self):
        self.create_category('NXT', CategoryVotingStatus.LOCKED, display_order=1)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.assertFalse(self.client.get('/api/v1/voting/live/').data['is_gala_finished'])


class ResultsEndpointTests(VotingTestCase):
    def get_results(self):
        return self.client.get('/api/v1/voting/results/')

    def test_rejects_while_gala_is_running(self):
        response = self.get_results()
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def get_podium_finishes(self, nominee):
        nominees = self.get_results().data['nominees']
        podium_finishes = next(entry['podium_finishes'] for entry in nominees if entry['id'] == nominee.id)
        return [
            (finish['category']['id'], finish['place'], finish['via'] and finish['via']['id'])
            for finish in podium_finishes
        ]

    def test_ranks_nominees_once_gala_is_finished(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.ONE_POINT)
        self.cast_vote(self.voter, self.second_nominee, VotingPointChoice.FOUR_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        ranking = self.get_results().data['categories'][0]['ranking']
        self.assertEqual(
            [(entry['nominee']['id'], entry['place'], entry['total_points']) for entry in ranking],
            [(self.second_nominee.id, 1, 4), (self.first_nominee.id, 2, 1), (self.third_nominee.id, 3, 0)],
        )

    def test_shares_place_on_tied_points(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.cast_vote(self.other_voter, self.second_nominee, VotingPointChoice.FOUR_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        ranking = self.get_results().data['categories'][0]['ranking']
        self.assertEqual([entry['place'] for entry in ranking], [1, 1, 3])

    def test_reports_podium_finish_of_a_nominee(self):
        self.cast_vote(self.voter, self.first_nominee, VotingPointChoice.FOUR_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.assertEqual(self.get_podium_finishes(self.first_nominee), [(self.category.id, 1, None)])

    def test_skips_podium_finish_without_points(self):
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.assertEqual(self.get_podium_finishes(self.first_nominee), [])

    def test_reports_podium_finish_of_people_linked_to_an_image(self):
        image = Nominee.objects.create(type=NomineeType.IMAGE, name='Foto')
        ImageDetails.objects.create(nominee=image).people.set([self.outsider_nominee])
        self.category.nominees.add(image)
        self.cast_vote(self.voter, image, VotingPointChoice.FOUR_POINTS)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        self.assertEqual(self.get_podium_finishes(self.outsider_nominee), [(self.category.id, 1, image.id)])

    def test_lists_category_nominees_once(self):
        self.create_category('NXT', CategoryVotingStatus.REVEALED).nominees.set([self.first_nominee])
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        nominee_ids = [nominee['id'] for nominee in self.get_results().data['nominees']]
        self.assertCountEqual(
            nominee_ids, [self.first_nominee.id, self.second_nominee.id, self.third_nominee.id]
        )

    def test_lists_the_categories_of_each_nominee(self):
        next_category = self.create_category('NXT', CategoryVotingStatus.REVEALED, display_order=2)
        next_category.nominees.set([self.first_nominee])
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        nominees = self.get_results().data['nominees']
        first_nominee = next(nominee for nominee in nominees if nominee['id'] == self.first_nominee.id)
        self.assertEqual(
            [category['id'] for category in first_nominee['categories']], [self.category.id, next_category.id]
        )

    def test_lists_people_linked_to_a_nominated_image(self):
        image = Nominee.objects.create(type=NomineeType.IMAGE, name='Foto')
        ImageDetails.objects.create(nominee=image).people.set([self.outsider_nominee])
        self.category.nominees.add(image)
        self.set_category_voting_status(CategoryVotingStatus.REVEALED)
        nominee_ids = [nominee['id'] for nominee in self.get_results().data['nominees']]
        self.assertIn(self.outsider_nominee.id, nominee_ids)


class VotingStatusEndpointTests(VotingTestCase):
    def post_status_action(self, category, action):
        return self.client.post(f'/api/v1/voting/categories/{category.id}/{action}/')

    def test_admin_moves_category_to_next_status(self):
        self.client.force_authenticate(self.admin)
        response = self.post_status_action(self.category, 'close')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.category.refresh_from_db()
        self.assertEqual(self.category.voting_status, CategoryVotingStatus.CLOSED)

    def test_rejects_skipping_a_status(self):
        self.client.force_authenticate(self.admin)
        response = self.post_status_action(self.category, 'reveal')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_opening_while_another_category_is_live(self):
        locked_category = self.create_category('LCK', CategoryVotingStatus.LOCKED)
        self.client.force_authenticate(self.admin)
        response = self.post_status_action(locked_category, 'open')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_voter(self):
        self.client.force_authenticate(self.voter)
        response = self.post_status_action(self.category, 'close')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
