from rest_framework import serializers

from categories.models import Category, CategoryVotingStatus
from nominees.models import Nominee
from nominees.serializers import NomineeLiteSerializer, NomineeSerializer

from .models import Vote


class BallotPickSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vote
        fields = ('nominee', 'points')


class CategoryBoardSerializer(serializers.ModelSerializer):
    voter_count = serializers.SerializerMethodField()
    tally = serializers.SerializerMethodField()
    user_votes = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ('voting_status', 'voter_count', 'tally', 'user_votes')

    def get_voter_count(self, category):
        return category.count_voters()

    def get_tally(self, category):
        is_revealed = category.voting_status == CategoryVotingStatus.REVEALED
        return [
            {
                'nominee': nominee.id if is_revealed else None,
                'total_points': nominee.total_points,
                'total_votes': nominee.total_votes,
            }
            for nominee in category.rank_nominees()
        ]

    def get_user_votes(self, category):
        user = self.context['request'].user
        if not user.is_authenticated:
            return []
        return BallotPickSerializer(category.votes.filter(user=user), many=True).data


class TallyEntrySerializer(serializers.Serializer):
    nominee = serializers.IntegerField(source='id')
    total_points = serializers.IntegerField()
    total_votes = serializers.IntegerField()


class CategorySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class NomineeSummarySerializer(serializers.ModelSerializer):
    thumbnail = serializers.ImageField(read_only=True)

    class Meta:
        model = Nominee
        fields = ('id', 'type', 'name', 'image', 'thumbnail')


class RankingEntrySerializer(serializers.Serializer):
    nominee = NomineeSummarySerializer()
    place = serializers.IntegerField()
    total_points = serializers.IntegerField()
    total_votes = serializers.IntegerField()


class CategoryResultsSerializer(serializers.ModelSerializer):
    thumbnail = serializers.ImageField(read_only=True)
    ranking = RankingEntrySerializer(many=True, read_only=True)

    class Meta:
        model = Category
        exclude = ('nominees',)


class PodiumFinishSerializer(serializers.Serializer):
    category = CategorySummarySerializer()
    place = serializers.IntegerField()
    via = NomineeLiteSerializer(allow_null=True)


class NomineeResultsSerializer(NomineeSerializer):
    categories = CategorySummarySerializer(many=True, read_only=True)
    podium_finishes = PodiumFinishSerializer(many=True, read_only=True)


class ResultsSerializer(serializers.Serializer):
    categories = CategoryResultsSerializer(many=True)
    nominees = NomineeResultsSerializer(many=True)


class LiveVotingSerializer(serializers.Serializer):
    voting_unlock_datetime = serializers.DateTimeField(allow_null=True)
    is_voting_unlocked = serializers.BooleanField()
    live_category_id = serializers.IntegerField(allow_null=True)
    is_gala_finished = serializers.BooleanField()
    category_count = serializers.IntegerField()
