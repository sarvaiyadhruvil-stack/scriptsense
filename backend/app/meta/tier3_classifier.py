"""
Tier 3 Meta-Classifier: Heuristic-only fallback.
Used when no transformer or perplexity model is available.
Features: [s_heuristic, citation_score, citation_missing, text_length]
Always returns confidence='Low', fallback='heuristic_fallback'.
"""
import os
import pickle
import numpy as np
from typing import Optional, Dict, Any, Tuple

MODEL_PATH = os.path.join("trained_models", "tier3_meta.pkl")

FEATURE_NAMES = [
    "s_heuristic",
    "citation_score",
    "citation_missing",
    "text_length",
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
            print("[Tier3] Loaded tier3_meta.pkl")
        except Exception as e:
            print(f"[Tier3] Failed to load: {e}")
    else:
        print("[Tier3] tier3_meta.pkl not found. Run training/train_meta.py.")


def feature_dict_to_array(feature_dict: Dict[str, Any]) -> np.ndarray:
    row = []
    for name in FEATURE_NAMES:
        val = feature_dict.get(name)
        row.append(float(val) if val is not None else np.nan)
    return np.array([row])


def predict(feature_dict: Dict[str, Any]) -> Tuple[Optional[float], bool]:
    _load_model()
    if _model is None:
        # Ultimate fallback: use s_heuristic directly
        heuristic = feature_dict.get("s_heuristic")
        if heuristic is not None:
            return float(heuristic), True
        return 0.5, True  # Completely neutral when nothing available
    try:
        X = feature_dict_to_array(feature_dict)
        prob = _model.predict_proba(X)[0, 1]
        return float(prob), True
    except Exception as e:
        print(f"[Tier3] Prediction error: {e}")
        heuristic = feature_dict.get("s_heuristic")
        return float(heuristic) if heuristic is not None else 0.5, True


def is_available() -> bool:
    return True  # Tier 3 is always available (ultimate fallback)
