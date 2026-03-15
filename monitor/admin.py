from django.contrib import admin
from .models import MountainStatus , WeatherStatus

@admin.register(MountainStatus)
class MountainStatusAdmin(admin.ModelAdmin):
    # إظهار زر المحاكاة في القائمة الرئيسية
    list_display = ('alert_level', 'movement_speed_cm', 'auto_simulation_active', 'last_updated')
    # السماح بتغيير الزر مباشرة من القائمة الخارجية بدون الدخول للتفاصيل!
    list_editable = ('auto_simulation_active',)



@admin.register(WeatherStatus)
class WeatherStatusAdmin(admin.ModelAdmin):
    list_display = ('temperature', 'condition_code', 'delay_factor', 'last_updated')    