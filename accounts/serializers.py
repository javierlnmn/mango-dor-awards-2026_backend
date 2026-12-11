from rest_framework import serializers

from .models import CustomUser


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
