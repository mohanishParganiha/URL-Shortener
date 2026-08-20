from django.conf import settings
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.authentication import CSRFCheck
from rest_framework import exceptions
from rest_framework_simplejwt.tokens import Token


class CustomJWTAuthentication(JWTAuthentication):
    def authenticate(self, request: Request):
        header = self.get_header(request)

        if header is None:
            raw_token = request.COOKIES.get(
                settings.SIMPLE_JWT['AUTH_COOKIE']) or None
        else:
            raw_token = self.get_raw_token(header)

        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        return self.get_user(validated_token), validated_token


def set_jwt_cookies(response, access_token, refresh_token=None):
    cookie_settings = settings.SIMPLE_JWT

    # set access token cookie
    response.set_cookie(
        key=cookie_settings['AUTH_COOKIE'],
        value=access_token,
        expires=cookie_settings['ACCESS_TOKEN_LIFETIME'],
        secure=cookie_settings['AUTH_COOKIE_SECURE'],
        httponly=cookie_settings['AUTH_COOKIE_HTTP_ONLY'],
        samesite=cookie_settings['AUTH_COOKIE_SAMESITE'],
        path=cookie_settings['AUTH_COOKIE_PATH'],
        # domain=cookie_settings['AUTH_COOKIE_DOMAIN'],
    )

    # set refresh token cookie if provided
    if refresh_token:
        response.set_cookie(
            key=cookie_settings['AUTH_COOKIE_REFRESH'],
            value=refresh_token,
            expires=cookie_settings['REFRESH_TOKEN_LIFETIME'],
            secure=cookie_settings['AUTH_COOKIE_SECURE'],
            httponly=cookie_settings['AUTH_COOKIE_HTTP_ONLY'],
            samesite=cookie_settings['AUTH_COOKIE_SAMESITE'],
            path=cookie_settings['AUTH_COOKIE_PATH'],
            # domain=cookie_settings['AUTH_COOKIE_DOMAIN'],
        )
    return response
