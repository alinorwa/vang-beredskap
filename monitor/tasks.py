import os

import httpx
import random
from celery import shared_task
from .models import MountainStatus , WeatherStatus
from core.models import Volunteer , Beredskapslogg

@shared_task
def fetch_skutshorn_data_from_nve():
    # 1. جلب السجل من قاعدة البيانات
    status_obj = MountainStatus.objects.first()
    
    # 2. إذا لم يكن السجل موجوداً، ننشئه
    if not status_obj:
        status_obj = MountainStatus.objects.create(
            movement_speed_cm=3.0,
            alert_level='grønn',
            auto_simulation_active=False # مغلق افتراضياً
        )
    
    # 3. صمام الأمان (الطيار الآلي): إذا كان الزر مغلقاً، توقف فوراً ولا تفعل شيئاً!
    if not status_obj.auto_simulation_active:
        return "Simulering er slått AV (المحاكاة متوقفة يدوياً)"

    # 4. إذا كان الزر مفعلاً، قم بتوليد البيانات العشوائية (كما كنا نفعل)
    simulated_speed = round(random.uniform(2.0, 17.0), 1)
    
    if simulated_speed < 5.0:
        nve_alert_level = 'grønn'
    elif simulated_speed < 10.0:
        nve_alert_level = 'gul'
    elif simulated_speed < 15.0:
        nve_alert_level = 'oransje'
    else:
        nve_alert_level = 'rød'

    status_obj.movement_speed_cm = simulated_speed
    status_obj.alert_level = nve_alert_level
    status_obj.save()
    # 🌟 هذا السطر السحري سيوقظ دالة الرسائل لتفحص هل يجب إرسال SMS أم لا
    process_volunteer_alerts(nve_alert_level)
    
    print(f"🔄 Celery (Simulering) oppdaterte status: {simulated_speed} cm/døgn")



@shared_task
def fetch_weather_from_yr():
    """
    يتصل بمعهد الأرصاد الجوية النرويجي (Yr.no) لجلب الطقس في Grindaheim.
    """
    # إحداثيات مدرسة Grindaheim
    LAT = "61.1265"
    LON = "8.5735"
    
    # الرابط الرسمي لـ MET Norway
    YR_API_URL = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={LAT}&lon={LON}"
    
    # شرط أساسي من الحكومة النرويجية: يجب تعريف اسم تطبيقك في الـ User-Agent
    HEADERS = {
        "User-Agent": "VangBeredskapSystem/1.0 (contact@vang.kommune.no)"
    }
    
    try:
        response = httpx.get(YR_API_URL, headers=HEADERS, timeout=10.0)
        
        if response.status_code == 200:
            data = response.json()
            
            # استخراج الحرارة وحالة الطقس للساعة الحالية
            current_data = data['properties']['timeseries'][0]['data']
            temperature = current_data['instant']['details']['air_temperature']
            
            # رمز الطقس (مثل: snow, rain, clearsky)
            condition_code = current_data['next_1_hours']['summary']['symbol_code']
            
            # 🧠 الذكاء الاصطناعي المصغر (حساب التأخير اللوجستي)
            delay_factor = 1.0 # الوضع الطبيعي 100% من الوقت
            
            # إذا كان هناك ثلج (snow) أو جليد/مطر متجمد (sleet)
            if any(x in condition_code.lower() for x in ['snow', 'sleet', 'blizzard', 'ice']):
                delay_factor = 1.5  # زيادة وقت الإخلاء بنسبة 50%
            
            # إذا كان هناك مطر غزير (rain) يسبب انزلاقات
            elif any(x in condition_code.lower() for x in ['rain', 'showers']):
                delay_factor = 1.2  # زيادة وقت الإخلاء بنسبة 20%

            # حفظ البيانات في قاعدة البيانات
            weather_obj, created = WeatherStatus.objects.get_or_create(id=1)
            weather_obj.temperature = temperature
            weather_obj.condition_code = condition_code
            weather_obj.delay_factor = delay_factor
            weather_obj.save()
            
            print(f"🌦️ Yr.no Data oppdatert: {temperature}°C, Vær: {condition_code}, Faktor: {delay_factor}x")
            
        else:
            print(f"⚠️ Yr.no API Feil: {response.status_code}")
            
    except Exception as exc:
        print(f"❌ Klarte ikke å koble til Yr.no: {exc}")



def send_telegram_alert(chat_id, message):
    """
    دالة سريعة جداً لإرسال تنبيهات الطوارئ عبر تليجرام
    """
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    
    if not bot_token:
        print("⚠️ Telegram Bot Token mangler i .env filen!")
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    # تنسيق الرسالة لتبدو أنيقة بـ HTML
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True # لمنع ظهور شكل الروابط المزعج
    }
    
    try:
        response = httpx.post(url, json=payload, timeout=5.0)
        if response.status_code == 200:
            print(f"✅ Telegram-varsel sendt til {chat_id}")
            return True
        else:
            print(f"❌ Telegram API Feil: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Kunne ikke koble til Telegram: {e}")
        return False

# ----------------------------------------------------

@shared_task
def process_volunteer_alerts(current_alert_level):
    """
    إرسال رسائل للمتطوعين عند الخطر
    """
    status_obj = MountainStatus.objects.first()
    
    if status_obj.last_sms_sent_level == current_alert_level:
        return "Varsel allerede sendt."
        
    if current_alert_level in ['grønn', 'gul']:
        return "Ikke behov for frivillige."

    volunteers = Volunteer.objects.all()
    
    for v in volunteers:
        # 🌟 الرابط الذي سيفتحه المتطوع في هاتفه
        mobile_link = f"http://localhost:8060/dugnad/{v.secure_token}/"
        
        # رسالة تليجرام منسقة ومرتبة
        message = (
             f"🚨 <b>VANG BEREDSKAP</b> 🚨\n\n"
            f"Fjellstatus er nå: <b>{current_alert_level.upper()}</b>!\n"
            f"Vi har et akutt behov for din <b>{v.get_vehicle_type_display()}</b>.\n\n"
            f"👉 KLIKK HER FOR Å BEKREFTE STATUS:\n"
            f"{mobile_link}"
        )
        
        # استدعاء دالة تليجرام (ملاحظة: حقل phone الآن يحتوي على الـ Chat ID)
        send_telegram_alert(v.phone, message)
        
        v.status = 'venter'
        v.save()

    status_obj.last_sms_sent_level = current_alert_level
    status_obj.save()

       # 🌟 تسجيل أن النظام رفع مستوى الخطر واستدعى المتطوعين أوتوماتيكياً
    Beredskapslogg.objects.create(
        category='SYSTEM',
        description=f"SYSTEMALARM: Fjellstatus endret til {current_alert_level.upper()}. Automatisk utkalling sendt til {volunteers.count()} frivillige via Telegram."
    )
    
    print(f"🚜 Varslet {volunteers.count()} frivillige via Telegram")




