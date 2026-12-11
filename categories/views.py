from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Category.visible_to(self.request.user).prefetch_related(
            'nominees__images',
            'nominees__moment_details__people__images',
            'nominees__person_details',
        )
