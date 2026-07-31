"""
Orchestrates all signal extraction for a given text window.
Returns a structured signal dict per window.
"""
from typing import Dict, Any, Optional
from app.detectors.roberta_detector import score_roberta
from app.detectors.deberta_detector import score_deberta
from app.detectors.perplexity_detector import score_perplexity_normalized
from app.detectors.burstiness_detector import score_burstiness
from app.detectors.heuristic_detector import score_heuristic
from app.detectors.citation_detector import score_citation
from app.services.preprocessing_service import tokenize_words


def extract_signals(text: str, genre: str = "general") -> Dict[str, Any]:
    """
    Extracts all signals for a text window.
    Returns a dict with all signal values.
    Missing/unavailable signals are set to None.
    """
    signals = {}

    words = tokenize_words(text)
    text_length = len([w for w in words if w.isalnum()])
    signals["text_length"] = text_length
    signals["genre"] = genre

    # --- Transformer signals ---
    p_roberta = score_roberta(text)
    p_deberta = score_deberta(text)
    signals["p_roberta"] = p_roberta
    signals["p_deberta"] = p_deberta

    if p_roberta is not None and p_deberta is not None:
        signals["s_transformer"] = (p_roberta + p_deberta) / 2.0
        signals["agreement"] = 1.0 - abs(p_roberta - p_deberta)
    elif p_roberta is not None:
        signals["s_transformer"] = p_roberta
        signals["agreement"] = None  # Only one model available
    elif p_deberta is not None:
        signals["s_transformer"] = p_deberta
        signals["agreement"] = None
    else:
        signals["s_transformer"] = None
        signals["agreement"] = None

    # --- Perplexity signal ---
    signals["s_perplexity"] = score_perplexity_normalized(text, genre=genre)

    # --- Burstiness signal ---
    signals["burstiness"] = score_burstiness(text)

    # --- Heuristic signal ---
    heuristic_result = score_heuristic(text)
    signals["s_heuristic"] = heuristic_result.get("score")  # None if untrained
    signals["heuristic_features"] = heuristic_result.get("features", {})

    # --- Citation signal ---
    citation_result = score_citation(text)
    signals["citation_score"] = citation_result.get("citation_score")  # None if no citations
    signals["citation_missing"] = citation_result.get("citation_missing", True)

    return signals


def build_feature_vector(signals: Dict[str, Any]) -> Dict[str, Any]:
    """
    Constructs the feature vector for the meta-classifier from raw signals.
    Returns a dict mapping feature names to values (with None for missing).
    """
    # Genre encoding: simple ordinal
    genre_map = {"academic": 0, "technical": 1, "casual": 2, "legal": 3, "general": 4}
    genre_encoded = genre_map.get(signals.get("genre", "general"), 4)

    return {
        "s_transformer": signals.get("s_transformer"),
        "agreement": signals.get("agreement"),
        "s_perplexity": signals.get("s_perplexity"),
        "burstiness": signals.get("burstiness"),
        "s_heuristic": signals.get("s_heuristic"),
        "citation_score": signals.get("citation_score"),
        "citation_missing": 1.0 if signals.get("citation_missing", True) else 0.0,
        "text_length": float(signals.get("text_length", 0)),
        "genre": float(genre_encoded),
    }
