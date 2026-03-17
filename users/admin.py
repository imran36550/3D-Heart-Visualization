from django.contrib import admin
from .models import CustomUser

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'first_name', 'last_name', 'email', 'user_type', 'is_staff']
    list_filter = ['user_type', 'is_staff']
    search_fields = ['username', 'email']
