from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from categories.models import Category, CategoryVotingStatus
from common.models import SiteParameters

from .models import Vote
from .serializers import (
    BallotPickSerializer,
    CategoryBoardSerializer,
    CategoryResultsSerializer,
    LiveVotingSerializer,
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


class ResultsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not Category.is_gala_finished():
            raise PermissionDenied('Los resultados se publican cuando termina la gala.')
        categories = Category.objects.prefetch_related(
            'nominees__moment_details__people',
            'nominees__image_details__people',
            'nominees__person_details',
        )
        serializer = CategoryResultsSerializer(categories, many=True, context={'request': request})
        return Response(serializer.data)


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
