from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('patients/', views.patient_list, name='patient_list'),
    path('records/', views.ecg_record_list, name='ecg_record_list'),
    path('analyze/<int:record_id>/', views.analyze_ecg, name='analyze_ecg'),
    path('heart/<int:record_id>/', views.heart_visualization, name='heart_visualization'),
    path('ar/<int:record_id>/', views.ar_visualization, name='ar_visualization'),
]
