from rest_framework import serializers

from categories.serializers import CategorySerializer
from nominees.serializers import NomineeLiteSerializer

from .models import Vote


class VotingSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        vote = Vote(user=self.context['request'].user, category=self.context['category'], **attrs)
        vote.clean()
        return attrs

    class Meta:
        model = Vote
        fields = '__all__'
        read_only_fields = ('user', 'category')


class NomineeVotesSummarySerializer(serializers.Serializer):
    nominee = NomineeLiteSerializer(read_only=True)
    total_votes = serializers.IntegerField(read_only=True)
    total_points = serializers.IntegerField(read_only=True)

    class Meta:
        order_by = ['-total_points', '-total_votes']


class CategoryVotingRankingSerializer(serializers.Serializer):
    category = CategorySerializer(read_only=True)
    nominees = NomineeVotesSummarySerializer(many=True, read_only=True)
