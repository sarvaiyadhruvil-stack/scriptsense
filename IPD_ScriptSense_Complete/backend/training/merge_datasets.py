from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

COLUMNS = ["text", "label", "source", "generator", "genre", "group_id", "editing_level"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge ScriptSense training CSV files.")
    parser.add_argument("inputs", nargs="+", type=Path, help="One or more CSV files to merge.")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "data" / "combined_training.csv")
    parser.add_argument("--minimum-words", type=int, default=80)
    parser.add_argument("--balance", action="store_true", help="Down-sample the larger class to equal class counts.")
    args = parser.parse_args()

    frames: list[pd.DataFrame] = []
    for path in args.inputs:
        if not path.exists():
            raise SystemExit(f"Dataset not found: {path}")
        frame = pd.read_csv(path)
        missing = {"text", "label"} - set(frame.columns)
        if missing:
            raise SystemExit(f"{path} is missing required columns: {', '.join(sorted(missing))}")
        for column in COLUMNS:
            if column not in frame.columns:
                frame[column] = "unknown"
        frame["source"] = frame["source"].replace("unknown", path.stem)
        frames.append(frame[COLUMNS])

    combined = pd.concat(frames, ignore_index=True)
    combined["text"] = combined["text"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    combined["label"] = combined["label"].map(
        lambda value: 0 if str(value).strip().lower() in {"0", "human", "student"} else 1
    )
    combined = combined[combined["text"].str.split().str.len() >= args.minimum_words]
    combined = combined.drop_duplicates(subset=["text"]).reset_index(drop=True)

    fallback_groups = pd.Series([f"row_{index}" for index in combined.index], index=combined.index)
    group_text = combined["group_id"].astype(str).str.strip()
    combined["group_id"] = combined["group_id"].where(
        combined["group_id"].notna() & (group_text != "") & (group_text.str.lower() != "unknown"),
        fallback_groups,
    )

    if args.balance:
        counts = combined["label"].value_counts()
        if len(counts) != 2:
            raise SystemExit("Balancing requires both human and AI classes.")
        size = int(counts.min())
        combined = pd.concat(
            [combined[combined.label == label].sample(n=size, random_state=42) for label in (0, 1)],
            ignore_index=True,
        )

    combined = combined.sample(frac=1, random_state=42).reset_index(drop=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(args.output, index=False)
    counts = combined["label"].value_counts().to_dict()
    print(f"Saved {len(combined):,} passages to {args.output}")
    print(f"Human: {counts.get(0, 0):,}; AI/assisted: {counts.get(1, 0):,}")


if __name__ == "__main__":
    main()
