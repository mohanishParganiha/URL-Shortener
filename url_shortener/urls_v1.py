from django.urls import path, include
from . import views_v1
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView

Router = DefaultRouter()

Router.register(r'urls', views_v1.URLViewSet, basename='url-shorten')
Router.register('url-click-analytic',
                views_v1.URLEntryClickLogViewSet, basename='url-click-analytic')
Router.register('users', views_v1.UserViewSet, basename='users')

urlpatterns = [
    path('', include(Router.urls))
]
