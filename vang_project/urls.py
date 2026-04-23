from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns =[
    path('admin/', admin.site.urls),
   # 🌟 روابط الـ PWA الأساسية (تعمل من المسار الجذري)
    path('manifest.json', TemplateView.as_view(template_name="manifest.json", content_type="application/json"), name='manifest'),
    path('sw.js', TemplateView.as_view(template_name="sw.js", content_type="application/javascript"), name='sw'),
    path('offline/', TemplateView.as_view(template_name="offline.html"), name='offline'),

    path('', include('monitor.urls')), 
]