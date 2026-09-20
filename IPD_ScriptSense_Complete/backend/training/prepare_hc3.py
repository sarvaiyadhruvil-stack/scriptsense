"""Download and preprocess the HC3 dataset for binary AI-text detection.

Loads the Hello-SimpleAI/HC3 "all" split from Hugging Face (parquet format),
flattens human_answers and chatgpt_answers into individual rows, cleans text,
removes duplicates and short passages, and saves a CSV ready for training.

Usage (from backend/):
    python -m training.prepare_hc3 --output training/data/hc3.csv
"""

from __future__ import annotations

import argparse
import re
import tempfile
from collections import Counter
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

# HC3 parquet URL (auto-converted by Hugging Face)
PARQUET_URL = (
    "https://huggingface.co/api/datasets/Hello-SimpleAI/HC3"
    "/parquet/all/train/0000.parquet"
)

MIN_CHARS = 200  # minimum character count per passage


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving casing and punctuation."""
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(lines).strip()


def download_parquet(url: str) -> Path:
    """Download a parquet file to a temporary location."""
    tmp = Path(tempfile.mktemp(suffix=".parquet"))
    print(f"Downloading HC3 parquet from Hugging Face …")
    with httpx.Client(follow_redirects=True, timeout=180) as client:
        resp = client.get(url)
        resp.raise_for_status()
        tmp.write_bytes(resp.content)
    print(f"  Downloaded {tmp.stat().st_size / 1024 / 1024:.1f} MB")
    return tmp


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare HC3 dataset for AI-text detection training."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).parent / "data" / "hc3.csv",
        help="Path for the output CSV.",
    )
    parser.add_argument(
        "--min-chars",
        type=int,
        default=MIN_CHARS,
        help="Minimum character count per passage.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Download
    # ------------------------------------------------------------------
    parquet_path = download_parquet(PARQUET_URL)
    df_raw = pd.read_parquet(parquet_path)
    parquet_path.unlink(missing_ok=True)
    print(f"  Loaded {len(df_raw):,} HC3 records.\n")

    # ------------------------------------------------------------------
    # 2. Flatten into binary-classification rows
    # ------------------------------------------------------------------
    rows: list[dict] = []
    answer_counter = 0

    for question_id, record in df_raw.iterrows():
        question_text = str(record.get("question", "")).strip()
        source = str(record.get("source", "unknown")).strip() or "unknown"

        human_answers = record.get("human_answers")
        if human_answers is None: human_answers = []
        chatgpt_answers = record.get("chatgpt_answers")
        if chatgpt_answers is None: chatgpt_answers = []

        for answer in human_answers:
            text = clean_text(str(answer))
            if not text:
                continue
            rows.append({
                "text": text,
                "label": 0,
                "label_name": "human",
                "source": source,
                "generator": "human",
                "question": question_text,
                "question_id": int(question_id),
                "answer_id": answer_counter,
                "group_id": int(question_id),
            })
            answer_counter += 1

        for answer in chatgpt_answers:
            text = clean_text(str(answer))
            if not text:
                continue
            rows.append({
                "text": text,
                "label": 1,
                "label_name": "ai",
                "source": source,
                "generator": "chatgpt",
                "question": question_text,
                "question_id": int(question_id),
                "answer_id": answer_counter,
                "group_id": int(question_id),
            })
            answer_counter += 1

    df = pd.DataFrame(rows)
    print(f"Flattened: {len(df):,} total passages")

    # ------------------------------------------------------------------
    # 3. Clean
    # ------------------------------------------------------------------
    before = len(df)
    df = df.dropna(subset=["text"])
    df = df[df["text"].str.strip().str.len() > 0]
    null_removed = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset=["text"])
    dup_removed = before - len(df)

    before = len(df)
    df = df[df["text"].str.len() >= args.min_chars]
    short_removed = before - len(df)

    df = df.reset_index(drop=True)

    # ------------------------------------------------------------------
    # 4. Statistics
    # ------------------------------------------------------------------
    human_count = int((df.label == 0).sum())
    ai_count = int((df.label == 1).sum())
    text_lengths = df["text"].str.len()
    word_counts = df["text"].str.split().str.len()
    unique_questions = df["question_id"].nunique()
    source_counts = df["source"].value_counts().to_dict()

    print(f"\n{'='*55}")
    print(f"  HC3 Dataset Statistics")
    print(f"{'='*55}")
    print(f"  Total samples:        {len(df):>8,}")
    print(f"  Human samples:        {human_count:>8,}  ({human_count/len(df)*100:.1f}%)")
    print(f"  AI samples:           {ai_count:>8,}  ({ai_count/len(df)*100:.1f}%)")
    print(f"  Unique questions:     {unique_questions:>8,}")
    print(f"  Avg text length:      {text_lengths.mean():>8,.0f} chars")
    print(f"  Median text length:   {text_lengths.median():>8,.0f} chars")
    print(f"  Avg word count:       {word_counts.mean():>8,.0f} words")
    print(f"  Median word count:    {word_counts.median():>8,.0f} words")
    print(f"  Null rows removed:    {null_removed:>8,}")
    print(f"  Duplicates removed:   {dup_removed:>8,}")
    print(f"  Short (<{args.min_chars}c) removed:{short_removed:>8,}")
    print(f"\n  Samples by source:")
    for src, cnt in sorted(source_counts.items()):
        print(f"    {src:25s} {cnt:>6,}")
    print(f"{'='*55}\n")

    # ------------------------------------------------------------------
    # 5. Save
    # ------------------------------------------------------------------
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"Saved {len(df):,} rows -> {args.output}")


if __name__ == "__main__":
    main()
