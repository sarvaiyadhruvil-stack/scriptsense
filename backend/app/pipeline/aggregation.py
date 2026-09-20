"""
Paragraph and document level aggregation.
Uses token-count weighting as specified in the architecture.
"""
from typing import List, Dict, Any, Optional

# If peak - doc_score > threshold, flag as localized AI
LOCALIZATION_THRESHOLD = 0.25  # 25 percentage point gap


def aggregate_window_scores(window_scores: List[float]) -> float:
    """
    Aggregate window-level scores to paragraph score.
    Uses simple mean (windows have equal token counts within same paragraph).
    """
    if not window_scores:
        return 0.5
    return sum(window_scores) / len(window_scores)


def aggregate_paragraphs(
    paragraph_results: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Aggregate paragraph-level scores to document score.
    Uses token-count weighting so short paragraphs don't dominate.

    paragraph_results: list of dicts with keys:
        - paragraph_score: float (0.0 to 1.0)
        - word_count: int
        - confidence: str
        - signals: dict
        - windows: list
        - explanation: dict (SHAP contributions)

    Returns:
        - document_score: float (0.0 to 1.0)
        - peak_score: float
        - localized_flag: bool
        - paragraph_scores: list of floats
    """
    if not paragraph_results:
        return {
            "document_score": 0.5,
            "peak_score": 0.5,
            "localized_flag": False,
            "paragraph_scores": [],
        }

    scores = [p["paragraph_score"] for p in paragraph_results]
    weights = [max(p.get("word_count", 1), 1) for p in paragraph_results]
    total_weight = sum(weights)

    if total_weight == 0:
        doc_score = sum(scores) / len(scores)
    else:
        doc_score = sum(s * w for s, w in zip(scores, weights)) / total_weight

    peak_score = max(scores) if scores else 0.5
    localized_flag = (peak_score - doc_score) > LOCALIZATION_THRESHOLD

    return {
        "document_score": round(doc_score, 4),
        "peak_score": round(peak_score, 4),
        "localized_flag": localized_flag,
        "paragraph_scores": [round(s, 4) for s in scores],
    }
