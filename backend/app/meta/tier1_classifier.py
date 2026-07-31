"""
Tier 1 Meta-Classifier: Full model using all signals.
Uses LightGBM (supports NaN natively) for the feature vector:
[s_transformer, agreement, s_perplexity, burstiness, s_heuristic,
 citation_score, citation_missing, text_length, genre]
Falls back to LogisticRegression if lightgbm unavailable.
"""
import os
import pickle
import numpy as np
from typing import Optional, Dict, Any, Tuple

MODEL_PATH = os.path.join("trained_models", "tier1_meta.pkl")

FEATURE_NAMES = [
    "s_transformer",
    "agreement",
    "s_perplexity",
    "burstiness",
    "s_heuristic",
    "citation_score",
    "citation_missing",
    "text_length",
    "genre",
]

_model = None
_model_loaded = False


def _load_model():
    global _model, _model_loaded
    if _model_loaded:
        return
    _model_loaded = True
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, "rb") as f:
                _model = pickle.load(f)
            print("[Tier1] Loaded tier1_meta.pkl")
        except Exception as e:
            print(f"[Tier1] Failed to load: {e}")
    else:
        print("[Tier1] tier1_meta.pkl not found. Run training/train_meta.py.")


def feature_dict_to_array(feature_dict: Dict[str, Any]) -> np.ndarray:
    """Converts feature dict to numpy array with NaN for missing values."""
    row = []
    for name in FEATURE_NAMES:
        val = feature_dict.get(name)
        if val is None:
            row.append(np.nan)
        else:
            row.append(float(val))
    return np.array([row])


def predict(feature_dict: Dict[str, Any]) -> Tuple[Optional[float], bool]:
    """
    Returns (raw_probability, is_available).
    raw_probability is in [0, 1] or None if model unavailable.
    """
    _load_model()
    if _model is None:
        return None, False

    try:
        X = feature_dict_to_array(feature_dict)
        prob = _model.predict_proba(X)[0, 1]
        return float(prob), True
    except Exception as e:
        print(f"[Tier1] Prediction error: {e}")
        return None, False


def is_available() -> bool:
    _load_model()
    return _model is not None
