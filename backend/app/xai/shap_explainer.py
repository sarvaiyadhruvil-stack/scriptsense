"""
SHAP-based explainability for meta-classifiers.
Uses TreeExplainer for LightGBM/GradientBoosting (Tier 1).
Uses LinearExplainer for LogisticRegression (Tier 2/3).
Explanations are tied directly to actual model outputs.
"""
import os
import numpy as np
from typing import Dict, Any, Optional, List

FEATURE_NAMES_T1 = [
    "s_transformer", "agreement", "s_perplexity", "burstiness",
    "s_heuristic", "citation_score", "citation_missing", "text_length", "genre"
]
FEATURE_NAMES_T2 = ["s_transformer", "s_heuristic", "citation_score", "citation_missing", "text_length"]
FEATURE_NAMES_T3 = ["s_heuristic", "citation_score", "citation_missing", "text_length"]

FEATURE_LABELS = {
    "s_transformer": "Transformer Ensemble",
    "agreement": "Model Agreement",
    "s_perplexity": "Perplexity (normalized)",
    "burstiness": "Burstiness",
    "s_heuristic": "Linguistic Heuristics",
    "citation_score": "Citation Suspicion",
    "citation_missing": "Citation Absent",
    "text_length": "Text Length",
    "genre": "Detected Genre",
}

_explainer_cache = {1: None, 2: None, 3: None}
_explainer_loaded = {1: False, 2: False, 3: False}


def _get_model(tier: int):
    """Gets the underlying (uncalibrated) sklearn/lgbm model for SHAP."""
    try:
        if tier == 1:
            from app.meta.tier1_classifier import _model, _load_model
            _load_model()
            return _model
        elif tier == 2:
            from app.meta.tier2_classifier import _model, _load_model
            _load_model()
            return _model
        elif tier == 3:
            from app.meta.tier3_classifier import _model, _load_model
            _load_model()
            return _model
    except Exception:
        return None


def _get_feature_names(tier: int) -> List[str]:
    if tier == 1:
        return FEATURE_NAMES_T1
    elif tier == 2:
        return FEATURE_NAMES_T2
    return FEATURE_NAMES_T3


def _build_explainer(tier: int):
    if _explainer_loaded[tier]:
        return _explainer_cache[tier]
    _explainer_loaded[tier] = True

    model = _get_model(tier)
    if model is None:
        return None

    try:
        import shap
        model_type = type(model).__name__.lower()
        if any(kw in model_type for kw in ["lightgbm", "lgbm", "gradient", "forest", "tree", "xgb"]):
            explainer = shap.TreeExplainer(model)
        elif "logistic" in model_type or "linear" in model_type:
            # Use a background dataset of zeros for LinearExplainer
            n_features = len(_get_feature_names(tier))
            background = np.zeros((1, n_features))
            explainer = shap.LinearExplainer(model, background, feature_perturbation="interventional")
        else:
            # Generic KernelExplainer fallback (slow but general)
            n_features = len(_get_feature_names(tier))
            background = np.zeros((1, n_features))
            explainer = shap.KernelExplainer(model.predict_proba, background)

        _explainer_cache[tier] = explainer
        return explainer
    except Exception as e:
        print(f"[SHAP] Failed to build explainer for tier{tier}: {e}")
        return None


def explain(
    feature_dict: Dict[str, Any],
    tier: int = 1,
) -> Dict[str, Any]:
    """
    Generates SHAP explanation for a given feature vector.
    Returns:
        top_features: list of {name, label, shap_value, contribution_pct} sorted by |shap|
        raw_shap: dict of feature_name -> shap_value
        baseline: model base value (expected output)
        status: 'success' | 'unavailable' | 'error'
    """
    feature_names = _get_feature_names(tier)

    # Build feature array
    row = []
    for name in feature_names:
        val = feature_dict.get(name)
        row.append(float(val) if val is not None else np.nan)
    X = np.array([row])

    explainer = _build_explainer(tier)

    if explainer is None:
        # Fallback: return approximate linear contributions from feature values
        return _fallback_explain(feature_dict, feature_names, tier)

    try:
        shap_values = explainer.shap_values(X)

        # shap_values shape varies by model type
        if isinstance(shap_values, list):
            # For binary classifiers: [class0_shap, class1_shap]
            sv = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
        else:
            sv = shap_values[0]

        raw_shap = {name: round(float(sv[i]), 4) for i, name in enumerate(feature_names)}
        total_abs = sum(abs(v) for v in raw_shap.values()) or 1.0

        top_features = sorted(
            [
                {
                    "name": name,
                    "label": FEATURE_LABELS.get(name, name),
                    "shap_value": raw_shap[name],
                    "contribution_pct": round(abs(raw_shap[name]) / total_abs * 100, 1),
                }
                for name in feature_names
            ],
            key=lambda x: abs(x["shap_value"]),
            reverse=True,
        )

        baseline = float(explainer.expected_value[1]) if isinstance(explainer.expected_value, (list, np.ndarray)) else float(explainer.expected_value)

        return {
            "top_features": top_features,
            "raw_shap": raw_shap,
            "baseline": round(baseline, 4),
            "status": "success",
        }

    except Exception as e:
        print(f"[SHAP] Explanation error: {e}")
        return _fallback_explain(feature_dict, feature_names, tier)


def _fallback_explain(
    feature_dict: Dict[str, Any],
    feature_names: List[str],
    tier: int,
) -> Dict[str, Any]:
    """
    Approximate linear explanation when SHAP is unavailable.
    Uses heuristic weights proportional to known signal importance.
    """
    # Heuristic importance weights (relative, not absolute)
    weights = {
        "s_transformer": 0.35,
        "agreement": 0.10,
        "s_perplexity": 0.20,
        "burstiness": 0.12,
        "s_heuristic": 0.15,
        "citation_score": 0.04,
        "citation_missing": 0.02,
        "text_length": 0.01,
        "genre": 0.01,
    }

    contribs = {}
    for name in feature_names:
        val = feature_dict.get(name)
        w = weights.get(name, 0.05)
        if val is not None:
            contribs[name] = round(float(val - 0.5) * w, 4)  # Deviation from neutral
        else:
            contribs[name] = 0.0

    total_abs = sum(abs(v) for v in contribs.values()) or 1.0
    top_features = sorted(
        [
            {
                "name": name,
                "label": FEATURE_LABELS.get(name, name),
                "shap_value": contribs[name],
                "contribution_pct": round(abs(contribs[name]) / total_abs * 100, 1),
            }
            for name in feature_names
        ],
        key=lambda x: abs(x["shap_value"]),
        reverse=True,
    )

    return {
        "top_features": top_features,
        "raw_shap": contribs,
        "baseline": 0.5,
        "status": "fallback_approximate",
    }
