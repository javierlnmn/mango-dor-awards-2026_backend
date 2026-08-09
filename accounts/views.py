from django.conf import settings
from google.auth.transport import requests
from google.oauth2 import id_token
from rest_framework import generics, permissions, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import CustomUser, EmailWhitelist
from .serializers import CustomUserSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = CustomUserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.user
        response = super().post(request, *args, **kwargs)

        if response.status_code == 200:
            response.data['user'] = CustomUserSerializer(user).data

        return response


class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.data.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
                return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
            else:
                return Response(
                    {'error': 'Refresh token is required'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        except Exception:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)


class GoogleAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get('credential') or request.data.get('token')
        if not token:
            return Response({'error': 'Missing token'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user_data = id_token.verify_oauth2_token(
                token, requests.Request(), settings.GOOGLE_OAUTH_CLIENT_ID
            )
        except ValueError:
            return Response({'error': 'Invalid Google token'}, status=status.HTTP_403_FORBIDDEN)

        email = user_data.get('email')

        if not EmailWhitelist.is_whitelisted(email):
            return Response({'error': 'Lo sentimos, no tienes acceso'}, status=status.HTTP_403_FORBIDDEN)

        first_name = user_data.get('given_name', '')
        last_name = user_data.get('family_name', '')

        user, created = CustomUser.objects.get_or_create(
            username=email,
            defaults={
                'username': email,
                'first_name': first_name,
                'last_name': last_name,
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
