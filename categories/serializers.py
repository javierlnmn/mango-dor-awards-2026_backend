from rest_framework import serializers

from nominees.serializers import NomineeSerializer

from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    nominees = NomineeSerializer(many=True, read_only=True)

    class Meta:
        model = Category
        fields = '__all__'
