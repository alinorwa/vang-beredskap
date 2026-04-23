from .base import *

# في التطوير، نريد رؤية الأخطاء
DEBUG = True

ALLOWED_HOSTS =['*']
# ALLOWED_HOSTS =['localhost', '127.0.0.1', '0.0.0.0']

# يمكن إضافة أدوات مساعدة للتطوير مثل Django Debug Toolbar هنا


# 🌟 (السطر السحري الجديد): إخبار نظام الحماية بالوثوق بطلبات Ngrok
CSRF_TRUSTED_ORIGINS =[
    'https://*.ngrok-free.app', 
    'https://*.ngrok-free.dev',
    'https://*.ngrok.io'
]