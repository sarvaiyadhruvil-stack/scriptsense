"""Inference helpers for the ScriptSense AI-text detector.

Provides:
    predict_text(text)     — single passage analysis
    predict_document(text) — paragraph-level + document-level analysis

Usage:
    from training.inference import load_detector, predict_text, predict_document
    load_detector()              # loads model from default path
    result = predict_text("Some passage …")
    doc = predict_document(long_text)
"""

from __future__ import annotations

import re
from pathlib import Path

import joblib
import numpy as np

from app.config import settings

# ---------------------------------------------------------------------------
# Module state
# ---------------------------------------------------------------------------
_model = None
_metadata: dict = {}

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def _word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def load_detector(path: Path | None = None) -> None:
    """Load the trained model artifact into module state."""
    global _model, _metadata
    model_path = path or settings.model_path
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")
    artifact = joblib.load(model_path)
    if isinstance(artifact, dict) and "model" in artifact:
        _model = artifact["model"]
        _metadata = artifact.get("metadata", {})
    else:
        _model = artifact
        _metadata = {"version": "legacy"}


def _ensure_loaded() -> None:
    if _model is None:
        load_detector()


def _risk_level(prob: float) -> str:
    """Categorise probability into low / uncertain / high."""
    low = float(_metadata.get("low_threshold", 0.35))
    high = float(_metadata.get("high_threshold", 0.65))
    if prob < low:
        return "low"
    if prob < high:
        return "uncertain"
    return "high"


# ---------------------------------------------------------------------------
# Single-passage inference
# ---------------------------------------------------------------------------

def predict_text(text: str) -> dict:
    """Analyse a single text passage.

    Returns:
        {
            "ai_probability": 0.73,
            "prediction": "ai",
            "risk_level": "high",
            "threshold": 0.68,
            "model_version": "hc3-v1"
        }
    """
    _ensure_loaded()
    prob = float(_model.predict_proba([text])[0][1])
    prob = round(float(np.clip(prob, 0.0, 1.0)), 4)
    threshold = float(_metadata.get("selected_threshold",
                                      _metadata.get("decision_threshold", 0.50)))
    return {
        "ai_probability": prob,
        "prediction": "ai" if prob >= threshold else "human",
        "risk_level": _risk_level(prob),
        "threshold": threshold,
        "model_version": _metadata.get("version", "unknown"),
    }


# ---------------------------------------------------------------------------
# Document-level inference (paragraph splitting)
# ---------------------------------------------------------------------------

def _split_paragraphs(
    text: str,
    min_words: int = 60,
    max_words: int = 260,
) -> list[str]:
    """Split text into analysis-ready chunks.

    Chunks that are too short are merged with neighbours; chunks that
    are too long are broken at sentence boundaries.
    """
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if not paragraphs:
        paragraphs = [text]

    # Break overly long paragraphs
    expanded: list[str] = []
    for para in paragraphs:
        if _word_count(para) <= max_words:
            expanded.append(para)
            continue
        current: list[str] = []
        current_wc = 0
        for sent in SENTENCE_RE.split(para):
            sent = sent.strip()
            if not sent:
                continue
            swc = _word_count(sent)
            if current and current_wc + swc > max_words:
                expanded.append(" ".join(current))
                current, current_wc = [], 0
            current.append(sent)
            current_wc += swc
        if current:
            expanded.append(" ".join(current))

    # Merge short chunks
    output: list[str] = []
    buf: list[str] = []
    buf_wc = 0
    for chunk in expanded:
        wc = _word_count(chunk)
        if buf and buf_wc + wc > max_words:
            output.append("\n\n".join(buf))
            buf, buf_wc = [], 0
        buf.append(chunk)
        buf_wc += wc
        if buf_wc >= min_words:
            output.append("\n\n".join(buf))
            buf, buf_wc = [], 0
    if buf:
        if output:
            output[-1] += "\n\n" + "\n\n".join(buf)
        else:
            output.append("\n\n".join(buf))

    return output


def predict_document(text: str) -> dict:
    """Analyse a long document paragraph-by-paragraph.

    Returns:
        {
            "ai_probability": 0.61,       # word-weighted document score
            "risk_level": "uncertain",
            "confidence": "medium",
            "model_version": "hc3-v1",
            "paragraph_count": 5,
            "paragraphs": [ … ],
        }
    """
    _ensure_loaded()
    chunks = _split_paragraphs(text)
    threshold = float(_metadata.get("selected_threshold",
                                      _metadata.get("decision_threshold", 0.50)))
    paragraphs = []
    weighted_sum = 0.0
    total_words = 0
    all_probs: list[float] = []

    for pos, chunk in enumerate(chunks, 1):
        wc = _word_count(chunk)
        prob = float(_model.predict_proba([chunk])[0][1])
        prob = round(float(np.clip(prob, 0.0, 1.0)), 4)
        weighted_sum += prob * wc
        total_words += wc
        all_probs.append(prob)
        paragraphs.append({
            "position": pos,
            "text": chunk,
            "word_count": wc,
            "ai_likelihood": prob,
            "risk_level": _risk_level(prob),
            "prediction": "ai" if prob >= threshold else "human",
        })

    overall = round(weighted_sum / max(total_words, 1), 4)

    # Confidence heuristic
    distance = abs(overall - 0.5)
    if total_words < 100:
        confidence = "low"
    elif total_words >= 220 and distance >= 0.25:
        confidence = "high"
    elif total_words >= 140 and distance >= 0.12:
        confidence = "medium"
    else:
        confidence = "low"

    # Model agreement across paragraphs
    if len(all_probs) >= 2:
        agreement = 1.0 - float(np.std(all_probs))
        agreement = round(max(0.0, agreement), 4)
    else:
        agreement = None

    return {
        "ai_probability": overall,
        "risk_level": _risk_level(overall),
        "confidence": confidence,
        "model_version": _metadata.get("version", "unknown"),
        "threshold": threshold,
        "paragraph_count": len(paragraphs),
        "total_words": total_words,
        "model_agreement": agreement,
        "paragraphs": paragraphs,
    }
