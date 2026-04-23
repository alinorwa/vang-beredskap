# app/core/admin.py
from django.contrib.gis import admin
from .models import Building, RiskZone, Volunteer

# إحداثيات Grindaheim (Vang) لمركز الخريطة
VANG_LON = 8.5735
VANG_LAT = 61.1265
VANG_ZOOM = 13

@admin.register(RiskZone)
class RiskZoneAdmin(admin.GISModelAdmin):
    list_display = ('name', 'danger_level')
    
    # 🌟 سحر GIS: إجبار الخريطة على فتح قرية Vang مباشرة!
    gis_widget_kwargs = {
        'attrs': {
            'default_lon': VANG_LON,
            'default_lat': VANG_LAT,
            'default_zoom': VANG_ZOOM,
        }
    }

@admin.register(Building)
class BuildingAdmin(admin.GISModelAdmin):
    list_display = ('name', 'population', 'needs_special_care', 'evacuation_time_mins')
    search_fields = ('name',)
    
    # تطبيق نفس السحر على خريطة المباني لتسهيل إضافة مباني جديدة
    gis_widget_kwargs = {
        'attrs': {
            'default_lon': VANG_LON,
            'default_lat': VANG_LAT,
            'default_zoom': VANG_ZOOM,
        }
    }

@admin.register(Volunteer)
class VolunteerAdmin(admin.GISModelAdmin):
    list_display = ('name', 'phone', 'vehicle_type', 'status')
    list_editable = ('status',)
    search_fields = ('name', 'phone')
    
    # تطبيق نفس السحر على خريطة المتطوعين
    gis_widget_kwargs = {
        'attrs': {
            'default_lon': VANG_LON,
            'default_lat': VANG_LAT,
            'default_zoom': VANG_ZOOM,
        }
    }