from django.conf import settings
from google.auth.transport import requests
from google.oauth2 import id_token
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import CustomUser, EmailWhitelist
from .serializers import CustomUserSerializer, EmailWhitelistBatchWriteSerializer, EmailWhitelistSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = CustomUserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class EmailWhitelistViewSet(
    mixins.ListModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    permission_classes = [IsAdminUser]
    queryset = EmailWhitelist.objects.order_by('email')
    serializer_class = EmailWhitelistSerializer

    def create(self, request):
        serializer = EmailWhitelistBatchWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        added_emails, skipped_emails = EmailWhitelist.add_emails(serializer.validated_data['emails'])
        return Response(
            {'added_emails': added_emails, 'skipped_emails': skipped_emails},
            status=status.HTTP_201_CREATED,
        )

    def perform_update(self, serializer):
        whitelisted_email = serializer.instance
        is_staff = serializer.validated_data.get('is_staff', whitelisted_email.is_staff)
        is_own_email = whitelisted_email.email.lower() == self.request.user.username.lower()
        if is_own_email and not is_staff:
            raise ValidationError({'is_staff': 'No puedes quitarte tus propios permisos de administrador.'})
        whitelisted_email.change_staff_access(is_staff)


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({**serializer.validated_data, 'user': CustomUserSerializer(serializer.user).data})


class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        refresh_token = request.data.get('refresh_token')
        if not refresh_token:
            return Response({'error': 'Refresh token is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)


class GoogleAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get('credential')
        if not token:
            return Response({'error': 'Missing token'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user_data = id_token.verify_oauth2_token(
                token, requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
            )
        except ValueError:
            return Response({'error': 'Invalid Google token'}, status=status.HTTP_403_FORBIDDEN)

        email = user_data.get('email')

        whitelisted_email = EmailWhitelist.find_by_email(email)
        if whitelisted_email is None:
            return Response({'error': 'Lo sentimos, no tienes acceso'}, status=status.HTTP_403_FORBIDDEN)

        first_name = user_data.get('given_name', '')
        last_name = user_data.get('family_name', '')

        user, _ = CustomUser.objects.get_or_create(
            username=email,
            defaults={
                'first_name': first_name,
                'last_name': last_name,
                'is_staff': whitelisted_email.is_staff,
            },
        )
        user_serializer = CustomUserSerializer(user)

        token = RefreshToken.for_user(user)

        return Response(
            {
                'user': user_serializer.data,
                'access': str(token.access_token),
                'refresh': str(token),
            },
            status=status.HTTP_200_OK,
        )
