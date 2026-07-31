"""
Text preprocessing: paragraph segmentation and 3-sentence sliding window generation.
Wraps existing preprocessing_service with paragraph-aware logic.
"""
import re
from typing import List, Dict, Any, Tuple
from app.services.preprocessing_service import clean_text, segment_sentences, tokenize_words


def extract_paragraphs(text: str) -> List[str]:
    """
    Splits text into meaningful paragraphs.
    Preserves paragraph boundaries.
    Removes obviously empty/invalid paragraphs.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []

    # Split on double newline first
    raw_paragraphs = re.split(r'\n{2,}', cleaned)

    paragraphs = []
    for para in raw_paragraphs:
        para = para.strip()
        # Skip empty or very short paragraphs (less than 20 chars)
        if not para or len(para) < 20:
            continue
        # Skip lines that look like headers only (all caps, short)
        words = tokenize_words(para)
        word_count = len([w for w in words if w.isalnum()])
        if word_count < 3:
            continue
        paragraphs.append(para)

    return paragraphs


def generate_windows(sentences: List[str], window_size: int = 3, stride: int = 1) -> List[str]:
    """
    Generates overlapping sliding windows of sentences.
    Window size: 3 sentences, stride: 1 sentence.

    Example:
        sentences = [S1, S2, S3, S4, S5]
        windows   = [S1+S2+S3, S2+S3+S4, S3+S4+S5]
    """
    if not sentences:
        return []

    if len(sentences) <= window_size:
        return [" ".join(sentences)]

    windows = []
    for i in range(0, len(sentences) - window_size + 1, stride):
        window = " ".join(sentences[i: i + window_size])
        windows.append(window)

    return windows


def segment_paragraph_windows(paragraph: str, window_size: int = 3, stride: int = 1) -> Tuple[List[str], List[str]]:
    """
    Segments a paragraph into sentences and then generates sliding windows.
    Returns (sentences, windows).
    """
    sentences = segment_sentences(paragraph)
    windows = generate_windows(sentences, window_size, stride)
    return sentences, windows


def preprocess_document(text: str, window_size: int = 3, stride: int = 1) -> List[Dict[str, Any]]:
    """
    Full document preprocessing pipeline.
    Returns a list of paragraph dicts, each containing:
        - paragraph_index: int
        - text: str (full paragraph)
        - sentences: List[str]
        - windows: List[str]
        - word_count: int
        - sentence_count: int
    """
    paragraphs = extract_paragraphs(text)
    result = []

    for idx, para in enumerate(paragraphs):
        sentences, windows = segment_paragraph_windows(para, window_size, stride)
        words = tokenize_words(para)
        word_count = len([w for w in words if w.isalnum()])

        result.append({
            "paragraph_index": idx,
            "text": para,
            "sentences": sentences,
            "windows": windows,
            "word_count": word_count,
            "sentence_count": len(sentences),
        })

    return result
