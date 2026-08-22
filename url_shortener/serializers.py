from rest_framework import serializers
from .models import UserManager, URL, URLEntryClickLog
from django.contrib.auth import get_user_model
from services_v1.base62_encoder_service_v1 import generate_short_code
from django.db import transaction, IntegrityError
import os

User = get_user_model()


class UserRegisterSerializer(serializers.ModelSerializer):
    """Serializer for user register"""
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'username', 'password']

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user model"""
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'is_staff', 'is_superuser', 'date_created'
        ]
        read_only_fields = [
            'id', 'is_staff', 'is_superuser', 'date_created'
        ]


MAX_RETRIES = int(os.environ.get('MAX_RETRIES', 5))


class URLSerializer(serializers.ModelSerializer):
    """Serializer for url model"""
    base_url = serializers.URLField(allow_null=False, required=True)
    user = serializers.SlugRelatedField(
        slug_field='username',
        read_only=True
    )

    class Meta:
        model = URL
        fields = '__all__'
        read_only_fields = [
            'id', 'short_code', 'date_created'
        ]

    def validate(self, attrs):
        if URL.objects.filter(base_url=attrs['base_url']).exists():
            raise serializers.ValidationError(
                {'base_url': 'This URL has already been shortened.'}
            )
        return attrs

    def create(self, validated_data):
        for _ in range(MAX_RETRIES):
            validated_data['short_code'] = generate_short_code(length=6)
            try:
                with transaction.atomic():
                    return URL.objects.create(**validated_data)
            except IntegrityError:
                continue
        raise serializers.ValidationError(
            {'short_code': 'Could not generate a unique short code. Try again.'}
        )


class URLEntryClickLogSerializer(serializers.ModelSerializer):
    """URL entry click log serializer"""
    short_code = serializers.SlugRelatedField(
        slug_field='short_code',
        read_only=True
    )

    class Meta:
        model = URLEntryClickLog
        fields = ['id', 'short_code', 'click_time']
        read_only_fields = ['id', 'short_code', 'click_time']
