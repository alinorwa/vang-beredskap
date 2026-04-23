from django.urls import path
from . import views

app_name = 'monitor'

urlpatterns =[
    path('', views.dashboard, name='dashboard'),
     # أضفنا هذا السطر لاستقبال طلب الـ SMS
    path('send-sms/', views.send_sms_alert, name='send_sms_alert'), 
    path('report/', views.official_report_view, name='official_report'),

    # 🌟 روابط أسطول المتطوعين (Dugnad)
    path('dugnad/<uuid:token>/', views.volunteer_mobile_view, name='volunteer_mobile'),
    path('dugnad/<uuid:token>/status/<str:status_val>/', views.volunteer_confirm_status, name='volunteer_confirm'),

     # 🌟 الروابط الجديدة: ميزة "أنا آمن" للمواطنين والمباني
    path('safe/<uuid:token>/', views.citizen_mobile_view, name='citizen_mobile'),
    path('safe/<uuid:token>/confirm/', views.citizen_confirm_safe, name='citizen_confirm'),
     # 🌟 رابط الذكاء الاصطناعي للجار الرقمي
    path('ai-nabo/', views.trigger_digital_neighbor, name='digital_neighbor'),
    path('reset-system/', views.reset_system_view, name='reset_system'),
    
]