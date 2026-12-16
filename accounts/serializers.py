from rest_framework import serializers

from .models import CustomUser, EmailWhitelist


class CustomUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'first_name',
            'last_name',
            'date_joined',
            'last_login',
            'is_staff',
        )
        read_only_fields = ('id', 'date_joined', 'last_login', 'is_staff')


class EmailWhitelistSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailWhitelist
        fields = ('id', 'email', 'is_staff')
        read_only_fields = ('id', 'email')


class EmailWhitelistBatchWriteSerializer(serializers.Serializer):
    emails = serializers.ListField(child=serializers.EmailField(), allow_empty=False)
