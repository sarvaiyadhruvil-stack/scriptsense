"""
RoBERTa binary AI detector.
Thin wrapper over the existing transformer_service.
Outputs p_roberta in [0, 1] range.
"""
from typing import Optional

_classifier = None


def _get_classifier():
    global _classifier
    if _classifier is None:
        try:
            from app.services.transformer_service import get_primary_classifier
            clf = get_primary_classifier()
            if clf == "failed" or clf is None:
                _classifier = "failed"
            else:
                _classifier = clf
        except Exception as e:
            print(f"[RoBERTa] Failed to load: {e}")
            _classifier = "failed"
    return _classifier


def score_roberta(text: str) -> Optional[float]:
    """
    Returns AI-generation probability from RoBERTa in [0, 1], or None if unavailable.
    """
    clf = _get_classifier()
    if clf == "failed" or clf is None:
        return None

    try:
        from app.services.transformer_service import run_classifier_chunked
        raw_score = run_classifier_chunked(text, clf)  # Returns 0-1 float
        return float(raw_score)
    except Exception as e:
        print(f"[RoBERTa] Scoring error: {e}")
        return None
