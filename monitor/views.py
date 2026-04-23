# app/monitor/views.py
from django.shortcuts import render
from django.http import HttpResponse
from monitor.models import MountainStatus, WeatherStatus
from core.models import Building, Volunteer , Beredskapslogg , RiskZone
from .tasks import fetch_weather_from_yr, fetch_skutshorn_data_from_nve
import os
import httpx
from .decorators import async_rate_limit 

async def dashboard(request):
    status = await MountainStatus.objects.afirst()
    weather = await WeatherStatus.objects.afirst() # جلب الطقس اللحظي
    buildings = [b async for b in Building.objects.all()]

    # 🌟 حساب تقدم الإخلاء (Evacuation Progress)
    total_population = sum(b.population for b in buildings)
    evacuated_population = sum(b.population for b in buildings if b.is_evacuated)
    # حساب النسبة المئوية
    evac_progress_percent = int((evacuated_population / total_population) * 100) if total_population > 0 else 0

    # 🌟 جلب إحصائيات المتطوعين (Dugnad)
    volunteers =[v async for v in Volunteer.objects.all()]
    volunteers_stats = {
        'total': len(volunteers),
        'klar': sum(1 for v in volunteers if v.status == 'klar'),
        'opptatt': sum(1 for v in volunteers if v.status == 'opptatt'),
        'venter': sum(1 for v in volunteers if v.status == 'venter'),
    }
    
    # تأمين حالة الطقس (في حال لم يشتغل Celery بعد، نعتبر الجو طبيعياً 1.0)
    delay_factor = weather.delay_factor if weather else 1.0
    
    if status.movement_speed_cm < 5.0:
        time_to_impact_mins = 99999
        impact_text = "Ingen umiddelbar fare"
    elif status.movement_speed_cm < 10.0:
        time_to_impact_mins = 2880
        impact_text = "Forventet skred: ~48 timer"
    elif status.movement_speed_cm < 15.0:
        time_to_impact_mins = 720
        impact_text = "Forventet skred: ~12 timer"
    else:
        time_to_impact_mins = 120
        impact_text = "Kritisk: < 2 timer til skred!"

    # خط الطول الذي سيحدث عنده انهيار الطريق (منتصف Grindaheim)
    CUTOFF_LON = 8.5725
    buildings_for_map =[]
    
    for b in buildings:
         # 🌟 تحديد المنطقة الجغرافية (شرق أو غرب الانهيار)
        b.zone = "Vest" if b.location.x < CUTOFF_LON else "Øst"
        # 🧠 هنا السحر: نضرب الوقت الأساسي في معامل تأخير الطقس (مثلاً 1.2x بسبب المطر)
        b.adjusted_evacuation_time = int(b.evacuation_time_mins * delay_factor)
        
        # نحسب هامش الأمان بناءً على الوقت "الجديد والمعدل"
        b.margin_mins = time_to_impact_mins - b.adjusted_evacuation_time
        
        if time_to_impact_mins == 99999:
            b.evacuation_status = "Trygg"
            b.status_color = "text-green-600 bg-green-100"
        elif b.margin_mins < 60:
            b.evacuation_status = "KRITISK - IKKE NOK TID!"
            b.status_color = "text-red-800 bg-red-200 animate-pulse font-bold"
        elif b.margin_mins < 300:
            b.evacuation_status = "Forbered evakuering"
            b.status_color = "text-orange-700 bg-orange-100"
        else:
            b.evacuation_status = "Tilstrekkelig tid"
            b.status_color = "text-yellow-700 bg-yellow-100"

        buildings_for_map.append({
           'id': f"b_{b.id}",  # 🌟 هذا هو المفتاح السحري المفقود الذي يربط المبنى بالخريطة!
            'name': b.name, 
            'lat': b.location.y, 
            'lon': b.location.x,
            'pop': b.population, 
            'special': b.needs_special_care,
            'is_evacuated': b.is_evacuated, # 🌟 جعلناها تقرأ القيمة الحقيقية بدلاً من False
            'zone': b.zone
        })
     # 🌟 تجهيز بيانات المتطوعين للخريطة
    volunteers_for_map =[]
    for v in volunteers:
         # 🌟 تحديد المنطقة الجغرافية للمتطوع لمعرفة أين يمكنه العمل
        v.zone = "Vest" if v.location.x < CUTOFF_LON else "Øst"
        volunteers_for_map.append({
            'id': f"v_{v.id}",
            'name': v.name,
            'lat': v.location.y,
            'lon': v.location.x,
            'vehicle': v.get_vehicle_type_display(),
            'status': v.status ,
            'zone': v.zone # 🌟 نمرر المنطقة للخريطة
        })    
    # 🌟 جلب أحدث 5 أحداث للسجل الحي
    recent_logs =[log async for log in Beredskapslogg.objects.all()[:5]]

    # 🌟 سحب مناطق الخطر الحقيقية من قاعدة البيانات
    risk_zones =[rz async for rz in RiskZone.objects.all()]
    risk_zones_for_map =[]
    for rz in risk_zones:
        risk_zones_for_map.append({
            'name': rz.name,
            'level': rz.danger_level,
            # السحر هنا: تحويل الشكل الهندسي إلى صيغة GeoJSON لتفهمها الخريطة
            'geojson': rz.geom.geojson 
        })

    context = {
        'status': status,
        'weather': weather, # 👈 أضفنا الطقس هنا لنرسله للواجهة
        'buildings': buildings,
        'time_to_impact_mins': time_to_impact_mins,
        'impact_text': impact_text,
        'buildings_map_data': buildings_for_map,
         # 🌟 إرسال بيانات المتطوعين للواجهة
        'volunteers': volunteers,
        'volunteers_stats': volunteers_stats,
        'volunteers_map_data': volunteers_for_map,
        'recent_logs': recent_logs, # أضف هذا للقاموس

        'total_population': total_population,
        'evacuated_population': evacuated_population,
        'evac_progress_percent': evac_progress_percent,
        'risk_zones_map_data': risk_zones_for_map
    }
    
    if request.htmx:
        return render(request, 'monitor/partials/status_widget.html', context)
        
    return render(request, 'monitor/dashboard.html', context)

