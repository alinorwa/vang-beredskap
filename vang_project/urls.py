from django.contrib import admin
from django.urls import path, include

urlpatterns =[
    path('admin/', admin.site.urls),
    # ربط مسار الموقع الرئيسي بتطبيق monitor
    path('', include('monitor.urls')), 
]