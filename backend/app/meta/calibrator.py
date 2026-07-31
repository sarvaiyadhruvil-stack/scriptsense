"""
Probability calibration.
Loads per-tier calibrators (Platt scaling / isotonic regression).
Wraps meta-classifier outputs to produce calibrated probabilities.
"""
import os
import pickle
from typing import Optional
import numpy as np

CALIBRATOR_PATHS = {
    1: os.path.join("trained_models", "tier1_calibrator.pkl"),
    2: os.path.join("trained_models", "tier2_calibrator.pkl"),
    3: os.path.join("trained_models", "tier3_calibrator.pkl"),
}

_calibrators = {1: None, 2: None, 3: None}
_loaded = {1: False, 2: False, 3: False}


def _load_calibrator(tier: int):
    if _loaded[tier]:
        return
    _loaded[tier] = True
    path = CALIBRATOR_PATHS.get(tier)
    if path and os.path.exists(path):
        try:
            with open(path, "rb") as f:
                _calibrators[tier] = pickle.load(f)
            print(f"[Calibrator] Loaded tier{tier}_calibrator.pkl")
        except Exception as e:
            print(f"[Calibrator] Failed to load tier{tier}: {e}")
    else:
        print(f"[Calibrator] tier{tier}_calibrator.pkl not found. Using identity calibration.")


def calibrate(raw_probability: float, tier: int) -> float:
    """
    Applies probability calibration.
    If calibrator not available, applies a mild identity transform (no-op).
    Returns calibrated probability in [0.01, 0.99].
    """
    _load_calibrator(tier)
    calibrator = _calibrators.get(tier)

    if calibrator is None:
        # Identity: just clamp to valid range
        return round(min(max(raw_probability, 0.01), 0.99), 4)

    try:
        # IsotonicRegression and DummyCalib use .predict() on 1D arrays
        inp = np.array([raw_probability])
        result = calibrator.predict(inp)
        cal_prob = float(np.ravel(result)[0])
        return round(min(max(cal_prob, 0.01), 0.99), 4)
    except Exception as e:
        print(f"[Calibrator] Calibration error for tier{tier}: {e}")
        return round(min(max(raw_probability, 0.01), 0.99), 4)
