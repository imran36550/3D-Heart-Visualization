from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count
from core.models import ECGRecord, Prediction, DigitalTwin
from users.models import CustomUser
import json


def is_admin(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(is_admin, login_url='/login/')
def admin_dashboard(request):
    total_patients = CustomUser.objects.filter(is_staff=False).count()
    total_records = ECGRecord.objects.count()
    arrhythmia_cases = Prediction.objects.exclude(predicted_class='N').count()
    completed = ECGRecord.objects.filter(status='completed').count()

    # Stats for classes
    class_stats = {}
    for cls in ['N', 'S', 'V', 'F', 'Q']:
        class_stats[cls] = Prediction.objects.filter(predicted_class=cls).count()

    recent_records = ECGRecord.objects.order_by('-upload_date')[:10]
    context = {
        'total_patients': total_patients,
        'total_records': total_records,
        'arrhythmia_cases': arrhythmia_cases,
        'completed': completed,
        'class_stats': class_stats,
        'class_stats_json': json.dumps(class_stats),
        'recent_records': recent_records,
    }
    return render(request, 'admin_app/dashboard.html', context)


@user_passes_test(is_admin, login_url='/login/')
def patient_list(request):
    patients = CustomUser.objects.filter(is_staff=False).order_by('first_name')
    patient_data = []
    for patient in patients:
        records = ECGRecord.objects.filter(user=patient)
        patient_data.append({
            'patient': patient,
            'total_records': records.count(),
            'latest': records.order_by('-upload_date').first(),
        })
    return render(request, 'admin_app/patient_list.html', {'patient_data': patient_data})


@user_passes_test(is_admin, login_url='/login/')
def ecg_record_list(request):
    records = ECGRecord.objects.order_by('-upload_date')
    return render(request, 'admin_app/ecg_record_list.html', {'records': records})


@user_passes_test(is_admin, login_url='/login/')
def analyze_ecg(request, record_id):
    record = get_object_or_404(ECGRecord, pk=record_id)
    prediction = getattr(record, 'prediction', None)
    twin = getattr(record, 'digital_twin', None)

    if request.method == 'POST' and record.status in ('pending', 'failed'):
        from core.utils import process_ecg_record
        success, result = process_ecg_record(record_id)
        if success:
            messages.success(request, 'ECG analysis completed.')
        else:
            messages.error(request, f'Analysis failed: {result}')
        return redirect('analyze_ecg', record_id=record_id)

    class_probs = {}
    if prediction:
        class_probs = prediction.get_all_class_probs()

    # ECG waveform data for chart
    waveform_data = []
    if twin and twin.ecg_waveform_data:
        waveform_data = json.loads(twin.ecg_waveform_data)

    context = {
        'record': record,
        'prediction': prediction,
        'twin': twin,
        'class_probs': class_probs,
        'class_probs_json': json.dumps(class_probs),
        'waveform_data_json': json.dumps(waveform_data),
    }
    return render(request, 'admin_app/analyze_ecg.html', context)


@user_passes_test(is_admin, login_url='/login/')
def heart_visualization(request, record_id):
    record = get_object_or_404(ECGRecord, pk=record_id)
    prediction = getattr(record, 'prediction', None)
    twin = getattr(record, 'digital_twin', None)
    waveform_data = []
    if twin and twin.ecg_waveform_data:
        waveform_data = json.loads(twin.ecg_waveform_data)
    class_probs = {}
    if prediction:
        class_probs = prediction.get_all_class_probs()
    context = {
        'record': record,
        'prediction': prediction,
        'twin': twin,
        'waveform_data_json': json.dumps(waveform_data),
        'class_probs_json': json.dumps(class_probs),
        'heart_rate': twin.heart_rate if twin else 72,
        'affected_region': prediction.heart_region if prediction else 'normal',
        'predicted_class': prediction.predicted_class if prediction else 'N',
    }
    return render(request, 'admin_app/heart_visualization.html', context)


@user_passes_test(is_admin, login_url='/login/')
def ar_visualization(request, record_id):
    record = get_object_or_404(ECGRecord, pk=record_id)
    prediction = getattr(record, 'prediction', None)
    twin = getattr(record, 'digital_twin', None)
    waveform_data = []
    if twin and twin.ecg_waveform_data:
        waveform_data = json.loads(twin.ecg_waveform_data)
    class_probs = {}
    if prediction:
        class_probs = prediction.get_all_class_probs()
    context = {
        'record': record,
        'prediction': prediction,
        'twin': twin,
        'waveform_data_json': json.dumps(waveform_data),
        'class_probs_json': json.dumps(class_probs),
        'heart_rate': twin.heart_rate if twin else 72,
        'affected_region': prediction.heart_region if prediction else 'normal',
        'predicted_class': prediction.predicted_class if prediction else 'N',
        'confidence_pct': (prediction.confidence * 100) if prediction else 0,
    }
    return render(request, 'admin_app/ar_visualization.html', context)
