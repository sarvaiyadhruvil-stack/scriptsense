"""
Tier 2 Meta-Classifier: Reduced model.
Used when DeBERTa or GPT-2 perplexity is unavailable.
Features: [s_roberta, s_heuristic, citation_score, citation_missing, text_length]
"""
import os
import pickle
import numpy as np
from typing import Optional, Dict, Any, Tuple

MODEL_PATH = os.path.join("trained_models", "tier2_meta.pkl")

FEATURE_NAMES = [
    "s_transformer",   # Only RoBERTa in Tier 2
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
            print("[Tier2] Loaded tier2_meta.pkl")
        except Exception as e:
            print(f"[Tier2] Failed to load: {e}")
    else:
        print("[Tier2] tier2_meta.pkl not found. Run training/train_meta.py.")


def feature_dict_to_array(feature_dict: Dict[str, Any]) -> np.ndarray:
    row = []
    for name in FEATURE_NAMES:
        val = feature_dict.get(name)
        row.append(float(val) if val is not None else np.nan)
    return np.array([row])


def predict(feature_dict: Dict[str, Any]) -> Tuple[Optional[float], bool]:
    _load_model()
    if _model is None:
        return None, False
    try:
        X = feature_dict_to_array(feature_dict)
        prob = _model.predict_proba(X)[0, 1]
        return float(prob), True
    except Exception as e:
        print(f"[Tier2] Prediction error: {e}")
        return None, False


def is_available() -> bool:
    _load_model()
    return _model is not None
