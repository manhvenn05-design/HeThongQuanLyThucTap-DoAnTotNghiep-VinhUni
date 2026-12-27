"""
Django settings for config project.
Prepared for Vibe Coding (MVT architecture + Google Stitch UI workflow).
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / '.env')

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', '').strip()

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.getenv('DEBUG', 'False').strip().lower() in {'1', 'true', 'yes', 'on'}
# Các giá trị mẫu có trong tài liệu và .env.example: ai cũng biết nên không được dùng khi triển khai.
SECRET_KEY_MAU = {'your-secret-key-here', 'change-me', 'generate-a-private-random-key'}
if not SECRET_KEY or SECRET_KEY.lower() in SECRET_KEY_MAU:
    if not DEBUG:
        raise ImproperlyConfigured("SECRET_KEY must be set to a private value when DEBUG is disabled.")
    SECRET_KEY = 'insecure-development-only-key-do-not-use-in-production'

configured_hosts = [host.strip() for host in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if host.strip()]
ALLOWED_HOSTS = ['*'] if DEBUG and '*' in configured_hosts else configured_hosts
if not DEBUG and (not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set ALLOWED_HOSTS to explicit host names when DEBUG is disabled.")


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    # core đứng trước staticfiles để lệnh runserver của core (tự chuẩn bị database dev) được dùng.
    'core.apps.CoreConfig',
    'django.contrib.staticfiles',
    # Các app nghiệp vụ chuẩn phân tầng
    'accounts.apps.AccountsConfig',
    'organization.apps.OrganizationConfig',
    'dots.apps.DotsConfig',
    'hoso.apps.HosoConfig',
    'phancong.apps.PhancongConfig',
    'detai.apps.DetaiConfig',
    'thuchien.apps.ThuchienConfig',
    'chamdiem.apps.ChamdiemConfig',
    'hethong.apps.HethongConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'accounts.middleware.BatBuocDoiMatKhauMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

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
                'core.context_processors.persona_context',
                'core.context_processors.dot_context',
                'core.context_processors.thong_bao_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# Mặc định luôn là database PHÁT TRIỂN dev.sqlite3 (mỗi máy một file riêng, không lên git).
# Database nghiệp vụ db.sqlite3 chỉ được mở khi đặt rõ DATABASE_NAME=db.sqlite3;
# khi đó migrate/flush/loaddata/seed_data bị chặn (xem core/db_an_toan.py).
database_name = os.getenv('DATABASE_NAME', '').strip()
database_path = Path(database_name) if database_name else BASE_DIR / 'dev.sqlite3'
if not database_path.is_absolute():
    database_path = BASE_DIR / database_path

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': database_path,
    }
}

# Tỷ lệ hồ sơ thực tập được chọn xác minh ngẫu nhiên (UC31).
XAC_MINH_TY_LE = 0.10


# Nhập sai mật khẩu liên tiếp đủ số lần này thì khóa tài khoản; chỉ quản trị viên mở lại được.
SO_LAN_DANG_NHAP_SAI_TOI_DA = 6


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
LANGUAGE_CODE = 'vi-vn'
TIME_ZONE = 'Asia/Ho_Chi_Minh'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images) - tiếp nhận UI từ Google Stitch
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media files
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Student evidence is kept outside MEDIA_ROOT so the DEBUG-only media route does
# not expose submissions without an authorization check.
PRIVATE_MEDIA_ROOT = Path(os.getenv('PRIVATE_MEDIA_ROOT', BASE_DIR / 'private_media'))
MINH_CHUNG_MAX_UPLOAD_BYTES = int(os.getenv('MINH_CHUNG_MAX_UPLOAD_BYTES', str(25 * 1024 * 1024)))
MINH_CHUNG_ALLOWED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.zip', '.png', '.jpg', '.jpeg', '.sql', '.txt'
}

# File Excel danh sách sinh viên Trưởng khoa tải lên.
EXCEL_IMPORT_MAX_UPLOAD_BYTES = int(os.getenv('EXCEL_IMPORT_MAX_UPLOAD_BYTES', str(5 * 1024 * 1024)))

# Tệp minh họa đề tài sinh viên gửi kèm đề xuất (ảnh, tài liệu, video ngắn). Video dài nên gửi liên kết HTTPS.
DE_TAI_TEP_MAX_UPLOAD_BYTES = int(os.getenv('DE_TAI_TEP_MAX_UPLOAD_BYTES', str(25 * 1024 * 1024)))
DE_TAI_TEP_TOI_DA = 5
DE_TAI_TEP_ALLOWED_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.webp', '.pdf', '.doc', '.docx', '.ppt', '.pptx', '.mp4'
}

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = 'home'
