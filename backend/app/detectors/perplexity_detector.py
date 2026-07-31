"""
Domain-normalized perplexity detector.
Computes z-score normalised perplexity and converts to AI probability via sigmoid.
Does NOT use a universal perplexity threshold.
"""
import math
from typing import Optional

# Reference human-text perplexity distributions per domain
# Estimated from known corpora (conservative priors)
# Format: (mean, std)
DOMAIN_DISTRIBUTIONS = {
    "academic": (85.0, 35.0),
    "technical": (70.0, 30.0),
    "legal": (60.0, 25.0),
    "casual": (120.0, 50.0),
    "general": (95.0, 40.0),
}


def _sigmoid(x: float) -> float:
    """Numerically stable sigmoid."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    else:
        exp_x = math.exp(x)
        return exp_x / (1.0 + exp_x)


def score_perplexity_normalized(text: str, genre: str = "general") -> Optional[float]:
    """
    Computes domain-normalized perplexity score.
    Returns AI probability in [0, 1]:
        - Low perplexity relative to domain → high AI score
        - High perplexity relative to domain → low AI score
    Returns None if GPT-2 is unavailable.
    """
    try:
        from app.services.perplexity_service import score_text_perplexity, get_gpt2_model
        model, tokenizer = get_gpt2_model()
        if model is None:
            return None

        perp_result = score_text_perplexity(text)
        if perp_result.get("status") in ["fallback_model_unavailable"]:
            return None

        raw_perplexity = perp_result.get("perplexity", 95.0)

        # Get domain distribution
        domain_mean, domain_std = DOMAIN_DISTRIBUTIONS.get(
            genre, DOMAIN_DISTRIBUTIONS["general"]
        )

        # Compute z-score: positive z = lower perplexity than human average = more AI-like
        if domain_std > 0:
            z = (domain_mean - raw_perplexity) / domain_std
        else:
            z = 0.0

        # sigmoid(z): higher z → higher AI probability
        ai_probability = _sigmoid(z)
        return round(float(ai_probability), 4)

    except Exception as e:
        print(f"[Perplexity] Scoring error: {e}")
        return None


def get_raw_perplexity(text: str) -> Optional[float]:
    """Returns raw perplexity value (for burstiness computation)."""
    try:
        from app.services.perplexity_service import calculate_sentence_perplexity
        return calculate_sentence_perplexity(text)
    except Exception as e:
        return None
