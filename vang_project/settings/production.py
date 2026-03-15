from .base import *

# يمنع منعا باتا تفعيل الـ Debug في الإنتاج
DEBUG = False

# الدومين الفعلي للبلدية أو الخادم
ALLOWED_HOSTS =['beredskap.vang.kommune.no', 'your-production-ip']

# إعدادات الحماية المتقدمة (Security)
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True