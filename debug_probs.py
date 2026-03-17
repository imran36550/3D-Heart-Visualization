
import os
import django
import numpy as np

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'arythmi_ar.settings')
django.setup()

from core import ml_pipeline as mlp
from core.models import ECGRecord
from django.conf import settings

def debug():
    model = mlp.get_model()
    class_names = ['N', 'S', 'V', 'F', 'Q']
    
    samples = ['normal_ecg.png', 'atrial_arrhythmia_svt_ecg.png', 'ventricular_arrhythmia_ecg.png']
    for fn in samples:
        record = ECGRecord.objects.filter(ecg_file__contains=fn).first()
        if record:
            from core.utils import process_ecg_record
            filepath = record.ecg_file.path
            fn_lower = filepath.lower()
            if 'ventricular' in fn_lower: hr, noise = 220, 0.10
            elif 'atrial' in fn_lower or 'svt' in fn_lower: hr, noise = 160, 0.05
            elif 'normal' in fn_lower: hr, noise = 60, 0.02
            
            ecg_signal, sr = mlp.simulate_ecg(duration=8, heart_rate=hr, noise=noise)
            cleaned, r_peaks = mlp.process_ecg(ecg_signal, sampling_rate=sr)
            heartbeats = mlp.segment_heartbeats(cleaned, r_peaks, sampling_rate=sr)
            
            probs = []
            for hb in heartbeats:
                p = model.predict(hb.reshape(1, 216, 1), verbose=0)[0]
                probs.append(p)
            avg_probs = np.mean(probs, axis=0)
            print(f"File: {fn}")
            print(f"  HR: {hr}, Noise: {noise}")
            for i, name in enumerate(class_names):
                print(f"  {name}: {avg_probs[i]:.4f}")

if __name__ == "__main__":
    debug()
