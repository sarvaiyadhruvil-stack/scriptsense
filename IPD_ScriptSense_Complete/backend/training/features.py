"""Stylometric feature extraction for AI-text detection.

This module provides a scikit-learn compatible transformer that extracts
20 writing-style features from raw text. These features capture structural,
lexical, and punctuation patterns that differ systematically between
human-written and AI-generated text.

Used by both the training pipeline and the live backend detector.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------
WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")

STOP_WORDS = frozenset({
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you",
    "your", "yours", "yourself", "yourselves", "he", "him", "his",
    "himself", "she", "her", "hers", "herself", "it", "its", "itself",
    "they", "them", "their", "theirs", "themselves", "what", "which",
    "who", "whom", "this", "that", "these", "those", "am", "is", "are",
    "was", "were", "be", "been", "being", "have", "has", "had", "having",
    "do", "does", "did", "doing", "a", "an", "the", "and", "but", "if",
    "or", "because", "as", "until", "while", "of", "at", "by", "for",
    "with", "about", "against", "between", "through", "during", "before",
    "after", "above", "below", "to", "from", "up", "down", "in", "out",
    "on", "off", "over", "under", "again", "further", "then", "once",
    "here", "there", "when", "where", "why", "how", "all", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor",
    "not", "only", "own", "same", "so", "than", "too", "very", "s", "t",
    "can", "will", "just", "don", "should", "now",
})

FEATURE_NAMES = [
    "character_count",
    "word_count",
    "sentence_count",
    "avg_sentence_length",
    "sentence_length_std",
    "avg_word_length",
    "vocabulary_richness",
    "type_token_ratio",
    "punctuation_frequency",
    "comma_frequency",
    "semicolon_frequency",
    "colon_frequency",
    "question_mark_frequency",
    "exclamation_mark_frequency",
    "digit_ratio",
    "uppercase_ratio",
    "stop_word_ratio",
    "repeated_word_ratio",
    "paragraph_count",
    "paragraph_length_variance",
]


def _words(text: str) -> list[str]:
    """Extract word tokens from text."""
    return WORD_RE.findall(text)


def _sentences(text: str) -> list[str]:
    """Split text into sentences."""
    parts = [s.strip() for s in SENTENCE_RE.split(text) if s.strip()]
    return parts or [text.strip()] if text.strip() else []


def extract_features(text: str) -> np.ndarray:
    """Extract 20 stylometric features from a single text passage.

    Returns a 1-D numpy array of length 20.  All features are normalized
    ratios or counts designed to be scale-invariant across different
    document lengths.
    """
    raw_tokens = _words(text)
    tokens_lower = [t.lower() for t in raw_tokens]
    word_count = max(len(tokens_lower), 1)
    char_count = max(len(text), 1)

    sentences = _sentences(text)
    sentence_count = max(len(sentences), 1)
    sent_lengths = [len(_words(s)) for s in sentences]

    counts = Counter(tokens_lower)
    unique_count = len(counts)

    # Paragraph features
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    para_count = max(len(paragraphs), 1)
    para_word_counts = [len(_words(p)) for p in paragraphs] if paragraphs else [0]

    # Repeated words (words that appear more than once)
    repeated = sum(v for v in counts.values() if v > 1)

    # Stop-word ratio
    stop_count = sum(1 for t in tokens_lower if t in STOP_WORDS)

    # Character-class ratios
    digit_chars = sum(c.isdigit() for c in text)
    upper_chars = sum(c.isupper() for c in text)

    # Punctuation counts
    punct_chars = sum(text.count(c) for c in ".,;:!?—-\"'()[]{}")

    vec = np.array([
        char_count,                                             # 0: character_count
        word_count,                                             # 1: word_count
        sentence_count,                                         # 2: sentence_count
        float(np.mean(sent_lengths)),                           # 3: avg_sentence_length
        float(np.std(sent_lengths)),                            # 4: sentence_length_std
        float(np.mean([len(t) for t in tokens_lower])) if tokens_lower else 0.0,  # 5: avg_word_length
        unique_count / word_count,                              # 6: vocabulary_richness
        unique_count / word_count,                              # 7: type_token_ratio (same as richness, kept for schema)
        punct_chars / char_count,                               # 8: punctuation_frequency
        text.count(",") / word_count,                           # 9: comma_frequency
        text.count(";") / word_count,                           # 10: semicolon_frequency
        text.count(":") / word_count,                           # 11: colon_frequency
        text.count("?") / word_count,                           # 12: question_mark_frequency
        text.count("!") / word_count,                           # 13: exclamation_mark_frequency
        digit_chars / char_count,                               # 14: digit_ratio
        upper_chars / char_count,                               # 15: uppercase_ratio
        stop_count / word_count,                                # 16: stop_word_ratio
        repeated / word_count,                                  # 17: repeated_word_ratio
        para_count,                                             # 18: paragraph_count
        float(np.var(para_word_counts)),                        # 19: paragraph_length_variance
    ], dtype=float)

    return np.nan_to_num(vec)


class StylometricTransformer(BaseEstimator, TransformerMixin):
    """Scikit-learn compatible transformer for stylometric features.

    Accepts an iterable of raw text strings and returns a 2-D numpy array
    of shape (n_samples, 20).  Compatible with ``FeatureUnion``.
    """

    def fit(self, X: Iterable[str], y: object = None) -> "StylometricTransformer":
        """No fitting required; returns self."""
        return self

    def transform(self, X: Iterable[str]) -> np.ndarray:
        """Extract feature vectors for each text in X."""
        return np.vstack([extract_features(str(t)) for t in X])

    def get_feature_names_out(self, input_features: object = None) -> np.ndarray:
        """Return feature names for output columns."""
        return np.asarray(FEATURE_NAMES, dtype=object)