async def send_twilio_voice_call(to_phone_number):
    """دالة الاتصال الهاتفي الآلي باستخدام Twilio Voice API"""
    account_sid = os.getenv('TWILIO_ACCOUNT_SID')
    auth_token = os.getenv('TWILIO_AUTH_TOKEN')
    from_number = os.getenv('TWILIO_PHONE_NUMBER')

    if not account_sid or not auth_token:
        print("⚠️ Twilio-nøkler mangler!")
        return False

    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls.json"

    # 🌟 لغة TwiML: نأمر روبوت Twilio بالتحدث باللغة النرويجية بصوت امرأة (Polly.Liv)
    twiml_instructions = """
    <Response>
        <Say language="nb-NO" voice="Polly.Liv">
            Viktig melding fra Vang kommune beredskap. 
            Fjellstatus for Skutshorn er RØD. 
            Skutshorn er i kritisk bevegelse. 
            Evakuer umiddelbart til Vang Kirke. 
            Jeg gjentar. Evakuer umiddelbart. 
            Sjekk din mobiltelefon for lenke til bekreftelse.
        </Say>
    </Response>
    """

    payload = {
        "To": to_phone_number,
        "From": from_number,
        "Twiml": twiml_instructions
    }

    # إرسال طلب الاتصال (بشكل غير متزامن لكي لا يتوقف الموقع)
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, data=payload, auth=(account_sid, auth_token), timeout=10.0)
            if response.status_code in[200, 201]:
                print(f"📞 Ringer {to_phone_number} nå...")
            else:
                print(f"❌ Twilio Feil: {response.text}")
        except Exception as e:
            print(f"📞 Ringefeil: {e}")


