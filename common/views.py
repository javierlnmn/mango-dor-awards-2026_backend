from rest_framework import generics
from rest_framework.permissions import IsAdminUser

from .models import SiteParameters
from .serializers import SiteParametersSerializer


class SiteParametersView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = SiteParametersSerializer

    def get_object(self):
        return SiteParameters.load()
