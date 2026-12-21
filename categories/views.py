from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from .models import Category
from .serializers import (
    CategoryImageSerializer,
    CategoryOrderSerializer,
    CategorySerializer,
    CategoryWriteSerializer,
)

READ_ACTIONS = ('list', 'retrieve')


class CategoryViewSet(viewsets.ModelViewSet):
    def get_permissions(self):
        if self.action in READ_ACTIONS:
            return [AllowAny()]
        return [IsAdminUser()]

    def get_serializer_class(self):
        if self.action in READ_ACTIONS:
            return CategorySerializer
        return CategoryWriteSerializer

    def get_queryset(self):
        return Category.visible_to(self.request.user).prefetch_related(
            'nominees__moment_details__people',
            'nominees__image_details__people',
            'nominees__person_details',
        )

    def perform_destroy(self, instance):
        try:
            instance.ensure_editable()
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict)
        instance.delete()

    @action(detail=False, methods=['put'])
    def order(self, request):
        serializer = CategoryOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            Category.reorder(serializer.validated_data['categories'])
        except DjangoValidationError as error:
            raise ValidationError(error.message_dict)
        return Response(CategorySerializer(self.get_queryset(), many=True, context={'request': request}).data)

    @action(detail=True, methods=['put'], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        serializer = CategoryImageSerializer(
            self.get_object(), data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
