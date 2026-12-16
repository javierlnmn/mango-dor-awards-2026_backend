from rest_framework import serializers

from .models import SiteParameters


class SiteParametersSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteParameters
        fields = ('voting_unlock_datetime',)
