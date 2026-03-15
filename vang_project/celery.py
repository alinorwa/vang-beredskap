import os
from celery import Celery

# توجيه Celery لاستخدام إعدادات Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'vang_project.settings.dev')

app = Celery('vang_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()



# --- إضافة المُجدول (Scheduler) هنا للتجربة ---
app.conf.beat_schedule = {
    'simulate-mountain-sensor-every-10-seconds': {
        'task': 'monitor.tasks.fetch_skutshorn_data_from_nve',
        'schedule': 10.0, # يعمل كل 10 ثواني (فقط لغرض التجربة والمحاكاة)
    },
     # 🌩️ إضافة مُجدول الطقس هنا
    'fetch-weather-every-1-minute': {
        'task': 'monitor.tasks.fetch_weather_from_yr',
        'schedule': 60.0, # يعمل كل 60 ثانية لجلب الطقس الحقيقي
    },
}