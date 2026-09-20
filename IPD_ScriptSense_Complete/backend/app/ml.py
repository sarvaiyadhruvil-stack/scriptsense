from __future__ import annotations

import re
from collections import Counter
from io import BytesIO
from pathlib import Path
from typing import Iterable

import fitz
import joblib
import numpy as np
from docx import Document
from sklearn.base import BaseEstimator, TransformerMixin

from app.config import settings

WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
from training.features import StylometricTransformer


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def word_count(text: str) -> int:
    return len(words(text))


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def extract_document(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        with fitz.open(stream=data, filetype="pdf") as document:
            text = "\n\n".join(page.get_text("text") for page in document)
    elif suffix == ".docx":
        document = Document(BytesIO(data))
        text = "\n\n".join(paragraph.text for paragraph in document.paragraphs)
    elif suffix == ".txt":
        text = data.decode("utf-8", errors="replace")
    else:
        raise ValueError("Only PDF, DOCX, and TXT files are supported.")
    text = normalize_text(text)
    if word_count(text) < 80:
        raise ValueError("The document has too little extractable text. Upload at least about 80 words; scanned PDFs need OCR first.")
    return text


def split_chunks(text: str, minimum: int = 60, maximum: int = 260) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        paragraphs = [text]
    expanded: list[str] = []
    for paragraph in paragraphs:
        if word_count(paragraph) <= maximum:
            expanded.append(paragraph)
            continue
        current: list[str] = []
        current_count = 0
        for sentence in SENTENCE_RE.split(paragraph):
            sentence = sentence.strip()
            if not sentence:
                continue
            sentence_count = word_count(sentence)
            if current and current_count + sentence_count > maximum:
                expanded.append(" ".join(current))
                current, current_count = [], 0
            current.append(sentence)
            current_count += sentence_count
        if current:
            expanded.append(" ".join(current))
    output: list[str] = []
    buffer: list[str] = []
    buffer_count = 0
    for paragraph in expanded:
        count = word_count(paragraph)
        if buffer and buffer_count + count > maximum:
            output.append("\n\n".join(buffer))
            buffer, buffer_count = [], 0
        buffer.append(paragraph)
        buffer_count += count
        if buffer_count >= minimum:
            output.append("\n\n".join(buffer))
            buffer, buffer_count = [], 0
    if buffer:
        if output:
            output[-1] += "\n\n" + "\n\n".join(buffer)
        else:
            output.append("\n\n".join(buffer))
    return output


def citation_warnings(text: str) -> list[str]:
    warnings: list[str] = []
    reference_heading = bool(re.search(r"(?im)^\s*(references|bibliography|works cited)\s*$", text))
    in_text = bool(re.search(r"\[(?:\d+|[A-Za-z][^\]]{0,30})\]|\([A-Z][A-Za-z-]+,?\s+(?:19|20)\d{2}\)", text))
    if in_text and not reference_heading:
        warnings.append("In-text citations were found, but no References or Bibliography heading was detected.")
    if "doi:" in text.lower() and not re.search(r"10\.\d{4,9}/\S+", text, flags=re.I):
        warnings.append("A DOI label was found, but its format could not be recognized.")
    return warnings


def compare_style(current: str, previous: list[str]) -> tuple[float | None, list[str]]:
    if len(previous) < 2:
        return None, ["At least two earlier submissions are needed for a personal writing-style comparison."]
    current_vector = features(current)
    matrix = np.vstack([features(text) for text in previous[-5:]])
    centre = matrix.mean(axis=0)
    scale = matrix.std(axis=0)
    scale = np.where(scale < 0.05, np.maximum(np.abs(centre) * 0.20, 0.05), scale)
    z = np.abs((current_vector - centre) / scale)
    consistency = round(max(0.0, 100.0 * (1.0 - np.mean(np.clip(z, 0, 3)) / 3)), 1)
    indices = np.argsort(z)[-3:][::-1]
    reasons = [f"Notable change in {FEATURE_NAMES[index]}." for index in indices if z[index] >= 1]
    return consistency, reasons or ["The document is broadly consistent with the student's recent writing profile."]


class DetectorEngine:
    def __init__(self, model_path: Path | None = None) -> None:
        self.path = model_path or settings.model_path
        self.model = None
        self.metadata: dict = {}
        self.error: str | None = None
        self.reload()

    def reload(self) -> None:
        self.model, self.metadata, self.error = None, {}, None
        if not self.path.exists():
            return
        try:
            artifact = joblib.load(self.path)
            if isinstance(artifact, dict) and "model" in artifact:
                self.model = artifact["model"]
                self.metadata = artifact.get("metadata", {})
            else:
                self.model = artifact
                self.metadata = {"version": "legacy"}
        except Exception as exc:
            self.error = str(exc)

    def status(self) -> dict:
        return {
            "trained_model_loaded": self.model is not None,
            "method": "trained_tfidf_stylometric_ensemble" if self.model is not None else "demo_heuristic",
            "model_version": self.metadata.get("version", "demo-v1"),
            "load_error": self.error,
            "warning": None if self.model is not None else "No trained artifact is loaded. Results use a low-confidence demonstration heuristic.",
        }

    def risk(self, probability: float) -> str:
        low = float(self.metadata.get("low_threshold", 0.35))
        high = float(self.metadata.get("high_threshold", 0.65))
        if probability < low:
            return "low"
        if probability < high:
            return "uncertain"
        return "high"

    def heuristic(self, text: str) -> float:
        vector = features(text)
        sentence_std, transition, first_person, contractions, repetition = vector[1], vector[8], vector[9], vector[10], vector[15]
        score = 0.46
        score += 0.11 if sentence_std < 5.5 else -0.08 if sentence_std > 10.5 else 0
        score += 0.09 if transition > 0.018 else 0
        score += 0.045 if contractions < 0.003 else 0
        score -= 0.055 if first_person > 0.018 else 0
        score += 0.07 if repetition > 0.025 else 0
        return float(np.clip(score, 0.18, 0.82))

    def reasons(self, text: str, trained: bool) -> list[str]:
        vector = features(text)
        output = ["The trained classifier combined word, character, and stylometric patterns." if trained else "Demo mode: this explanation comes from rules, not a validated trained model."]
        if vector[1] < 5.5:
            output.append("Sentence lengths are unusually uniform in this section.")
        elif vector[1] > 10.5:
            output.append("Sentence lengths show substantial natural variation.")
        if vector[8] > 0.018:
            output.append("Formal transition words occur frequently.")
        if vector[9] > 0.018:
            output.append("The section contains a noticeable personal voice.")
        if vector[15] > 0.025:
            output.append("Several three-word sequences repeat.")
        return output[:4]

    def analyze(self, text: str) -> dict:
        paragraphs = []
        weighted = 0.0
        total = 0
        trained = self.model is not None
        for position, chunk in enumerate(split_chunks(text), 1):
            probability = float(self.model.predict_proba([chunk])[0][1]) if trained else self.heuristic(chunk)
            probability = round(float(np.clip(probability, 0, 1)), 4)
            count = word_count(chunk)
            weighted += probability * count
            total += count
            paragraphs.append({
                "position": position,
                "text": chunk,
                "word_count": count,
                "ai_likelihood": probability,
                "risk_level": self.risk(probability),
                "reasons": self.reasons(chunk, trained),
            })
        overall = round(weighted / max(total, 1), 4)
        distance = abs(overall - 0.5)
        confidence = "low" if not trained or total < 100 else "high" if total >= 220 and distance >= 0.25 else "medium" if total >= 140 and distance >= 0.12 else "low"
        return {
            "ai_likelihood": overall,
            "confidence": confidence,
            "risk_level": self.risk(overall),
            "method": "trained_tfidf_stylometric_ensemble" if trained else "demo_heuristic",
            "model_version": self.metadata.get("version", "demo-v1"),
            "paragraphs": paragraphs,
        }


detector = DetectorEngine()
