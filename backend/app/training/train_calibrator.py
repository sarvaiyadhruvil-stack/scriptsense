"""
Trains the Isotonic Regression calibrators for the meta-classifiers.
Ensures outputs represent true probabilities.
"""
import os
import pickle
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss
from app.core.config import settings

MODEL_DIR = os.path.join(settings.BASE_DIR, "trained_models")

def train_calibrator(calib_df: pd.DataFrame, tier: int, model):
    """
    Trains a calibrator for a specific tier using a hold-out calibration set.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    y_calib = calib_df["label"]
    X_calib = calib_df.drop(columns=["label"])
    
    if tier == 2:
        drop_cols = ["s_transformer", "agreement"]
        X_calib = X_calib.drop(columns=[c for c in drop_cols if c in X_calib.columns])
        
    raw_preds = model.predict_proba(X_calib)[:, 1]
    
    print(f"--- Calibrating Tier {tier} ---")
    pre_brier = brier_score_loss(y_calib, raw_preds)
    print(f"Pre-calibration Brier Score: {pre_brier:.4f}")
    
    ir = IsotonicRegression(out_of_bounds='clip')
    ir.fit(raw_preds, y_calib)
    
    calib_preds = ir.predict(raw_preds)
    post_brier = brier_score_loss(y_calib, calib_preds)
    print(f"Post-calibration Brier Score: {post_brier:.4f}")
    
    calib_path = os.path.join(MODEL_DIR, f"tier{tier}_calibrator.pkl")
    with open(calib_path, "wb") as f:
        pickle.dump(ir, f)
    print(f"Saved calibrator to {calib_path}")
    
    return ir
