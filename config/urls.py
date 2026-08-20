"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework import permissions, routers
from url_shortener.views_v1 import URLViewSet
from rest_framework_simplejwt.views import TokenVerifyView
from .views_v1 import CustomTokenObtainPairView, CustomTokenRefreshView, LogoutView

root_redirect_view = URLViewSet.as_view({
    'get': 'retrieve'
})

urlpatterns = [
    path('admin/', admin.site.urls),

    path('api/v1/', include('url_shortener.urls_v1')),

    path(
        'api/v1/login/', CustomTokenObtainPairView.as_view(),
        name='token_obtain_pair'),

    path(
        'api/v1/auth/refresh/',
        CustomTokenRefreshView.as_view(), name='token_refresh'),

    path(
        'api/v1/logout/', LogoutView.as_view(), name='logout'
    ),

    path('api/v1/auth/verify/', TokenVerifyView.as_view(), name='token_verify'),

    path('api/schema/v1/', SpectacularAPIView.as_view(
        api_version='v1',
        permission_classes=[permissions.AllowAny]
    ), name='schema-v1'),

    path('api/docs/v1/', SpectacularSwaggerView.as_view(
        url_name='schema-v1', permission_classes=[permissions.AllowAny]
    ), name='swagger-v1'),

    path('<str:short_code>/', root_redirect_view, name='url-redirect'),

]