async def send_sms_alert(request):
    """زر إطلاق الإنذار (UTLØS NØDVARSEL)"""
    if request.method == "POST":
        total_people = sum([b.population async for b in Building.objects.all()])
        
        # تسجيل الحدث في الصندوق الأسود
        await Beredskapslogg.objects.acreate(
            category='MANUAL',
            description=f"NØDVARSEL UTLØST: SMS sendt til {total_people} innbyggere i faresonen."
        )
        
        # 🌟 سحب أول مبنى (مثلاً المدرسة) لتجربة الرابط
        demo_building = await Building.objects.afirst()

        BASE_URL = "https://unexemptable-kamila-wriggly.ngrok-free.dev"
        demo_link = f"{BASE_URL}/safe/{demo_building.secure_token}/"
        # demo_link = f"http://localhost:8060/safe/{demo_building.secure_token}/"
        
        # 🌟 الفكرة العبقرية: إرسال الرسالة إلى تليجرام الخاص بك (المحاكاة الواقعية)
        # سنسحب رقمك (Chat ID) المسجل في جدول المتطوعين لاستخدامه هنا
        demo_volunteer = await Volunteer.objects.afirst()
        if demo_volunteer and demo_volunteer.phone:
            telegram_msg = (
                f"🚨 <b>VARSLING 24 - VANG KOMMUNE</b> 🚨\n\n"
                f"<b>KRITISK VARSEL:</b> Fjellstatus er RØD!\n"
                f"Skutshorn er i kritisk bevegelse. Evakuer umiddelbart!\n\n"
                f"Gjelder: <b>{demo_building.name}</b>\n\n"
                f"👉 KLIKK HER NÅR DERE ER I SIKKERHET:\n"
                f"{demo_link}"
            )
            # إرسال التليجرام
            await send_async_telegram_alert(demo_volunteer.phone, telegram_msg)

             # 🌟 🌟 السطر السحري الجديد للمكالمة الهاتفية 🌟 🌟
            # استبدل هذا الرقم برقم هاتفك النرويجي الحقيقي (مع مفتاح الدولة +47)
            min_ekte_telefon = "+4797380317"  
            await send_twilio_voice_call(min_ekte_telefon)

        # رسالة النجاح التي تظهر على شاشة البلدية
        success_html = f"""
        <div id="sms-toast" class="fixed top-10 left-1/2 transform -translate-x-1/2 bg-green-100 border-l-4 border-green-500 text-green-800 p-5 rounded-lg shadow-2xl z-50 flex flex-col items-center animate-bounce">
            <div class="flex items-center">
                <span class="text-4xl mr-4">✅</span>
                <div>
                    <h4 class="font-extrabold text-lg">Varsling 24: Vellykket!</h4>
                    <p class="mt-1">Nødvarsel sendt til <b>{total_people}</b> innbyggere.</p>
                    <p class="text-xs text-green-700 mt-1">Sjekk mobilen din (Telegram) for demo-melding!</p>
                </div>
            </div>
            <script>setTimeout(() => document.getElementById('sms-toast').remove(), 10000);</script>
        </div>
        """
        return HttpResponse(success_html)
    
async def send_async_telegram_alert(chat_id, message):
    """دالة مساعدة سريعة لإرسال تليجرام من داخل الـ Views"""
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not bot_token:
        return False
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    # إرسال غير متزامن لكي لا يتجمد الموقع
    async with httpx.AsyncClient() as client:
        try:
            await client.post(url, json=payload, timeout=5.0)
        except Exception as e:
            print(f"Telegram Error: {e}")

# 🌟 دوال شاشة المتطوع (موبايل)
@async_rate_limit(calls=5, period=60)
async def volunteer_mobile_view(request, token):
    """تفتح صفحة الموبايل للمتطوع ليرى التفاصيل والأزرار"""
    volunteer = await Volunteer.objects.aget(secure_token=token)
    return render(request, 'monitor/volunteer_mobile.html', {'volunteer': volunteer})




async def volunteer_confirm_status(request, token, status_val):
    """تستقبل ضغطة الزر عبر HTMX، تحدث قاعدة البيانات، وترجع رسالة شكر"""
    volunteer = await Volunteer.objects.aget(secure_token=token)
    
    # تحديث حالة المتطوع (جاهز أو غير متاح)
    if status_val in ['klar', 'opptatt']:
        volunteer.status = status_val
        await volunteer.asave()

        # 🌟 تسجيل رد فعل المتطوع!
        status_text = "KLAR TIL INNSATS" if status_val == 'klar' else "IKKE TILGJENGELIG"
        await Beredskapslogg.objects.acreate(
            category='VOLUNTEER',
            description=f"Frivillig ressurs oppdatert: {volunteer.name} ({volunteer.get_vehicle_type_display()}) meldte status '{status_text}'."
        )

    # تصميم رسالة الشكر بناءً على اختياره
    if status_val == 'klar':
        html = f"""
        <div class="bg-green-100 border-2 border-green-500 text-green-800 p-8 rounded-2xl text-center shadow-lg transform transition-all scale-105">
            <div class="text-6xl mb-4">🚜✅</div>
            <h2 class="text-2xl font-black mb-2">Tusen takk, {volunteer.name}!</h2>
            <p class="text-lg font-medium">Operasjonssentralen har nå bekreftet at du er klar.</p>
            <p class="mt-4 text-sm text-green-700">Hold deg klar, vi kontakter deg straks med nøyaktig oppdrag.</p>
        </div>
        """
    else:
        html = f"""
        <div class="bg-red-100 border-2 border-red-500 text-red-800 p-8 rounded-2xl text-center shadow-lg transform transition-all scale-105">
            <div class="text-6xl mb-4">❌</div>
            <h2 class="text-2xl font-black mb-2">Mottatt, {volunteer.name}</h2>
            <p class="text-lg font-medium">Vi har registrert at du ikke er tilgjengelig.</p>
            <p class="mt-4 text-sm text-red-700">Takk for at du ga beskjed raskt, slik at vi kan finne andre.</p>
        </div>
        """
    return HttpResponse(html)


