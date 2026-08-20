from django.shortcuts import render, redirect
from .serializers import UserRegisterSerializer, UserSerializer, URLSerializer, URLEntryClickLogSerializer
from django.contrib.auth import get_user_model
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.response import Response
from .models import URL, URLEntryClickLog
from rest_framework.decorators import action
User = get_user_model()

# Create your views here.


class Login:
    permission_classes = []
    ...


class Logout:
    permission_classes = []
    ...


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()

    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserRegisterSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer_class()(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        read_serializer = UserSerializer(user)
        return Response(
            read_serializer.data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['get'])
    def me(self, request):
        return Response(UserSerializer(request.user).data)


class URLViewSet(viewsets.ModelViewSet):
    queryset = URL.objects.all()
    serializer_class = URLSerializer

    lookup_field = 'short_code'

    def get_permissions(self):
        """
        allows user to redirect without being authenticated.
        """
        if self.action == 'retrieve':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """
        Ensures authenticated users can only view or manage their own codes,
        but allows the public 'retrieve' action to look up any valid code.
        """
        if self.action == 'retrieve':
            return URL.objects.all()
        return URL.objects.filter(user=self.request.user)

    def retrieve(self, request, *args, **kwargs):

        instance = self.get_object()

        URLEntryClickLog.objects.create(
            short_code=instance
        )

        return redirect(instance.base_url)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class URLEntryClickLogViewSet(viewsets.ModelViewSet):
    queryset = URLEntryClickLog.objects.all()
    serializer_class = URLEntryClickLogSerializer
    permission_classes = [IsAuthenticated]
