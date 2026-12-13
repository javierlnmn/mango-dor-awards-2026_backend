from django.db import transaction
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from categories.models import CategoryVotingStatus

from .models import Nominee, NomineeImage
from .serializers import NomineeMainImageSerializer, NomineeSerializer, NomineeWriteSerializer


class NomineeViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    queryset = Nominee.objects.order_by('type', 'name').prefetch_related(
        'images', 'person_details', 'moment_details__people__images'
    )

    def get_serializer_class(self):
        if self.action in ('list', 'retrieve'):
            return NomineeSerializer
        return NomineeWriteSerializer

    def perform_destroy(self, instance):
        if instance.categories.exclude(voting_status=CategoryVotingStatus.LOCKED).exists():
            raise ValidationError('Nominees of a category that is already live cannot be deleted.')
        instance.delete()

    @action(detail=True, methods=['put'], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        nominee = self.get_object()
        serializer = NomineeMainImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            nominee.images.all().delete()
            NomineeImage.objects.create(
                nominee=nominee, image=serializer.validated_data['image'], main_image=True
            )
        return Response(NomineeSerializer(self.get_object(), context={'request': request}).data)
