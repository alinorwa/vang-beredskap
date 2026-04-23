# app/monitor/views.py
from django.shortcuts import render
from monitor.models import MountainStatus, WeatherStatus
from core.models import Building, Volunteer, Beredskapslogg
from .services import send_async_telegram_alert, send_twilio_voice_call

async def dashboard(request):
    status = await MountainStatus.objects.afirst()
    weather = await WeatherStatus.objects.afirst()
    buildings =[b async for b in Building.objects.all()]

    total_population = sum(b.population for b in buildings)
    evacuated_population = sum(b.population for b in buildings if b.is_evacuated)
    evac_progress_percent = int((evacuated_population / total_population) * 100) if total_population > 0 else 0

    volunteers =[v async for v in Volunteer.objects.all()]
    volunteers_stats = {
        'total': len(volunteers),
        'klar': sum(1 for v in volunteers if v.status == 'klar'),
        'opptatt': sum(1 for v in volunteers if v.status == 'opptatt'),
        'venter': sum(1 for v in volunteers if v.status == 'venter'),
    }
    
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

    CUTOFF_LON = 8.5725
    buildings_for_map =[]
    
    for b in buildings:
        b.zone = "Vest" if b.location.x < CUTOFF_LON else "Øst"
        b.adjusted_evacuation_time = int(b.evacuation_time_mins * delay_factor)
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
            'name': b.name, 'lat': b.location.y, 'lon': b.location.x,
            'pop': b.population, 'special': b.needs_special_care,
            'is_evacuated': False, 'zone': b.zone
        })

    volunteers_for_map =[]
    for v in volunteers:
        v.zone = "Vest" if v.location.x < CUTOFF_LON else "Øst"
        volunteers_for_map.append({
            'id': f"v_{v.id}", 'name': v.name, 'lat': v.location.y, 'lon': v.location.x,
            'vehicle': v.get_vehicle_type_display(), 'status': v.status, 'zone': v.zone
        })    

    recent_logs =[log async for log in Beredskapslogg.objects.all()[:5]]
    
    context = {
        'status': status, 'weather': weather, 'buildings': buildings,
        'time_to_impact_mins': time_to_impact_mins, 'impact_text': impact_text,
        'buildings_map_data': buildings_for_map, 'volunteers': volunteers,
        'volunteers_stats': volunteers_stats, 'volunteers_map_data': volunteers_for_map,
        'recent_logs': recent_logs, 'total_population': total_population,
        'evacuated_population': evacuated_population, 'evac_progress_percent': evac_progress_percent,
    }
    
    if request.htmx:
        return render(request, 'monitor/partials/status_widget.html', context)
    return render(request, 'monitor/dashboard.html', context)


async def send_sms_alert(request):
    """زر إطلاق الإنذار (UTLØS NØDVARSEL)"""
    if request.method == "POST":
        total_people = sum([b.population async for b in Building.objects.all()])
        
        await Beredskapslogg.objects.acreate(
            category='MANUAL',
            description=f"NØDVARSEL UTLØST: SMS sendt til {total_people} innbyggere."
        )
        
        demo_building = await Building.objects.afirst()
        demo_link = f"http://localhost:8060/safe/{demo_building.secure_token}/"
        
        demo_volunteer = await Volunteer.objects.afirst()
        if demo_volunteer and demo_volunteer.phone:
            telegram_msg = (
                f"🚨 <b>VARSLING 24 - VANG KOMMUNE</b> 🚨\n\n"
                f"<b>KRITISK VARSEL:</b> Fjellstatus er RØD!\n"
                f"Skutshorn er i kritisk bevegelse. Evakuer umiddelbart!\n\n"
                f"Gjelder: <b>{demo_building.name}</b>\n\n"
                f"👉 KLIKK HER NÅR DERE ER I SIKKERHET:\n{demo_link}"
            )
            await send_async_telegram_alert(demo_volunteer.phone, telegram_msg)
            
            # رقمك للاتصال الآلي
            min_ekte_telefon = "+4797380317"  
            await send_twilio_voice_call(min_ekte_telefon)

        return render(request, 'monitor/partials/toast_sms.html', {'total_people': total_people})


