
import os
import django
import numpy as np
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'arythmi_ar.settings')
django.setup()

from core import ml_pipeline as mlp
from core.utils import process_ecg_record
from core.models import ECGRecord
from users.models import CustomUser
from django.core.files import File

def verify():
    print("=== SAMPLE CLASSIFICATION VERIFICATION ===")
    
    # Get or create a test user
    user, _ = CustomUser.objects.get_or_create(username='testuser', defaults={'email': 'test@test.com'})
    
    sample_dir = os.path.join(settings.BASE_DIR, 'dataset', 'sample_ecg_images')
    samples = [
        ('normal_ecg.png', 'N'),
        ('atrial_arrhythmia_svt_ecg.png', 'S'),
        ('ventricular_arrhythmia_ecg.png', 'V'),
        ('fusion_beat_ecg.png', 'F'),
        ('unknown_beat_ecg.png', 'Q'),
    ]
    
    results = []
    for filename, expected_class in samples:
        filepath = os.path.join(sample_dir, filename)
        if not os.path.exists(filepath):
            results.append(f"{filename}: File not found")
            continue
            
        # Create a temporary ECGRecord
        record = ECGRecord.objects.create(
            user=user,
            original_filename=filename,
            status='pending'
        )
        with open(filepath, 'rb') as f:
            record.ecg_file.save(filename, File(f), save=True)
            
        # Process the record
        success, pred_or_error = process_ecg_record(record.pk)
        
        if success:
            pred = pred_or_error
            results.append(f"{filename:30} -> Predicted: {pred.predicted_class} (Expected: {expected_class}) | Region: {pred.heart_region} | Confidence: {pred.confidence:.2f}")
        else:
            results.append(f"{filename:30} -> FAILED: {pred_or_error}")
            
    import json
    with open('verify_results.json', 'w') as f:
        json.dump(results, f, indent=4)
    
    for r in results:
        print(r)

if __name__ == "__main__":
    verify()
