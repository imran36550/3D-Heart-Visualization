
import os
import django
import numpy as np

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'arythmi_ar.settings')
django.setup()

from core import ml_pipeline as mlp
from django.conf import settings

def check():
    path = os.path.join(settings.BASE_DIR, 'ml_model', 'arrhythmia_cnn.h5')
    print(f"Model path: {path}")
    print(f"Exists: {os.path.exists(path)}")
    if os.path.exists(path):
        import tensorflow as tf
        model = tf.keras.models.load_model(path)
        print(f"Model layers: {len(model.layers)}")
        # Check first layer weights
        w = model.layers[0].get_weights()
        if w:
            print(f"Weight mean: {np.mean(w[0])}")
        else:
            print("No weights found!")
            
    model2 = mlp.get_model()
    w2 = model2.layers[0].get_weights()
    print(f"Loaded model weight mean: {np.mean(w2[0])}")

if __name__ == "__main__":
    check()
