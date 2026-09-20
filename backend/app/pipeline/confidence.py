"""
Confidence estimation system.
Confidence and AI likelihood are separate concepts.
Confidence considers: text length, transformer agreement, signal completeness, tier, meta uncertainty.
"""
from typing import Optional

# Minimum word count for HIGH confidence
MIN_WORDS_HIGH_CONF = 200
MIN_WORDS_MED_CONF = 100


def compute_confidence(
    word_count: int,
    agreement: Optional[float],  # 0.0 to 1.0, None if only one transformer
    signal_completeness: float,  # fraction of signals available, 0.0 to 1.0
    tier: int,  # 1, 2, or 3
    meta_uncertainty: Optional[float] = None,  # optional: std of predictions
    ocr_confidence: float = 1.0,
) -> str:
    """
    Returns 'High', 'Medium', or 'Low'.

    Rules:
    - word_count < 150: confidence CANNOT be High (capped at Medium)
    - tier == 3: confidence is always Low
    - agreement < 0.5: reduces confidence
    - signal_completeness < 0.5: reduces confidence
    """
    # Hard rules
    if tier == 3:
        return "Low"

    if word_count < MIN_WORDS_MED_CONF:
        return "Low"

    # Compute a score 0–1
    score = 0.0

    # 1. Text length contribution (0 to 0.30)
    if word_count >= MIN_WORDS_HIGH_CONF:
        score += 0.30
    elif word_count >= MIN_WORDS_MED_CONF:
        score += 0.15
    else:
        score += 0.0

    # 2. Transformer agreement contribution (0 to 0.25)
    if agreement is not None:
        score += 0.25 * agreement
    else:
        # Single transformer: moderate contribution
        score += 0.12

    # 3. Signal completeness contribution (0 to 0.20)
    score += 0.20 * signal_completeness

    # 4. Tier contribution (0 to 0.15)
    if tier == 1:
        score += 0.15
    elif tier == 2:
        score += 0.08

    # 5. OCR confidence contribution (0 to 0.10)
    score += 0.10 * ocr_confidence

    # Classify
    # Cap Medium if word_count < MIN_WORDS_HIGH_CONF
    if score >= 0.70 and word_count >= MIN_WORDS_HIGH_CONF:
        return "High"
    elif score >= 0.40:
        return "Medium"
    else:
        return "Low"


def count_available_signals(signals: dict) -> float:
    """
    Returns fraction of signals that are available (not None).
    Expected signals: s_transformer, agreement, s_perplexity, burstiness, s_heuristic, citation_score.
    """
    tracked = ["s_transformer", "s_perplexity", "burstiness", "s_heuristic"]
    available = sum(1 for k in tracked if signals.get(k) is not None)
    return available / len(tracked)