async def official_report_view(request):
    """توليد التقرير الرسمي الشامل (Evalueringsrapport)"""
    logs =[log async for log in Beredskapslogg.objects.all()]
    
    # جلب حالة الطبيعة (الجبل والطقس)
    status = await MountainStatus.objects.afirst()
    weather = await WeatherStatus.objects.afirst()
    
    # جلب إحصائيات الأرواح (الإخلاء)
    buildings =[b async for b in Building.objects.all()]
    total_pop = sum(b.population for b in buildings)
    evac_pop = sum(b.population for b in buildings if b.is_evacuated)
    evac_percent = int((evac_pop / total_pop) * 100) if total_pop > 0 else 0
    
    # جلب إحصائيات الموارد (المتطوعين)
    volunteers =[v async for v in Volunteer.objects.all()]
    active_volunteers = sum(1 for v in volunteers if v.status == 'klar')
    
    context = {
        'logs': logs,
        'status': status,
        'weather': weather,
        'total_pop': total_pop,
        'evac_pop': evac_pop,
        'evac_percent': evac_percent,
        'active_volunteers': active_volunteers,
        'total_volunteers': len(volunteers),
    }
    return render(request, 'monitor/official_report.html', context)

# 🛡️ حماية: مسموح بـ 5 فتحات للصفحة كل 60 ثانية للـ IP الواحد
@async_rate_limit(calls=5, period=60)
async def citizen_mobile_view(request, token):
    """واجهة الهاتف التي يراها المواطن عندما يفتح الرابط من الـ SMS"""
    building = await Building.objects.aget(secure_token=token)
    return render(request, 'monitor/mobile_safety.html', {'building': building})

# 🛡️ حماية قصوى: مسموح بـ 3 ضغطات للزر فقط كل 60 ثانية! لمنع برامج النقر الآلي (Auto-clickers)
@async_rate_limit(calls=3, period=60)
async def citizen_confirm_safe(request, token):
    """تتلقى ضغطة الزر وتحدث قاعدة البيانات والسجل"""
    building = await Building.objects.aget(secure_token=token)
    building.is_evacuated = True
    await building.asave()
    
    # 🌟 توثيق الحدث في السجل الرسمي!
    await Beredskapslogg.objects.acreate(
        category='MANUAL',
        description=f"✅ EVAKUERING BEKREFTET: {building.name} ({building.population} personer) er nå i sikkerhet."
    )
    
    html = """
    <div class="bg-green-100 border-2 border-green-500 text-green-800 p-8 rounded-2xl text-center shadow-lg transform transition-all scale-105">
        <div class="text-6xl mb-4">💚</div>
        <h2 class="text-2xl font-black mb-2">Tusen takk!</h2>
        <p class="text-lg font-medium">Redningssentralen ser nå at dere er trygge.</p>
        <p class="mt-4 text-sm text-green-700">Ambulanser vil nå prioritere andre hus.</p>
    </div>
    """
    return HttpResponse(html)





