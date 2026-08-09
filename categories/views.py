from django.db.models import Prefetch
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from voting.models import Vote

from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Category.objects.prefetch_related('nominees')

        user = self.request.user
        if user.is_authenticated:
            qs = qs.prefetch_related(
                Prefetch('votes', queryset=Vote.objects.filter(user=user), to_attr='user_votes')
            )
        return qs
