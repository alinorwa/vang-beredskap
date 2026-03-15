from django.contrib.gis.db import models
import uuid


class RiskZone(models.Model):
    """مناطق الخطر (مثال: منطقة الغمر باللون الأحمر)"""
    name = models.CharField(max_length=100, verbose_name="Sone Navn") # اسم المنطقة
    danger_level = models.CharField(max_length=50, verbose_name="Farenivå") # مستوى الخطر
    geom = models.PolygonField(srid=4326, verbose_name="Område") # المضلع الجغرافي للمنطقة

    def __str__(self):
        return f"{self.name} ({self.danger_level})"

class Building(models.Model):
    """المباني الحيوية في بلدية Vang"""
    name = models.CharField(max_length=200, verbose_name="Bygningsnavn")
    # PointField لحفظ الموقع بدقة على الخريطة (خط الطول والعرض)
    location = models.PointField(srid=4326, verbose_name="Kartkoordinater") 
    population = models.IntegerField(default=0, verbose_name="Antall personer")
    needs_special_care = models.BooleanField(default=False, verbose_name="Krever spesiell assistanse")
    evacuation_time_mins = models.IntegerField(default=30, verbose_name="Estimat Evakueringstid (minutter)")
    is_evacuated = models.BooleanField(default=False, verbose_name="Er evakuert (Trygg)")
    secure_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="Sikker Lenke ID")

    def __str__(self):
        return self.name



class Volunteer(models.Model):
    """
    أسطول المتطوعين (Dugnad-flåten) للمساعدة في الإخلاء
    """
    VEHICLE_CHOICES =[
        ('traktor', '🚜 Traktor'),
        ('4x4', '🚙 4x4 / SUV '),
        ('minibuss', '🚐 Minibuss '),
    ]

    STATUS_CHOICES =[
        ('venter', '⏳ Venter på svar '),
        ('klar', '🟢 Klar til innsats '),
        ('opptatt', '🔴 Ikke tilgjengelig '),
    ]

    name = models.CharField(max_length=100, verbose_name="Navn ")
    phone = models.CharField(max_length=20, verbose_name="Telefonnummer")
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, verbose_name="Kjøretøy ")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='venter', verbose_name="Status")
    
    # موقع منزل المتطوع على الخريطة لتوجيهه لأقرب مبنى
    location = models.PointField(srid=4326, verbose_name="Hjemmeadresse")
    
    # رابط سري فريد لكل متطوع لتأكيد حالته عبر الموبايل
    secure_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    def __str__(self):
        return f"{self.name} - {self.get_vehicle_type_display()}"      


class Beredskapslogg(models.Model):
    """
    سجل الأحداث الآلي غير القابل للتعديل (Audit Log) للامتثال القانوني
    """
    CATEGORY_CHOICES =[
        ('SYSTEM', '⚙️ Systemvarsel '),
        ('MANUAL', '👤 Manuell Handling '),
        ('VOLUNTEER', '🚜 Frivillig Respons'),
    ]

    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Tidspunkt")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name="Kategori")
    description = models.TextField(verbose_name="Hendelse ")
    
    class Meta:
        ordering = ['-timestamp'] # ترتيب تنازلي (الأحدث أولاً)
        verbose_name = "Hendelseslogg"
        verbose_name_plural = "Beredskapslogg (Svart Boks)"

    def __str__(self):
        return f"{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {self.description}"       
