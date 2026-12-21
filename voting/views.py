from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from categories.models import Category, CategoryVotingStatus
from common.models import SiteParameters
from nominees.models import Nominee

from .models import Vote
from .serializers import (
    BallotPickSerializer,
    CategoryBoardSerializer,
    LiveVotingSerializer,
    ResultsSerializer,
)


class LiveVotingView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        site_parameters = SiteParameters.load()
        live_category = Category.get_live_category()
        serializer = LiveVotingSerializer(
            {
                'voting_unlock_datetime': site_parameters.voting_unlock_datetime,
                'is_voting_unlocked': site_parameters.is_voting_unlocked,
                'live_category_id': live_category.id if live_category else None,
                'is_gala_finished': Category.is_gala_finished(),
                'category_count': Category.objects.count(),
            }
        )
        return Response(serializer.data)


PODIUM_SIZE = 3


class ResultsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not Category.is_gala_finished():
            raise PermissionDenied('Los resultados se publican cuando termina la gala.')
        categories = list(Category.objects.all())
        nominees = list(
            Nominee.featured_in_categories().prefetch_related(
                'categories', 'person_details', 'moment_details__people', 'image_details__people'
            )
        )
        for category in categories:
            category.ranking = self.rank_category(category)
        self.assign_podium_finishes(categories, nominees)

        serializer = ResultsSerializer(
            {'categories': categories, 'nominees': nominees}, context={'request': request}
        )
        return Response(serializer.data)

    @staticmethod
    def rank_category(category):
        ranked_nominees = list(category.rank_nominees())
        return [
            {
                'nominee': nominee,
                'place': 1 + sum(other.total_points > nominee.total_points for other in ranked_nominees),
                'total_points': nominee.total_points,
                'total_votes': nominee.total_votes,
            }
            for nominee in ranked_nominees
        ]

    @staticmethod
    def assign_podium_finishes(categories, nominees):
        nominees_by_id = {nominee.id: nominee for nominee in nominees}
        for nominee in nominees:
            nominee.podium_finishes = []

        for category in categories:
            for entry in category.ranking:
                if entry['place'] > PODIUM_SIZE or entry['total_points'] == 0:
                    continue
                nominee = nominees_by_id[entry['nominee'].id]
                nominee.podium_finishes.append({'category': category, 'place': entry['place'], 'via': None})
                for person in nominee.get_linked_people():
                    nominees_by_id[person.id].podium_finishes.append(
                        {'category': category, 'place': entry['place'], 'via': nominee}
                    )


class CategoryVotingViewSet(viewsets.GenericViewSet):
    serializer_class = CategoryBoardSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Category.visible_to(self.request.user)

    @action(detail=True, methods=['get'])
    def board(self, request, pk=None):
        return Response(self.get_serializer(self.get_object()).data)

    @action(detail=True, methods=['put'], permission_classes=[IsAuthenticated])
    def ballot(self, request, pk=None):
        category = self.get_object()
        picks_serializer = BallotPickSerializer(data=request.data, many=True)
        picks_serializer.is_valid(raise_exception=True)

        try:
            Vote.replace_ballot(request.user, category, picks_serializer.validated_data)
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict)

        return Response(self.get_serializer(category).data)

    @action(detail=True, methods=['post'], url_path='open', permission_classes=[IsAdminUser])
    def open_voting(self, request, pk=None):
        return self.move_category_to(CategoryVotingStatus.OPEN)

    @action(detail=True, methods=['post'], url_path='close', permission_classes=[IsAdminUser])
    def close_voting(self, request, pk=None):
        return self.move_category_to(CategoryVotingStatus.CLOSED)

    @action(detail=True, methods=['post'], url_path='reveal', permission_classes=[IsAdminUser])
    def reveal_results(self, request, pk=None):
        return self.move_category_to(CategoryVotingStatus.REVEALED)

    def move_category_to(self, new_voting_status):
        category = self.get_object()
        try:
            category.move_to_voting_status(new_voting_status)
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict)

        return Response(self.get_serializer(category).data)
