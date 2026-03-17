from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegistrationForm
from core.models import ECGRecord
from core.utils import process_ecg_record


def home(request):
    return render(request, 'home.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('user_dashboard')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome, {user.first_name}! Your account has been created.')
            return redirect('user_dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'users/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')
        return redirect('user_dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if user.is_staff:
                return redirect('admin_dashboard')
            return redirect('user_dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'users/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def user_dashboard(request):
    records = ECGRecord.objects.filter(user=request.user).order_by('-upload_date')
    context = {
        'records': records,
        'total_uploads': records.count(),
        'completed': records.filter(status='completed').count(),
        'pending': records.filter(status__in=['pending', 'processing']).count(),
    }
    return render(request, 'users/dashboard.html', context)


@login_required
def upload_ecg(request):
    if request.method == 'POST':
        ecg_file = request.FILES.get('ecg_file')
        notes = request.POST.get('notes', '')
        if ecg_file:
            allowed_exts = ['.csv', '.txt', '.dat', '.png', '.jpg', '.jpeg']
            import os
            ext = os.path.splitext(ecg_file.name)[-1].lower()
            if ext not in allowed_exts:
                messages.error(request, 'Invalid file type. Please upload CSV, TXT, DAT, or ECG images (PNG/JPG).')
                return redirect('upload_ecg')
            record = ECGRecord.objects.create(
                user=request.user,
                ecg_file=ecg_file,
                original_filename=ecg_file.name,
                notes=notes,
            )
            # Process immediately (in production, use Celery)
            success, result = process_ecg_record(record.id)
            if success:
                messages.success(request, 'ECG uploaded and analyzed successfully!')
            else:
                messages.warning(request, f'ECG uploaded but analysis encountered an issue: {result}')
            return redirect('upload_history')
        else:
            messages.error(request, 'Please select an ECG file to upload.')
    return render(request, 'users/upload_ecg.html')


@login_required
def upload_history(request):
    records = ECGRecord.objects.filter(user=request.user).order_by('-upload_date')
    return render(request, 'users/upload_history.html', {'records': records})


@login_required
def view_my_result(request, record_id):
    record = get_object_or_404(ECGRecord, pk=record_id, user=request.user)
    prediction = getattr(record, 'prediction', None)
    twin = getattr(record, 'digital_twin', None)
    return render(request, 'users/my_result.html', {
        'record': record,
        'prediction': prediction,
        'twin': twin,
    })