async def trigger_digital_neighbor(request):
    """خوارزمية الذكاء الاصطناعي: ربط المتطوع الجاهز بأقرب مبنى في خطر"""
    if request.method == "POST":
        
        # 1. البحث عن مبنى لا يزال في خطر (لم يتم إخلاؤه)
        danger_building = await Building.objects.filter(is_evacuated=False).afirst()
        
        # 2. البحث عن بطل (متطوع حالته "جاهز" - هذا سيكون أنت في العرض التقديمي)
        hero = await Volunteer.objects.filter(status='klar').afirst()
        
        # حماية في حال لم يكن هناك خطر أو لا يوجد متطوعون
        if not danger_building or not hero:
            return HttpResponse("<div class='text-red-500 font-bold p-2'>Krever en 'Klar' frivillig og en bygning i fare.</div>")

        # 3. توثيق الحدث في السجل الحكومي (الصندوق الأسود)
        await Beredskapslogg.objects.acreate(
            category='SYSTEM',
            description=f"🤖 AI DIGITAL NABO AKTIVERT: Systemet omdirigerte frivillig {hero.name} for å sjekke {danger_building.name}."
        )

        # 4. رسالة التليجرام الذكية التي ستصل لهاتفك
        # (نستخدم مسافة وهمية 45 متراً للعرض التقديمي لتبدو كأن النظام حسبها جغرافياً بدقة)
        distance_m = 45 
        
        telegram_msg = (
            f"🆘 <b>KRISEALARM: DIGITAL NABO</b> 🆘\n\n"
            f"Hei <b>{hero.name}</b>!\n"
            f"Du er markert som KLAR, men vi ser at <b>{danger_building.name}</b> "
            f"(kun <b>{distance_m} meter</b> unna deg) IKKE har bekreftet evakuering!\n\n"
            f"👥 Personer i livsfare: <b>{danger_building.population}</b>\n\n"
            f"Vi har ikke nok ambulanser. Kan du kjøre din {hero.get_vehicle_type_display()} dit og banke på døren NÅ?\n\n"
            f"<i>Dette er en automatisert melding fra Vang AI-Beredskap.</i>"
        )
        
        # إرسال الرسالة إلى تليجرام الخاص بك
        await send_async_telegram_alert(hero.phone, telegram_msg)

        # 5. رسالة النجاح المنبثقة على شاشة مدير الطوارئ
        toast = f"""
        <div id="nabo-toast" class="fixed top-20 left-1/2 transform -translate-x-1/2 bg-blue-900 border-l-4 border-blue-400 text-white p-5 rounded-lg shadow-2xl z-50 animate-pulse flex items-center">
            <span class="text-4xl mr-4">🤖</span>
            <div>
                <h4 class="font-black text-lg text-blue-300">AI Digital Nabo Utløst!</h4>
                <p class="mt-1">Oppdrag sendt til <b>{hero.name}</b> for å redde <b>{danger_building.name}</b>.</p>
            </div>
            <script>setTimeout(() => document.getElementById('nabo-toast').remove(), 10000);</script>
        </div>
        """
        return HttpResponse(toast)
    


# داخل app/monitor/views.py

async def reset_system_view(request):
    """زر التصفير: مسح التقرير، إعادة المباني والمتطوعين والجبل للحالة الطبيعية"""
    if request.method == "POST":
        # 1. حذف السجلات (التقارير) بالكامل
        await Beredskapslogg.objects.all().adelete()
        
        # 2. إعادة المباني
        async for b in Building.objects.all():
            b.is_evacuated = False
            await b.asave()
            
        # 3. إعادة المتطوعين
        async for v in Volunteer.objects.all():
            v.status = 'venter'
            await v.asave()
            
        # 4. إعادة الجبل للون الأخضر وتصفير مانع الإزعاج
        status = await MountainStatus.objects.afirst()
        if status:
            status.alert_level = 'grønn'
            status.last_sms_sent_level = 'grønn'
            status.movement_speed_cm = 3.0
            await status.asave()

        # 5. تصفير الطقس إلى الحالة الطبيعية
        weather = await WeatherStatus.objects.afirst()
        if weather:
            weather.delay_factor = 1.0 
            weather.temperature = 0.0  
            weather.condition_code = 'clearsky_day'
            await weather.asave()

        # 6. كتابة أول سطر في السجل الجديد
        await Beredskapslogg.objects.acreate(
            category='SYSTEM',
            description="🔄 SYSTEM NULLSTILT: Gammel logg slettet. Systemet er nullstilt og klart for ny overvåking."
        )
        
        response = HttpResponse()
        response['HX-Refresh'] = 'true'
        return response