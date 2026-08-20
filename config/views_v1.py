from django.conf import settings
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .auth_v1 import set_jwt_cookies
from rest_framework.views import APIView


class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            access_token = response.data.get('access')
            refresh_token = response.data.get('refresh')

            # Clean response body data for security
            response.data = {"message": "Login successful"}

            # Attach HttpOnly cookies
            response = set_jwt_cookies(response, access_token, refresh_token)
        return response


class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        # Extract refresh token from cookie if not in request body
        refresh_token = request.COOKIES.get(
            settings.SIMPLE_JWT['AUTH_COOKIE_REFRESH'])
        if refresh_token and 'refresh' not in request.data:
            request.data['refresh'] = refresh_token

        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            access_token = response.data.get('access')
            # Only if ROTATE_REFRESH_TOKENS=True
            refresh_token = response.data.get('refresh')

            response.data = {"message": "Token refresh successful"}
            response = set_jwt_cookies(response, access_token, refresh_token)
        return response


class LogoutView(APIView):
    """Logout view for httponly cookie wipe from client browser"""

    def post(self, request):
        response = Response({"message": "Logout successful"})
        response.delete_cookie(
            settings.SIMPLE_JWT['AUTH_COOKIE'], path=settings.SIMPLE_JWT['AUTH_COOKIE_PATH'])
        response.delete_cookie(
            settings.SIMPLE_JWT['AUTH_COOKIE_REFRESH'], path=settings.SIMPLE_JWT['AUTH_COOKIE_PATH'])
        return response
