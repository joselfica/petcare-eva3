"""
============================================================================
Enrutamiento raíz del proyecto — PetCare EVA3
----------------------------------------------------------------------------
Archivo: petcare/urls.py
    - /admin/                 → Django Admin
    - /accounts/login/        → Login (template propio)
    - /accounts/logout/       → Logout (template propio)
    - /api/token/             → Emisión de JWT (access + refresh)
    - /api/token/refresh/     → Renovación de access token
    - /api/token/verify/      → Verificación de token
    - /api/                   → ViewSets DRF de `clinica` (clinica/api_urls.py)
    - /                       → Vistas HTML de `clinica` (clinica/urls.py)
============================================================================
"""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    path('accounts/login/',  auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(template_name='registration/logged_out.html'), name='logout'),

    path('api/token/',         TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(),    name='token_refresh'),
    path('api/token/verify/',  TokenVerifyView.as_view(),     name='token_verify'),

    path('api/', include('clinica.api_urls')),   # solo ViewSets DRF
    path('',     include('clinica.urls')),       # solo HTML (namespace clinica)
]