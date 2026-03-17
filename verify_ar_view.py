
import os
import django
from django.test import RequestFactory
from django.contrib.auth import get_user_model

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'arythmi_ar.settings')
django.setup()

from admin_app.views import ar_visualization
from core.models import ECGRecord, Prediction

def verify():
    User = get_user_model()
    admin_user = User.objects.filter(is_staff=True).first()
    record = ECGRecord.objects.last()
    
    if not record:
        print("No ECG records found.")
        return

    factory = RequestFactory()
    request = factory.get(f'/admin-portal/ar/{record.pk}/')
    request.user = admin_user
    
    response = ar_visualization(request, record.pk)
    html = response.content.decode('utf-8')
    
    print(f"Record PK: {record.pk}")
    
    prediction = getattr(record, 'prediction', None)
    if not prediction:
        print("! No prediction linked to this record. Attempting to find any prediction...")
        prediction = Prediction.objects.last()
        if prediction:
            print(f"! Using Prediction PK: {prediction.pk} (Linked to Record PK: {prediction.record.pk})")
            record = prediction.record
            response = ar_visualization(request, record.pk)
            html = response.content.decode('utf-8')
    
    if prediction:
        expected_pct = int(prediction.confidence * 100)
        expected_str = f"{expected_pct}% conf"
        if expected_str in html:
            print(f"✓ Confidence percentage ({expected_str}) found in HTML.")
        else:
            print(f"✗ Confidence string '{expected_str}' not found in HTML.")
            if "conf" in html:
                idx = html.find("conf")
                print("Snippet around 'conf':", html[idx-20:idx+20])
    else:
        print("✗ No predictions found in database.")
    
    # Check for Lead II canvas
    if 'id="ecg-lead-ii"' in html:
        print("✓ Lead II canvas found.")
    else:
        print("✗ Lead II canvas missing.")

    print("✓ AR view HTML verification complete.")

if __name__ == "__main__":
    verify()
