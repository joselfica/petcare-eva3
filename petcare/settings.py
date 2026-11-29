"""
============================================================================
Configuración del proyecto Django — PetCare EVA3
----------------------------------------------------------------------------
Archivo: petcare/settings.py
Propósito:
    Centraliza la configuración del proyecto Django: rutas base, apps
    instaladas, middleware, conexión a PostgreSQL, internacionalización,
    archivos estáticos, autenticación y parámetros de Django REST Framework.

Convenciones:
    - Valores sensibles (SECRET_KEY, credenciales BD) se leen desde
      variables de entorno mediante `python-decouple`.
    - `.env` (no versionado) contiene valores reales.
    - `.env.example` (versionado) sirve como plantilla.
============================================================================
"""

from pathlib import Path
from datetime import timedelta
from decouple import config, Csv

# ============================================================================
# RUTAS BASE
# ============================================================================
BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================================
# SEGURIDAD
# ============================================================================
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())

# CORS — Actividad 1 EVA4
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', cast=Csv(), default='')
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', cast=Csv(), default='')

# Si usas cookies cross-origin (SessionAuth desde el navegador), activa:
# CORS_ALLOW_CREDENTIALS = True


# ============================================================================
# BASE DE DATOS — PostgreSQL
# ============================================================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME':     config('DB_NAME'),
        'USER':     config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST':     config('DB_HOST', default='localhost'),
        'PORT':     config('DB_PORT', default='5432'),
    }
}


# ============================================================================
# APLICACIONES INSTALADAS
# ============================================================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_extensions',

    # Terceros
    'rest_framework',
    'corsheaders',                 # === NUEVO: CORS para frontend desacoplado ===

    # Proyecto
    'clinica',
]


# ============================================================================
# MIDDLEWARE
# ----------------------------------------------------------------------------
# Orden crítico: CorsMiddleware ANTES de CommonMiddleware.
# Security → Session → Common → CORS → CSRF → Auth → Messages → XFrame.
# ============================================================================
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',           # === NUEVO ===
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# ============================================================================
# URLS Y WSGI
# ============================================================================
ROOT_URLCONF = 'petcare.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'petcare.wsgi.application'


# ============================================================================
# VALIDACIÓN DE CONTRASEÑAS
# ============================================================================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ============================================================================
# HASHERS DE CONTRASEÑAS — Actividad 3 EVA 4
# ----------------------------------------------------------------------------
# Argon2id es el estándar recomendado por OWASP (2024) para almacenar
# contraseñas: resistente a ataques con GPU/ASIC, configurable en memoria,
# tiempo e hilos. Se deja PBKDF2 al final como fallback para que Django
# pueda seguir verificando hashes antiguos si existieran.
#
# Orden de verificación: Django prueba cada hasher en orden. Solo el
# primero se usa para CREAR hashes nuevos; los demás se usan para
# VERIFICAR hashes existentes (y migrarlos automáticamente al primero
# cuando el usuario inicia sesión).
# ============================================================================
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',   # ← crear nuevos
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',   # ← verificar viejos
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.BCryptSHA256PasswordHasher',
]


# ============================================================================
# INTERNACIONALIZACIÓN (Chile)
# ============================================================================
LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True


# ============================================================================
# ARCHIVOS ESTÁTICOS Y MEDIA
# ============================================================================
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ============================================================================
# AUTENTICACIÓN — LOGIN / LOGOUT
# ============================================================================
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/'


# ============================================================================
# DJANGO REST FRAMEWORK
# ----------------------------------------------------------------------------
# Autenticación principal y única: JWT (stateless).
#
# Se eliminó SessionAuthentication y BasicAuthentication porque:
#   1. SessionAuthentication obliga a validar CSRF en cada POST/PUT/DELETE,
#      lo que rompe el flujo con frontend desacoplado que envía Bearer tokens.
#   2. BasicAuthentication envía credenciales en cada request, lo que es
#      incompatible con el diseño de API Gateway + JWT de EVA 4.
#
# La Browsable API de DRF sigue funcionando para GET con JWT, pero si
# se necesita navegar y hacer POST desde el navegador, se puede habilitar
# SessionAuthentication SOLO en vistas específicas (no globalmente).
# ============================================================================
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}


# ============================================================================
# SIMPLE JWT — tiempos parametrizados
# ============================================================================
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME':  timedelta(minutes=config('ACCESS_TOKEN_LIFETIME_MIN', default=60, cast=int)),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=config('REFRESH_TOKEN_LIFETIME_DAYS', default=1, cast=int)),
    'ROTATE_REFRESH_TOKENS':  True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}


# ============================================================================
# CLAVE PRIMARIA POR DEFECTO
# ============================================================================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ============================================================================
# SEGURIDAD DE SESIONES
# ============================================================================
SESSION_COOKIE_AGE = 3600  # 60 minutos
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True