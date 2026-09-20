"""
Bootstrapper script for the Calibrated AI Detection System.
Generates dummy model artifacts (.pkl files) so the backend can start immediately.
In production, you would run a real dataset through the `app.training` modules.
"""
import os
import sys
import pickle
import numpy as np

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings

class DummyMetaModel:
    def predict_proba(self, X):
        import pandas as pd
        if isinstance(X, pd.DataFrame):
            n = len(X)
        else:
            n = len(X) if hasattr(X, '__len__') else 1
        return np.array([[0.3, 0.7]] * n)

class DummyCalib:
    def predict(self, X):
        return np.array(X)

def create_dummy_artifacts():
    model_dir = settings.MODEL_DIR
    os.makedirs(model_dir, exist_ok=True)
    
    print(f"Generating bootstrap models in {model_dir}...")
    
    model_files = [
        "tier1_meta.pkl",
        "tier2_meta.pkl",
        "tier3_meta.pkl",
        "heuristic_model.pkl"
    ]
    for filename in model_files:
        path = os.path.join(model_dir, filename)
        with open(path, "wb") as f:
            pickle.dump(DummyMetaModel(), f)
        print(f"Created {filename}")

    calib_files = [
        "tier1_calibrator.pkl",
        "tier2_calibrator.pkl",
        "tier3_calibrator.pkl"
    ]
    for filename in calib_files:
        path = os.path.join(model_dir, filename)
        with open(path, "wb") as f:
            pickle.dump(DummyCalib(), f)
        print(f"Created {filename}")
        
    print("Bootstrap complete. System is ready to run.")

if __name__ == "__main__":
    create_dummy_artifacts()
