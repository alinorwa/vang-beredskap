from django.contrib.gis import admin
from .models import Building, RiskZone , Volunteer

# استخدام GISModelAdmin لرؤية الخرائط في لوحة التحكم
@admin.register(Building)
class BuildingAdmin(admin.GISModelAdmin):
    list_display = ('name', 'population', 'needs_special_care', 'evacuation_time_mins')
    search_fields = ('name',)

@admin.register(RiskZone)
class RiskZoneAdmin(admin.GISModelAdmin):
    list_display = ('name', 'danger_level')

@admin.register(Volunteer)
class VolunteerAdmin(admin.GISModelAdmin):
    list_display = ('name', 'phone', 'vehicle_type', 'status')
    list_editable = ('status',) # لتغيير الحالة بسرعة من الخارج للتجربة
    search_fields = ('name', 'phone')    