async def volunteer_mobile_view(request, token):
    volunteer = await Volunteer.objects.aget(secure_token=token)
    return render(request, 'monitor/volunteer_mobile.html', {'volunteer': volunteer})


async def volunteer_confirm_status(request, token, status_val):
    volunteer = await Volunteer.objects.aget(secure_token=token)
    if status_val in ['klar', 'opptatt']:
        volunteer.status = status_val
        await volunteer.asave()

        status_text = "KLAR TIL INNSATS" if status_val == 'klar' else "IKKE TILGJENGELIG"
        await Beredskapslogg.objects.acreate(
            category='VOLUNTEER',
            description=f"Frivillig ressurs: {volunteer.name} meldte status '{status_text}'."
        )
    return render(request, 'monitor/partials/response_volunteer.html', {'status': status_val, 'volunteer_name': volunteer.name})


async def official_report_view(request):
    logs =[log async for log in Beredskapslogg.objects.all()]
    status = await MountainStatus.objects.afirst()
    weather = await WeatherStatus.objects.afirst()
    buildings =[b async for b in Building.objects.all()]
    total_pop = sum(b.population for b in buildings)
    evac_pop = sum(b.population for b in buildings if b.is_evacuated)
    evac_percent = int((evac_pop / total_pop) * 100) if total_pop > 0 else 0
    volunteers =[v async for v in Volunteer.objects.all()]
    active_volunteers = sum(1 for v in volunteers if v.status == 'klar')
    
    context = {
        'logs': logs, 'status': status, 'weather': weather,
        'total_pop': total_pop, 'evac_pop': evac_pop, 'evac_percent': evac_percent,
        'active_volunteers': active_volunteers, 'total_volunteers': len(volunteers),
    }
    return render(request, 'monitor/official_report.html', context)


async def citizen_mobile_view(request, token):
    building = await Building.objects.aget(secure_token=token)
    return render(request, 'monitor/mobile_safety.html', {'building': building})


async def citizen_confirm_safe(request, token):
    building = await Building.objects.aget(secure_token=token)
    building.is_evacuated = True
    await building.asave()
    
    await Beredskapslogg.objects.acreate(
        category='MANUAL',
        description=f"✅ EVAKUERING BEKREFTET: {building.name} er nå i sikkerhet."
    )
    return render(request, 'monitor/partials/response_citizen.html')


async def trigger_digital_neighbor(request):
    if request.method == "POST":
        danger_building = await Building.objects.filter(is_evacuated=False).afirst()
        hero = await Volunteer.objects.filter(status='klar').afirst()
        
        if not danger_building or not hero:
            # رسالة خطأ بسيطة بدون قالب
            from django.http import HttpResponse
            return HttpResponse("<div class='text-red-500 font-bold p-2'>Krever en 'Klar' frivillig og en bygning i fare.</div>")

        await Beredskapslogg.objects.acreate(
            category='SYSTEM',
            description=f"🤖 AI DIGITAL NABO AKTIVERT: Omdirigerte {hero.name} til {danger_building.name}."
        )

        telegram_msg = (
            f"🆘 <b>KRISEALARM: DIGITAL NABO</b> 🆘\n\n"
            f"Hei <b>{hero.name}</b>!\n"
            f"Du er markert som KLAR, men vi ser at <b>{danger_building.name}</b> "
            f"(kun <b>45 meter</b> unna) IKKE har bekreftet evakuering!\n\n"
            f"👥 Personer i fare: <b>{danger_building.population}</b>\n\n"
            f"Kan du kjøre din {hero.get_vehicle_type_display()} dit NÅ?\n"
        )
        await send_async_telegram_alert(hero.phone, telegram_msg)

        return render(request, 'monitor/partials/toast_nabo.html', {
            'hero_name': hero.name, 
            'danger_building_name': danger_building.name
        })