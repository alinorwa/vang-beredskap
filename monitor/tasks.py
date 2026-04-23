# app/monitor/tasks.py
import os
import httpx
import random
from celery import shared_task
from .models import MountainStatus, WeatherStatus
from core.models import Volunteer, Beredskapslogg


def send_telegram_alert(chat_id, message):
    """
    دالة متزامنة (Sync) قوية ومخصصة لـ Celery لإرسال تنبيهات الطوارئ عبر تليجرام
    """
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not bot_token:
        print("⚠️ Telegram Bot Token mangler i .env filen!")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True 
    }
    
    try:
        # استخدام Client يضمن إغلاق الاتصال بشكل نظيف في بيئة Celery
        with httpx.Client() as client:
            response = client.post(url, json=payload, timeout=10.0)
            if response.status_code == 200:
                print(f"✅ Telegram-varsel sendt til frivillig (Chat ID: {chat_id})")
                return True
            else:
                print(f"❌ Telegram API Feil: {response.text}")
                return False
    except Exception as e:
        print(f"❌ Kunne ikke koble til Telegram: {e}")
        return False

# ----------------------------------------------------

def process_volunteer_alerts(current_alert_level):
    """
    إرسال رسائل للمتطوعين عند الخطر (يتم استدعاؤها من مهمة الجبل)
    """
    status_obj = MountainStatus.objects.first()
    
    if not status_obj:
        return "Ingen MountainStatus funnet."
        
    # 1. فحص مانع الإزعاج (Spam Filter)
    if status_obj.last_sms_sent_level == current_alert_level:
        print(f"⏩ Varsel for nivå '{current_alert_level}' er allerede sendt. Ignorerer.")
        return "Varsel allerede sendt."
        
    if current_alert_level in ['grønn', 'gul']:
        return "Ikke behov for frivillige."

    # 2. جلب المتطوعين وإرسال الرسائل
    volunteers = Volunteer.objects.all()
    varslet_antall = 0
    
    # 🌟 تنبيه: تذكر تحديث هذا الرابط إذا أعدت تشغيل ngrok وحصلت على رابط جديد!
    BASE_URL = "https://unexemptable-kamila-wriggly.ngrok-free.dev"
    
    for v in volunteers:
        mobile_link = f"{BASE_URL}/dugnad/{v.secure_token}/"
        
        message = (
            f"🚨 <b>VANG BEREDSKAP (DUGNAD)</b> 🚨\n\n"
            f"Fjellstatus er nå: <b>{current_alert_level.upper()}</b>!\n"
            f"Vi har et akutt behov for din <b>{v.get_vehicle_type_display()}</b>.\n\n"
            f"👉 KLIKK HER FOR Å BEKREFTE STATUS:\n{mobile_link}"
        )
        
        # استدعاء دالة تليجرام
        suksess = send_telegram_alert(v.phone, message)
        
        # إذا نجح الإرسال، نغير حالته لـ "في الانتظار"
        if suksess:
            v.status = 'venter'
            v.save()
            varslet_antall += 1

    # 3. توثيق أننا أرسلنا رسائل هذا المستوى لكي لا نرسلها مرة أخرى (مانع الإزعاج)
    status_obj.last_sms_sent_level = current_alert_level
    status_obj.save()

    # 4. تسجيل الحدث في السجل الحكومي (الصندوق الأسود) إذا تم تنبيه أشخاص فعلياً
    if varslet_antall > 0:
        Beredskapslogg.objects.create(
            category='SYSTEM',
            description=f"SYSTEMALARM: Fjellstatus endret til {current_alert_level.upper()}. Automatisk utkalling sendt til {varslet_antall} frivillige via Telegram."
        )
    
    print(f"🚜 Varslet {varslet_antall} frivillige via Telegram")


@shared_task
def fetch_skutshorn_data_from_nve():
    """
    في الإنتاج الحقيقي: هنا سيتم الاتصال بـ NVE API.
    حالياً (أثناء العرض التقديمي): تم إيقاف التوليد العشوائي لكي يتمكن مدير الطوارئ 
    من التحكم في الجبل يدوياً من لوحة التحكم بنسبة 100%.
    """
    # Systemet venter på ekte API-tilkobling fra NVE i Fase 2.
    # Manuell kontroll via Admin-panelet er nå aktiv.
    pass 
    


@shared_task
def fetch_weather_from_yr():
    """
    يتصل بمعهد الأرصاد الجوية النرويجي (Yr.no) لجلب الطقس i Grindaheim.
    """
    # 🌟 1. جلب السجل أولاً من قاعدة البيانات للتحقق من مفتاح الطيار الآلي
    weather_obj, created = WeatherStatus.objects.get_or_create(id=1)
    


    LAT = "61.1265"
    LON = "8.5735"
    YR_API_URL = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={LAT}&lon={LON}"
    HEADERS = {"User-Agent": "VangBeredskapSystem/1.0 (contact@vang.kommune.no)"}
    
    try:
        response = httpx.get(YR_API_URL, headers=HEADERS, timeout=10.0)
        if response.status_code == 200:
            data = response.json()
            current_data = data['properties']['timeseries'][0]['data']
            temperature = current_data['instant']['details']['air_temperature']
            condition_code = current_data['next_1_hours']['summary']['symbol_code']
            
            delay_factor = 1.0 
            
            if any(x in condition_code.lower() for x in ['snow', 'sleet', 'blizzard', 'ice']):
                delay_factor = 1.5  
            elif any(x in condition_code.lower() for x in['rain', 'showers']):
                delay_factor = 1.2  

            # 🌟 3. تحديث الكائن الذي جلبناه في البداية وحفظه
            weather_obj.temperature = temperature
            weather_obj.condition_code = condition_code
            weather_obj.delay_factor = delay_factor
            weather_obj.save()
            
            print(f"🌦️ Yr.no Data oppdatert: {temperature}°C, Vær: {condition_code}, Faktor: {delay_factor}x")
        else:
            print(f"⚠️ Yr.no API Feil: {response.status_code}")
    except Exception as exc:
        print(f"❌ Klarte ikke å koble til Yr.no: {exc}")