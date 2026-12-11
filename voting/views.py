from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from categories.models import Category
from common.permissions import WinnersRevealDateNotPassedPermission, WinnersRevealDatePassedPermission

from .serializers import CategoryVotingRankingSerializer, VotingSerializer


class VoteViewSet(
    viewsets.GenericViewSet,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
):
    serializer_class = VotingSerializer
    permission_classes = [WinnersRevealDateNotPassedPermission, IsAuthenticated]

    def get_queryset(self):
        return self.request.user.votes.all()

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

        votes = self.get_queryset().filter(id__in=vote_ids)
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
        serializer = self.get_serializer(
            data=request.data,
            context={'request': request, 'category': category},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, category=category)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=['get'],
        url_path='results',
        permission_classes=[WinnersRevealDatePassedPermission],
        serializer_class=CategoryVotingRankingSerializer,
    )
    def results(self, request, pk=None, *args, **kwargs):
        category = self.get_object()
        votes_in_category = Q(votes__category=category)

        ranked_nominees = category.nominees.annotate(
            total_votes=Count('votes', filter=votes_in_category),
            total_points=Coalesce(Sum('votes__points', filter=votes_in_category), 0),
        ).order_by('-total_points', '-total_votes')

        serializer = self.get_serializer(
            {
                'category': category,
                'nominees': [
                    {
                        'nominee': nominee,
                        'total_votes': nominee.total_votes,
                        'total_points': nominee.total_points,
                    }
                    for nominee in ranked_nominees
                ],
            }
        )
        return Response(serializer.data)
