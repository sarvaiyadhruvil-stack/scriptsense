"""
Heuristic detector: a trained LogisticRegression on linguistic features.
Loads model from trained_models/heuristic_model.pkl.
If not trained, returns score=None with status='untrained'.
"""
import os
import pickle
from typing import Dict, Any, Optional

MODEL_PATH = os.path.join("trained_models", "heuristic_model.pkl")
SCALER_PATH = os.path.join("trained_models", "feature_scaler.pkl")

_heuristic_model = None
_feature_scaler = None
_model_loaded = False

FEATURE_NAMES = [
    "ttr",                    # Type-token ratio
    "vocab_diversity",        # Unique words ratio
    "avg_sentence_length",    # Mean sentence length
    "sentence_length_variance",  # Variance of sentence lengths
    "stopword_ratio",         # Fraction of stopwords
    "punctuation_density",    # Punctuation chars / total chars
    "transition_density",     # AI transition phrases per 100 words
    "structural_score",       # Fraction of bullet/list lines
    "char_entropy",           # Shannon entropy of characters
    "word_length_mean",       # Mean word length
    "word_length_std",        # Std of word lengths
    "repetition_score",       # Repeated phrase density
]


def _load_models():
    global _heuristic_model, _feature_scaler, _model_loaded
    if _model_loaded:
        return
    _model_loaded = True
    if os.path.exists(MODEL_PATH):
        try:
            with open(MODEL_PATH, "rb") as f:
                _heuristic_model = pickle.load(f)
            print("[Heuristic] Loaded heuristic_model.pkl")
        except Exception as e:
            print(f"[Heuristic] Failed to load model: {e}")
    else:
        print("[Heuristic] heuristic_model.pkl not found. Run training/train_heuristic.py.")

    if os.path.exists(SCALER_PATH):
        try:
            with open(SCALER_PATH, "rb") as f:
                _feature_scaler = pickle.load(f)
        except Exception as e:
            print(f"[Heuristic] Failed to load scaler: {e}")


def extract_linguistic_features(text: str) -> Dict[str, float]:
    """
    Extracts linguistic feature vector from text.
    Returns dict with FEATURE_NAMES as keys.
    """
    import re
    import math
    from app.services.preprocessing_service import segment_sentences, tokenize_words
    from app.services.feature_service import (
        AI_TRANSITION_PHRASES, get_unique_words_ratio,
        get_stopword_ratio, calculate_character_entropy, get_structural_score,
        calculate_burstiness,
    )

    sentences = segment_sentences(text)
    words = tokenize_words(text)
    alnum_words = [w for w in words if w.isalnum()]
    total_words = max(len(alnum_words), 1)

    # TTR
    ttr = get_unique_words_ratio(words)
    vocab_diversity = ttr  # Same metric

    # Sentence lengths
    s_lengths = [len(tokenize_words(s)) for s in sentences]
    avg_sentence_length = sum(s_lengths) / max(len(s_lengths), 1)
    variance = sum((l - avg_sentence_length) ** 2 for l in s_lengths) / max(len(s_lengths) - 1, 1)

    # Stopword ratio
    stopword_ratio = get_stopword_ratio(words)

    # Punctuation density
    punct_chars = sum(1 for c in text if c in '.,;:!?()[]{}"\'-')
    punct_density = punct_chars / max(len(text), 1)

    # Transition density (per 100 words)
    lower_text = text.lower()
    transition_count = sum(
        len(re.findall(r'\b' + re.escape(p) + r'\b', lower_text))
        for p in AI_TRANSITION_PHRASES
    )
    transition_density = (transition_count / total_words) * 100

    # Structural score
    structural_score = get_structural_score(text)

    # Character entropy
    char_entropy = calculate_character_entropy(text)

    # Word length stats
    word_lengths = [len(w) for w in alnum_words]
    word_length_mean = sum(word_lengths) / max(len(word_lengths), 1)
    wl_variance = sum((l - word_length_mean) ** 2 for l in word_lengths) / max(len(word_lengths) - 1, 1)
    word_length_std = wl_variance ** 0.5

    # Repetition score: count bigrams appearing more than once
    bigrams = [" ".join(alnum_words[i:i+2]) for i in range(len(alnum_words)-1)]
    if bigrams:
        bigram_counts = {}
        for bg in bigrams:
            bigram_counts[bg] = bigram_counts.get(bg, 0) + 1
        repeated = sum(1 for v in bigram_counts.values() if v > 1)
        repetition_score = repeated / len(bigrams)
    else:
        repetition_score = 0.0

    return {
        "ttr": float(ttr),
        "vocab_diversity": float(vocab_diversity),
        "avg_sentence_length": float(avg_sentence_length),
        "sentence_length_variance": float(variance),
        "stopword_ratio": float(stopword_ratio),
        "punctuation_density": float(punct_density),
        "transition_density": float(transition_density),
        "structural_score": float(structural_score),
        "char_entropy": float(char_entropy),
        "word_length_mean": float(word_length_mean),
        "word_length_std": float(word_length_std),
        "repetition_score": float(repetition_score),
    }


def score_heuristic(text: str) -> Dict[str, Any]:
    """
    Returns:
        score: float in [0,1] (AI probability) or None if untrained
        features: dict of raw linguistic features
        status: 'success' | 'untrained' | 'error'
        feature_importance: dict of feature contributions (if model available)
    """
    _load_models()

    features = extract_linguistic_features(text)
    feature_vector = [features[k] for k in FEATURE_NAMES]

    if _heuristic_model is None:
        return {
            "score": None,
            "features": features,
            "status": "untrained",
            "feature_importance": {},
        }

    try:
        import numpy as np
        X = np.array([feature_vector])
        if _feature_scaler is not None:
            X = _feature_scaler.transform(X)

        prob = _heuristic_model.predict_proba(X)[0, 1]

        # Get feature importance from LR coefficients
        importance = {}
        if hasattr(_heuristic_model, "coef_"):
            coefs = _heuristic_model.coef_[0]
            importance = {name: float(coef) for name, coef in zip(FEATURE_NAMES, coefs)}

        return {
            "score": round(float(prob), 4),
            "features": features,
            "status": "success",
            "feature_importance": importance,
        }
    except Exception as e:
        print(f"[Heuristic] Scoring error: {e}")
        return {
            "score": None,
            "features": features,
            "status": "error",
            "feature_importance": {},
        }
