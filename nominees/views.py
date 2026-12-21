from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from categories.models import CategoryVotingStatus

from .models import Nominee
from .serializers import NomineeImageWriteSerializer, NomineeSerializer, NomineeWriteSerializer


class NomineeViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    queryset = Nominee.objects.order_by('type', 'name').prefetch_related(
        'person_details', 'moment_details__people', 'image_details__people'
    )

    def get_serializer_class(self):
        if self.action in ('list', 'retrieve'):
            return NomineeSerializer
        return NomineeWriteSerializer

    def perform_destroy(self, instance):
        if instance.categories.exclude(voting_status=CategoryVotingStatus.LOCKED).exists():
            raise ValidationError('No se puede eliminar un nominado de una categoría que ya está en directo.')
        instance.delete()

    @action(detail=True, methods=['put'], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        nominee = self.get_object()
        serializer = NomineeImageWriteSerializer(nominee, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(NomineeSerializer(nominee, context={'request': request}).data)
