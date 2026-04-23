# app/monitor/tests.py
from django.test import TestCase, AsyncClient
from django.contrib.gis.geos import Point
from core.models import Building
from monitor.models import MountainStatus, WeatherStatus

class EvacuationAlgorithmTests(TestCase):
    def setUp(self):
        """
        إعداد مسرح الجريمة (Setup): تجهيز البيانات الوهمية للاختبار
        """
        self.client = AsyncClient() # عميل اختبار يدعم الـ Async

        # 1. إنشاء دار المسنين (Vangsheimen)
        # الوضع الطبيعي: يحتاجون 60 دقيقة للإخلاء
        self.building = Building.objects.create(
            name="Vangsheimen Sykehjem",
            location=Point(8.5750, 61.1270, srid=4326),
            population=32,
            needs_special_care=True,
            evacuation_time_mins=60 
        )

        # 2. الجبل في حالة رعب (RØD)
        # السرعة > 15 سم = خطر أحمر (الوقت المتبقي للانهيار: 120 دقيقة)
        self.mountain = MountainStatus.objects.create(
            movement_speed_cm=16.0,
            alert_level='rød',
            auto_simulation_active=False
        )

        # 3. الطقس عاصفة ثلجية (SNOW)
        # الثلج = معامل تأخير 1.5x
        self.weather = WeatherStatus.objects.create(
            temperature=-10.0,
            condition_code='heavy_snow',
            delay_factor=1.5,
            auto_update_active=False
        )

    async def test_critical_weather_margin_calculation(self):
        """
        اختبار الخوارزمية: 
        إذا كان الإخلاء يحتاج 60 دقيقة، والطقس يضاعفه بـ 1.5 (يصبح 90 دقيقة).
        والجبل سينهار بعد 120 دقيقة.
        إذن هامش الأمان = 120 - 90 = 30 دقيقة فقط!
        وبما أن 30 دقيقة أقل من ساعة (60)، يجب أن يطلق النظام تحذيراً حرجاً!
        """
        # محاكاة زيارة مدير الطوارئ للصفحة الرئيسية
        response = await self.client.get('/')
        
        # التأكد من أن الصفحة تعمل (Status 200 OK)
        self.assertEqual(response.status_code, 200)

        # سحب المبنى من البيانات التي أرسلتها الـ View
        buildings_in_context = response.context['buildings']
        vangsheimen = next(b for b in buildings_in_context if b.name == "Vangsheimen Sykehjem")

        # 1. اختبار حساب وقت الإخلاء المُعدّل (60 * 1.5 = 90)
        self.assertEqual(vangsheimen.adjusted_evacuation_time, 90, 
                         "Feil: Systemet kalkulerte ikke snø-forsinkelsen riktig!")

        # 2. اختبار حساب هامش الأمان (120 - 90 = 30)
        self.assertEqual(vangsheimen.margin_mins, 30, 
                         "Feil: Sikkerhetsmarginen ble feilberegnet!")

        # 3. اختبار قرار النظام (بما أن الهامش 30 وهو أقل من 60، يجب أن يكون حرجاً)
        self.assertEqual(vangsheimen.evacuation_status, "KRITISK - IKKE NOK TID!", 
                         "Feil: Systemet utløste ikke kritisk alarm når tiden var under 60 min!")