"""
Burstiness signal detector.
Computes std/mean of sentence-level perplexities.
Low burstiness = uniform AI text; High burstiness = variable human text.
"""
from typing import Optional, List
from app.services.preprocessing_service import segment_sentences


def score_burstiness(text: str) -> Optional[float]:
    """
    Computes burstiness = std(sentence_perplexities) / mean(sentence_perplexities).
    Returns None if perplexity model is unavailable or text has < 2 sentences.
    The raw burstiness value is returned (not a 0-1 probability).
    The meta-classifier learns its own weight for this feature.
    """
    sentences = segment_sentences(text)
    if len(sentences) < 2:
        return None

    try:
        from app.detectors.perplexity_detector import get_raw_perplexity
        perplexities = []
        for s in sentences:
            s = s.strip()
            if len(s.split()) < 3:  # Skip very short sentences
                continue
            p = get_raw_perplexity(s)
            if p is not None and p > 0:
                perplexities.append(p)

        if len(perplexities) < 2:
            return None

        mean_p = sum(perplexities) / len(perplexities)
        if mean_p == 0:
            return None

        variance = sum((p - mean_p) ** 2 for p in perplexities) / (len(perplexities) - 1)
        std_p = variance ** 0.5
        burstiness = std_p / mean_p
        return round(float(burstiness), 4)

    except Exception as e:
        print(f"[Burstiness] Error: {e}")
        # Fallback: use sentence-length burstiness from feature_service
        try:
            from app.services.feature_service import calculate_burstiness
            from app.services.preprocessing_service import tokenize_words
            lengths = [len(tokenize_words(s)) for s in sentences]
            b = calculate_burstiness(lengths)
            return round(float(b), 4) if b is not None else None
        except Exception:
            return None
