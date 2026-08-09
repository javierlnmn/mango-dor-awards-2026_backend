from rest_framework import serializers

from categories.serializers import CategorySerializer
from nominees.serializers import NomineeLiteSerializer

from .models import Vote, VotingPointChoice


class VotingSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        if not attrs['category'].is_nominee_eligible(attrs['nominee']):
            raise serializers.ValidationError('This nominee is not eligible in this category')
        if Vote.objects.filter(
            category=attrs['category'], user=attrs['user'], points=attrs['points']
        ).exists():
            raise serializers.ValidationError('You have already voted for this category with this points')
        if Vote.objects.filter(
            category=attrs['category'], user=attrs['user'], nominee=attrs['nominee']
        ).exists():
            raise serializers.ValidationError('You have already voted for this nominee in this category')
        if Vote.objects.filter(category=attrs['category'], user=attrs['user']).count() >= 3:
            raise serializers.ValidationError('You have already voted 3 times in this category')
        if attrs['points'] not in [choice[0] for choice in VotingPointChoice.choices]:
            raise serializers.ValidationError('Invalid voting point')
        return attrs

    class Meta:
        model = Vote
        fields = '__all__'


class NomineeVotesSummarySerializer(serializers.Serializer):
    nominee = NomineeLiteSerializer(read_only=True)
    total_votes = serializers.IntegerField(read_only=True)
    total_points = serializers.IntegerField(read_only=True)

    class Meta:
        order_by = ['-total_points', '-total_votes']


class CategoryVotingRankingSerializer(serializers.Serializer):
    category = CategorySerializer(read_only=True)
    nominees = NomineeVotesSummarySerializer(many=True, read_only=True)
