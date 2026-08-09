from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Nominee, NomineeType
from .serializers import NomineeSerializer


class NomineeViewSet(ReadOnlyModelViewSet):
    serializer_class = NomineeSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = Nominee.objects.prefetch_related(
            'images',
            'moment_details__people__images',
        ).select_related('person_details', 'moment_details')

        nominee_type = self.request.query_params.get('type')
        if nominee_type in NomineeType.values:
            qs = qs.filter(type=nominee_type)

        category = self.request.query_params.get('category')
        if category and category.isdigit():
            qs = qs.filter(categories=category)

        return qs
