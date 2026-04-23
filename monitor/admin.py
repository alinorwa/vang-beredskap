# app/monitor/admin.py
from django.contrib import admin
from .models import MountainStatus
from .tasks import process_volunteer_alerts

@admin.register(MountainStatus)
class MountainStatusAdmin(admin.ModelAdmin):
    # 🌟 تم تنظيف القائمة وإزالة الأزرار
    list_display = ('alert_level', 'movement_speed_cm', 'last_updated')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # تشغيل التنبيهات فوراً عند التعديل اليدوي
        try:
            process_volunteer_alerts.delay(obj.alert_level)
        except AttributeError:
            process_volunteer_alerts(obj.alert_level)

