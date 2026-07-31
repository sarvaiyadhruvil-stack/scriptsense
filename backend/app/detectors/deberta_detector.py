"""
DeBERTa binary AI detector.
Uses 'deepset/deberta-v3-base-injection' which is already cached locally.
Outputs p_deberta in [0, 1] range.
"""
from typing import Optional
import torch

_classifier = None
DEBERTA_MODEL = "deepset/deberta-v3-base-injection"


def _get_classifier():
    global _classifier
    if _classifier is None:
        try:
            from transformers import pipeline
            device = 0 if torch.cuda.is_available() else -1
            print(f"[DeBERTa] Loading {DEBERTA_MODEL}...")
            _classifier = pipeline(
                "text-classification",
                model=DEBERTA_MODEL,
                device=device,
                truncation=True,
                max_length=512,
            )
            print("[DeBERTa] Loaded successfully.")
        except Exception as e:
            print(f"[DeBERTa] Failed to load {DEBERTA_MODEL}: {e}")
            _classifier = "failed"
    return _classifier


def _run_chunked(text: str, clf) -> float:
    """
    Runs DeBERTa in chunks of 350 words to avoid token length errors.
    """
    words = text.split()
    chunk_size = 350
    chunks = [" ".join(words[i: i + chunk_size]) for i in range(0, len(words), chunk_size)]

    scores = []
    for chunk in chunks:
        if not chunk.strip():
            continue
        try:
            res = clf(chunk, truncation=True, max_length=512)[0]
            label = res["label"].lower()
            score = res["score"]
            # deepset/deberta-v3-base-injection: label 'INJECTION' means AI-like prompt
            # Map appropriately: if label contains 'injection'/'ai'/'fake'/'label_1'/'1', use score
            if any(kw in label for kw in ["injection", "ai", "fake", "label_1", "1"]):
                ai_prob = score
            else:
                ai_prob = 1.0 - score
            scores.append(ai_prob)
        except Exception as e:
            print(f"[DeBERTa] Chunk error: {e}")

    if not scores:
        return 0.5
    return sum(scores) / len(scores)


def score_deberta(text: str) -> Optional[float]:
    """
    Returns AI-generation probability from DeBERTa in [0, 1], or None if unavailable.
    """
    clf = _get_classifier()
    if clf == "failed" or clf is None:
        return None

    try:
        return float(_run_chunked(text, clf))
    except Exception as e:
        print(f"[DeBERTa] Scoring error: {e}")
        return None
