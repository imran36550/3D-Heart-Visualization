from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('upload/', views.upload_ecg, name='upload_ecg'),
    path('history/', views.upload_history, name='upload_history'),
    path('result/<int:record_id>/', views.view_my_result, name='my_result'),
]
