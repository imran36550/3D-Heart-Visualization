from django.contrib import admin
from .models import ECGRecord, Prediction, DigitalTwin

@admin.register(ECGRecord)
class ECGRecordAdmin(admin.ModelAdmin):
    list_display = ['pk', 'user', 'original_filename', 'status', 'upload_date']
    list_filter = ['status']
    search_fields = ['user__username', 'original_filename']

@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ['pk', 'record', 'predicted_class', 'confidence', 'heart_rate', 'heart_region']
    list_filter = ['predicted_class', 'heart_region']

@admin.register(DigitalTwin)
class DigitalTwinAdmin(admin.ModelAdmin):
    list_display = ['pk', 'record', 'heart_rate', 'arrhythmia_type', 'affected_region']
