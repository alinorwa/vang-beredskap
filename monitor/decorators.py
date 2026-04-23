# app/monitor/decorators.py
import functools
from django.core.cache import cache
from django.http import HttpResponseForbidden

def async_rate_limit(calls=5, period=60):
    """
    جدار حماية ذكي: يمنع أي IP من إرسال طلبات أكثر من (calls) خلال (period) ثانية.
    """
    def decorator(view_func):
        @functools.wraps(view_func)
        async def _wrapped_view(request, *args, **kwargs):
            # 1. جلب رقم الـ IP الحقيقي للمستخدم
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')

            # 2. إنشاء مفتاح سري في الذاكرة (مثال: ratelimit_192.168.1.1_/safe/123/)
            cache_key = f"ratelimit_{ip}_{request.path}"
            
            # 3. استخدام ميزة Async Cache في Django 6 لمعرفة عدد الطلبات السابقة
            request_count = await cache.aget(cache_key, 0)

            # 4. إذا تجاوز الحد المسموح، نوقفه فوراً (Drop Request)!
            if request_count >= calls:
                error_html = """
                <div style='background-color:#1e293b; color:white; height:100vh; display:flex; flex-direction:column; align-items:center; justify-content:center; font-family:sans-serif; padding:20px; text-align:center;'>
                    <span style='font-size:5rem;'>🛑</span>
                    <h1 style='color:#ef4444;'>Sikkerhetsblokkering (429)</h1>
                    <p style='font-size:1.2rem; color:#cbd5e1;'>For mange forespørsler oppdaget fra din IP-adresse.</p>
                    <p style='color:#94a3b8; margin-top:10px;'>For å beskytte krisesystemet mot overbelastning (DDoS), er du midlertidig blokkert. Prøv igjen om 1 minutt.</p>
                </div>
                """
                return HttpResponseForbidden(error_html)

            # 5. إذا كان بريئاً، نزيد العداد +1 ونسمح له بالمرور
            await cache.aset(cache_key, request_count + 1, timeout=period)
            
            return await view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator