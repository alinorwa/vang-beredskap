from django.core.management.base import BaseCommand
from django.contrib.gis.geos import Point
from core.models import Building
from monitor.models import MountainStatus

class Command(BaseCommand):
    help = 'Laster inn testdata for Vang Beredskap (إدخال بيانات وهمية للمشروع)'

    def handle(self, *args, **kwargs):
        self.stdout.write("Sletter gammel data... (جاري مسح البيانات القديمة إن وجدت)")
        Building.objects.all().delete()
        MountainStatus.objects.all().delete()

        # 1. إدخال حالة الجبل المبدئية
        self.stdout.write("Oppretter MountainStatus... (جاري إنشاء حالة الجبل)")
        MountainStatus.objects.create(movement_speed_cm=3.0, alert_level='grønn')

        # 2. بيانات المباني الحقيقية في Grindaheim
        buildings_data =[
            {
                "name": "Grindaheim Skule",
                "lon": 8.5735,
                "lat": 61.1265,
                "pop": 87,
                "special": False,
                "time": 45
            },
            {
                "name": "Vangsheimen (Omsorgssenter)",
                "lon": 8.5750,
                "lat": 61.1270,
                "pop": 32,
                "special": True,
                "time": 120 # وقت أطول للإخلاء لكبار السن
            },
            {
                "name": "Vang Kommunehus",
                "lon": 8.5710,
                "lat": 61.1250,
                "pop": 40,
                "special": False,
                "time": 15
            }
        ]

        self.stdout.write("Oppretter bygninger... (جاري إضافة المباني للخرائط)")
        
        # حلقة التكرار (For loop) تعمل هنا بكل سهولة!
        for b in buildings_data:
            Building.objects.create(
                name=b['name'],
                location=Point(b['lon'], b['lat'], srid=4326),
                population=b['pop'],
                needs_special_care=b['special'],
                evacuation_time_mins=b['time']
            )
            self.stdout.write(f" -> Lagt til: {b['name']}")

        # طباعة رسالة نجاح باللون الأخضر
        self.stdout.write(self.style.SUCCESS('✅ Suksess! All testdata er lastet inn. (تم إدخال جميع البيانات بنجاح!)'))