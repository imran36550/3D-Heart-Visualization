"""
Management command: python manage.py setup_arythmi
Creates admin user, generates synthetic ECG dataset, and trains the initial CNN model.
"""
import os
import json
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Set up ArythmiAR: create admin, generate dataset, train initial CNN model.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=== ArythmiAR Setup ==='))
        self._create_dirs()
        self._generate_dataset()
        self._train_model()
        self._create_admin()
        self.stdout.write(self.style.SUCCESS('\n✓ Setup complete! Run: python manage.py runserver'))

    def _create_dirs(self):
        dirs = [
            settings.MEDIA_ROOT / 'ecg_uploads',
            settings.MEDIA_ROOT / 'ecg_plots',
            settings.MEDIA_ROOT / 'gradcam',
            settings.MEDIA_ROOT / 'rpeak_plots',
            settings.BASE_DIR / 'ml_model',
            settings.BASE_DIR / 'dataset',
            settings.BASE_DIR / 'dataset' / 'sample_ecg_images',
            settings.STATICFILES_DIRS[0],
        ]
        for d in dirs:
            os.makedirs(d, exist_ok=True)
        self.stdout.write('  ✓ Directories created')

    def _generate_dataset(self):
        """Generate synthetic MITBIH-style CSV data and sample ECG images."""
        self.stdout.write('  Generating synthetic ECG dataset...')
        try:
            import neurokit2 as nk
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt

            dataset_dir = settings.BASE_DIR / 'dataset'
            img_dir = dataset_dir / 'sample_ecg_images'
            sr = 360

            # Sample types with clear filenames for classification testing
            samples = {
                'normal_ecg': {'hr': 60, 'label': 'Normal Sinus Rhythm', 'color': '#00ff66'},
                'atrial_arrhythmia_svt_ecg': {'hr': 130, 'label': 'Atrial Arrhythmia (SVT)', 'color': '#ffaa00'},
                'ventricular_arrhythmia_ecg': {'hr': 160, 'label': 'Ventricular Arrhythmia', 'color': '#ff3355'},
                'fusion_beat_ecg': {'hr': 90, 'label': 'Fusion Beat', 'color': '#9966ff'},
                'unknown_beat_ecg': {'hr': 45, 'label': 'Unknown Beat Type', 'color': '#aaaacc'},
            }

            for fname, info in samples.items():
                ecg = nk.ecg_simulate(duration=8, sampling_rate=sr, heart_rate=info['hr'], noise=0.04)
                t = np.arange(len(ecg)) / sr
                fig, ax = plt.subplots(figsize=(14, 3.5), facecolor='#0d1b2a')
                ax.set_facecolor('#0d1b2a')
                ax.plot(t, ecg, color=info['color'], linewidth=1.3)
                ax.set_title(info['label'], color=info['color'], fontsize=13, fontweight='bold')
                ax.tick_params(colors='#aaaaaa')
                ax.set_xlabel('Time (s)', color='#aaaaaa')
                ax.set_ylabel('Amplitude (mV)', color='#aaaaaa')
                for spine in ax.spines.values():
                    spine.set_color('#1e3a5f')
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                save_path = img_dir / f'{fname}.png'
                plt.savefig(save_path, dpi=100, bbox_inches='tight', facecolor='#0d1b2a')
                plt.close(fig)

            # Generate synthetic MITBIH-style train CSV (250 samples)
            rows = []
            for cls_idx in range(5):
                for _ in range(50):
                    hr = [60, 130, 160, 90, 45][cls_idx]
                    ecg = nk.ecg_simulate(duration=1.5, sampling_rate=sr, heart_rate=hr, noise=0.05)
                    seg = ecg[:216]
                    row = list(seg) + [cls_idx]
                    rows.append(row)

            import pandas as pd
            cols = [f't{i}' for i in range(216)] + ['label']
            df = pd.DataFrame(rows, columns=cols)
            df.sample(frac=1).reset_index(drop=True).to_csv(dataset_dir / 'MITBIH_train.csv', index=False)
            df.sample(50).reset_index(drop=True).to_csv(dataset_dir / 'MITBIH_test.csv', index=False)
            self.stdout.write('  ✓ Sample ECG images saved to dataset/sample_ecg_images/')
            self.stdout.write('  ✓ MITBIH_train.csv and MITBIH_test.csv generated')
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  ⚠ Dataset generation failed: {e}'))

    def _train_model(self):
        """Train the CNN model on synthetic data."""
        self.stdout.write('  Training CNN arrhythmia model...')
        try:
            from core.ml_pipeline import build_cnn_model, simulate_ecg, process_ecg, segment_heartbeats
            
            sr = 360
            X, y = [], []
            # Use heart rates corresponding to classes: N, S, V, F, Q
            for cls_idx, (hr, noise) in enumerate([(60, 0.02), (160, 0.05), (220, 0.10), (100, 0.03), (40, 0.15)]):
                # Generate 100 simulations per class for robust training
                for _ in range(100):
                    ecg, sr_sim = simulate_ecg(duration=10, heart_rate=hr, noise=noise)
                    # Process and segment exactly like the inference pipeline
                    cleaned, r_peaks = process_ecg(ecg, sampling_rate=sr_sim)
                    heartbeats = segment_heartbeats(cleaned, r_peaks, sampling_rate=sr_sim)
                    if heartbeats:
                        X.extend(heartbeats)
                        y.extend([cls_idx] * len(heartbeats))

            X = np.array(X)[..., np.newaxis].astype(np.float32)
            y = np.array(y)

            # Shuffle the dataset
            indices = np.random.permutation(len(X))
            X, y = X[indices], y[indices]

            model = build_cnn_model()
            # Train with enough epochs to distinguish heart rate features
            model.fit(X, y, epochs=40, batch_size=32, validation_split=0.2, verbose=1)

            model_path = settings.BASE_DIR / 'ml_model' / 'arrhythmia_cnn.h5'
            model.save(str(model_path))
            self.stdout.write(f'  ✓ CNN model trained on {len(X)} heartbeats and saved to ml_model/arrhythmia_cnn.h5')
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  ⚠ Model training failed: {e}'))

    def _create_admin(self):
        """Create default admin if none exists."""
        from users.models import CustomUser
        try:
            if not CustomUser.objects.filter(is_superuser=True).exists():
                CustomUser.objects.create_superuser(
                    username='admin',
                    email='admin@arythmi.ar',
                    password='Admin@1234',
                    first_name='Admin',
                    last_name='ArythmiAR',
                    user_type='admin',
                )
                self.stdout.write('  ✓ Default admin created: username=admin / password=Admin@1234')
            else:
                self.stdout.write('  ✓ Admin already exists — skipping')
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'  ⚠ Admin creation failed: {e}'))
