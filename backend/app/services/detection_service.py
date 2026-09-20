"""
Core AI Detection Service.
Coordinates the multi-signal, meta-classifier-based AI text detection pipeline.
"""
from typing import Dict, Any, Optional
from app.pipeline.preprocessing import preprocess_document
from app.pipeline.signal_extraction import extract_signals, build_feature_vector
from app.pipeline.aggregation import aggregate_window_scores, aggregate_paragraphs
from app.pipeline.confidence import compute_confidence, count_available_signals
from app.meta.calibrator import calibrate
from app.xai.shap_explainer import explain
from app.services.language_service import identify_language
from app.services.emotion_service import analyze_emotion_density
from app.services.fingerprint_service import calculate_style_deviation


async def run_hybrid_detection(
    text: str,
    ocr_confidence: float = 1.0,
    writing_profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Runs the full calibrated AI detection pipeline.
    Replaces the old hand-weighted average with a learned meta-classifier
    (Tier 1, 2, or 3) and SHAP explainability.
    """
    # 1. Preprocessing (split into paragraphs and 3-sentence windows)
    paragraphs_data = preprocess_document(text, window_size=3, stride=1)
    
    if not paragraphs_data:
        # Fallback for completely empty/unparseable text
        return _empty_result()

    # Identify global language and emotion
    lang_info = identify_language(text)
    is_indian_english = lang_info.get("is_indian_english", False)
    emotion_results = analyze_emotion_density(text)
    
    # 2 & 3: Signal Extraction and Meta-Classification per paragraph/window
    # We evaluate at window level, aggregate to paragraph level.
    
    # Check which tiers are available globally
    import app.meta.tier1_classifier as tier1
    import app.meta.tier2_classifier as tier2
    import app.meta.tier3_classifier as tier3
    
    if tier1.is_available():
        primary_tier = 1
        predictor = tier1.predict
    elif tier2.is_available():
        primary_tier = 2
        predictor = tier2.predict
    else:
        primary_tier = 3
        predictor = tier3.predict

    # Global tracking for document-level signals
    all_signals = {}
    
    for para in paragraphs_data:
        window_scores = []
        para_signals = None
        
        for w_idx, window_text in enumerate(para["windows"]):
            # Extract raw signals
            signals = extract_signals(window_text)
            
            # Save first window signals to represent the paragraph if needed
            if w_idx == 0:
                para_signals = signals
                if not all_signals:
                    all_signals = signals # Grab first available for doc level roughly
            
            fv = build_feature_vector(signals)
            
            # Predict using highest available tier
            raw_prob, available = predictor(fv)
            if not available:
                # Fallback to tier 3 if tier 1/2 failed on this specific window
                raw_prob, _ = tier3.predict(fv)
                used_tier = 3
            else:
                used_tier = primary_tier
                
            if raw_prob is None:
                raw_prob = 0.5
                
            # Calibrate
            cal_prob = calibrate(raw_prob, used_tier)
            window_scores.append(cal_prob)
            
        # Aggregate windows to paragraph score
        para_score = aggregate_window_scores(window_scores)
        para["paragraph_score"] = para_score
        para["signals"] = para_signals
        
        # Explain paragraph using SHAP (on its first window's features for speed/simplicity)
        if para_signals:
            fv = build_feature_vector(para_signals)
            explanation = explain(fv, tier=primary_tier)
            para["explanation"] = explanation
        else:
            para["explanation"] = {}

    # 4. Document-level Aggregation
    agg_result = aggregate_paragraphs(paragraphs_data)
    document_score = agg_result["document_score"]
    peak_score = agg_result["peak_score"]
    localized_flag = agg_result["localized_flag"]
    
    # 5. Global Document Features (compute once on full text for final explanation)
    global_signals = extract_signals(text)
    global_fv = build_feature_vector(global_signals)
    global_explanation = explain(global_fv, tier=primary_tier)
    
    # 6. Confidence Calculation
    total_words = sum(p["word_count"] for p in paragraphs_data)
    signal_completeness = count_available_signals(global_signals)
    confidence_level = compute_confidence(
        word_count=total_words,
        agreement=global_signals.get("agreement"),
        signal_completeness=signal_completeness,
        tier=primary_tier,
        ocr_confidence=ocr_confidence
    )
    
    # 7. Writing Profile Deviation (Optional/Legacy integration)
    writing_deviation_score = None
    has_writing_profile = writing_profile is not None
    if has_writing_profile:
        writing_deviation_score = calculate_style_deviation(text, writing_profile)
        # If user has profile, we slightly adjust document score as a post-hoc penalty/boost
        # (Since profile deviation isn't in the global meta-classifier yet)
        if writing_deviation_score > 70:
            document_score = min(document_score + 0.1, 0.99)
        elif writing_deviation_score < 30:
            document_score = max(document_score - 0.1, 0.01)

    # 8. Formatting results for legacy backward compatibility + new fields
    ai_prob_percentage = document_score * 100.0
    human_prob_percentage = 100.0 - ai_prob_percentage
    
    risk_level = "low"
    if ai_prob_percentage >= 70.0:
        risk_level = "high"
    elif ai_prob_percentage >= 40.0:
        risk_level = "medium"
        
    mixed_label = "Fully Human"
    if localized_flag or (40.0 <= ai_prob_percentage <= 70.0):
        mixed_label = "Mixed"
    elif ai_prob_percentage > 70.0:
        mixed_label = "Likely AI-Generated"
        
    reliability_score = int(signal_completeness * 100)
    if total_words < 150:
        reliability_score = min(reliability_score, 50)
        
    # Legacy fields mapping
    model_scores = {
        "transformer_score": (global_signals.get("s_transformer") or 0.5) * 100.0,
        "gpt2_perplexity_score": (global_signals.get("s_perplexity") or 0.5) * 100.0,
        "statistical_score": (global_signals.get("s_heuristic") or 0.5) * 100.0,
        "writing_deviation_score": writing_deviation_score
    }
    
    # Heatmap data mapping for legacy UI compatibility
    heatmap_data = []
    for p in paragraphs_data:
        p_score_pct = p["paragraph_score"] * 100.0
        p_risk = "low"
        if p_score_pct >= 70: p_risk = "high"
        elif p_score_pct >= 40: p_risk = "medium"
        
        heatmap_data.append({
            "paragraph_index": p["paragraph_index"],
            "text": p["text"],
            "ai_probability": round(p_score_pct, 1),
            "risk_level": p_risk,
            "word_count": p["word_count"],
            "sentence_count": p["sentence_count"],
            "signals": p["signals"],           # NEW
            "explanation": p["explanation"]    # NEW
        })
        
    # Explanations strings derived from SHAP top features
    explanations = []
    top_features = global_explanation.get("top_features", [])
    if top_features:
        explanations.append(f"AI Probability ({ai_prob_percentage:.1f}%) driven by:")
        for feat in top_features[:4]:
            direction = "increased" if feat["shap_value"] > 0 else "decreased"
            explanations.append(f"• {feat['label']} {direction} AI likelihood (Impact: {feat['contribution_pct']:.1f}%)")
            
    if localized_flag:
        explanations.append(f"• LOCALIZED AI DETECTED: A specific paragraph spiked to {peak_score*100:.1f}%, indicating possible mixed authorship.")
        
    if global_signals.get("citation_missing"):
        explanations.append("• Notice: No academic citations detected in text.")
        
    return {
        # Legacy fields
        "ai_probability": round(ai_prob_percentage, 1),
        "human_authenticity_score": round(human_prob_percentage, 1),
        "confidence_level": confidence_level,
        "reliability_score": reliability_score,
        "risk_level": risk_level,
        "model_scores": model_scores,
        "analysis_details": global_signals.get("heuristic_features", {}),
        "readability": {}, # Deprecated/Optional
        "prompt_leakage_flags": [], # Deprecated in favor of heuristic leakage feature
        "sentence_analysis": [], # Deprecated, we use paragraph heatmap now
        "heatmap_data": heatmap_data,
        "mixed_label": mixed_label,
        "explainability_reasons": explanations,
        "is_indian_english": is_indian_english,
        "citation_risk": {"citation_risk_score": (global_signals.get("citation_score") or 0.0)*100, "citation_flags": []},
        "emotion_analysis": emotion_results,
        
        # New Pipeline fields
        "tier": primary_tier,
        "fallback": "none" if primary_tier == 1 else f"tier{primary_tier}_fallback",
        "document_score": document_score,
        "peak_score": peak_score,
        "localized_flag": localized_flag,
        "xai": global_explanation
    }


def _empty_result():
    return {
        "ai_probability": 0.0,
        "human_authenticity_score": 100.0,
        "confidence_level": "Low",
        "reliability_score": 0,
        "risk_level": "low",
        "model_scores": {"transformer_score":0, "gpt2_perplexity_score":0, "statistical_score":0},
        "analysis_details": {},
        "readability": {},
        "prompt_leakage_flags": [],
        "sentence_analysis": [],
        "heatmap_data": [],
        "mixed_label": "Unknown",
        "explainability_reasons": ["Document was empty or could not be parsed."],
        "is_indian_english": False,
        "citation_risk": {},
        "emotion_analysis": {},
        "tier": 3,
        "fallback": "empty_document",
        "document_score": 0.0,
        "peak_score": 0.0,
        "localized_flag": False,
        "xai": {}
    }
