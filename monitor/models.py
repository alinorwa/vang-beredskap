from django.db import models



class MountainStatus(models.Model):
    """حالة جبل Skutshorn الحالية"""
    LEVEL_CHOICES =[
        ('grønn', '🟢 Grønn (Normal)'),
        ('gul', '🟡 Gul (Økt overvåking)'),
        ('oransje', '🟠 Oransje (Forbered evakuering)'),
        ('rød', '🔴 Rød (Evakuer umiddelbart)'),
    ]
    
    movement_speed_cm = models.FloatField(verbose_name="Bevegelseshastighet (cm/døgn)")
    alert_level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='grønn', verbose_name="Varslingsnivå")
    # --- الحقل الجديد (الطيار الآلي) ---
    auto_simulation_active = models.BooleanField(
        default=False, 
        verbose_name="🤖 Aktiver NVE API (Autosimulering)",
        help_text="Slå på for å la systemet hente live-data automatisk"
    )

     # 🌟 حقل جديد لتسجيل آخر مستوى تم إرسال رسائل المتطوعين فيه
    last_sms_sent_level = models.CharField(max_length=20, default='grønn', blank=True)
    last_updated = models.DateTimeField(auto_now=True, verbose_name="Sist oppdatert")

    def __str__(self):
        return f"Skutshorn Status: {self.get_alert_level_display()}"
    


class WeatherStatus(models.Model):
    """
    حالة الطقس اللحظية في Grindaheim لتقييم تأثيرها على سرعة الإخلاء
    """
    temperature = models.FloatField(verbose_name="Temperatur (°C)", default=0.0)
    condition_code = models.CharField(max_length=50, verbose_name="Værsymbol", default="clearsky_day")
    
    # عامل التأخير (مثلاً 1.0 = طبيعي، 1.5 = تأخير 50% بسبب الثلوج)
    delay_factor = models.FloatField(verbose_name="Forsinkelsesfaktor", default=1.0)
    
    last_updated = models.DateTimeField(auto_now=True, verbose_name="Sist oppdatert")

    def __str__(self):
        return f"Vær i Vang: {self.temperature}°C (Faktor: {self.delay_factor}x)"    
    


   