from rest_framework import serializers

from nominees.serializers import NomineeSerializer
from voting.models import VotingProgress

from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    winner = NomineeSerializer(read_only=True)
    user_voting_progress = serializers.SerializerMethodField()

    def get_user_voting_progress(self, obj):
        request = self.context.get('request')

        user = request.user

        if not user.is_authenticated:
            return None

        if hasattr(obj, 'user_votes'):
            votes = obj.user_votes
        else:
            votes = obj.votes.filter(user=user)

        if len(votes) >= 3:
            return VotingProgress.COMPLETED
        elif len(votes) > 0:
            return VotingProgress.IN_PROGRESS
        else:
            return VotingProgress.NOT_STARTED

    class Meta:
        model = Category
        fields = '__all__'
