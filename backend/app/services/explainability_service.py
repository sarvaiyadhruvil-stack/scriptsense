"""
Deprecated.
Explainability is now driven by SHAP values in app.xai.shap_explainer.
This file remains as a pass-through to prevent import errors in older code.
"""
from typing import List, Dict, Any

def generate_explanations(
    ai_probability: float,
    model_scores: Dict[str, float],
    analysis_details: Dict[str, Any],
    readability: Dict[str, float],
    prompt_leakage_flags: List[str],
    is_indian_english: bool = False,
    style_deviation: float = 0.0,
    has_writing_profile: bool = False
) -> List[str]:
    # No longer called by detection_service.py
    return []
