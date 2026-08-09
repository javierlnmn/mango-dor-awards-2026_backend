from django.db import models
from django.db.models import Count, Sum
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from categories.models import Category
from common.permissions import WinnersRevealDateNotPassedPermission, WinnersRevealDatePassedPermission
from nominees.models import Nominee

from .models import Vote
from .serializers import CategoryVotingRankingSerializer, VotingSerializer


class VoteViewSet(
    viewsets.GenericViewSet,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
):
    serializer_class = VotingSerializer
    permission_classes = [WinnersRevealDateNotPassedPermission, IsAuthenticated]
    queryset = Vote.objects.all()

    def destroy(self, request, *args, **kwargs):
        vote = self.get_object()
        if vote.user != request.user:
            raise PermissionDenied()
        return super().destroy(request, *args, **kwargs)

    @action(
        detail=False,
        methods=['delete'],
        url_path='bulk-delete',
        permission_classes=[WinnersRevealDateNotPassedPermission, IsAuthenticated],
    )
    def bulk_delete(self, request, *args, **kwargs):
        vote_ids = request.query_params.getlist('ids[]', [])
        if not vote_ids:
            raise ValidationError({'detail': 'Vote IDs are required.'})

        votes = Vote.objects.filter(id__in=vote_ids, user=request.user)
        if votes.count() != len(vote_ids):
            raise ValidationError({'detail': 'Some votes were not found.'})

        votes.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryVotingViewSet(viewsets.GenericViewSet):
    queryset = Category.objects.all()
    serializer_class = VotingSerializer
    permission_classes = [WinnersRevealDateNotPassedPermission, IsAuthenticated]

    @action(
        detail=True,
        methods=['get'],
        url_path='progress',
        permission_classes=[WinnersRevealDateNotPassedPermission, IsAuthenticated],
        serializer_class=VotingSerializer,
    )
    def user_voting_progress(self, request, pk=None, *args, **kwargs):
        category = self.get_object()
        votes = category.votes.filter(user=request.user)
        serializer = self.get_serializer(votes, many=True)
        return Response(serializer.data)

    @action(
        detail=True,
        methods=['post'],
        url_path='vote',
        permission_classes=[WinnersRevealDateNotPassedPermission, IsAuthenticated],
        serializer_class=VotingSerializer,
    )
    def vote(self, request, pk=None, *args, **kwargs):
        category = self.get_object()
        payload = request.data.copy()
        payload['category'] = category.id
        payload['user'] = request.user.id
        serializer = self.get_serializer(data=payload)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=True,
        methods=['get'],
        url_path='results',
        permission_classes=[WinnersRevealDatePassedPermission],
        serializer_class=CategoryVotingRankingSerializer,
    )
    def results(self, request, pk=None, *args, **kwargs):
        category = self.get_object()

        nominees_with_votes = (
            Nominee.objects.filter(votes__category=category)
            .annotate(
                total_votes=Count('votes', filter=models.Q(votes__category=category)),
                total_points=Sum('votes__points', filter=models.Q(votes__category=category)),
            )
            .order_by('-total_points', '-total_votes')
        )

        serializer_data = {
            'category': category,
            'nominees': [
                {
                    'nominee': nominee,
                    'total_votes': nominee.total_votes or 0,
                    'total_points': nominee.total_points or 0,
                }
                for nominee in nominees_with_votes
            ],
        }

        serializer = self.get_serializer(serializer_data)
        return Response(serializer.data)
