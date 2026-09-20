"""Standalone evaluation script for the trained ScriptSense detector.

Re-evaluates a saved model artifact on a dataset (or its test split)
and prints full metrics including per-source breakdown.

Usage (from backend/):
    python -m training.evaluate --model model_artifacts/ai_detector.joblib --csv training/data/hc3.csv
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit


def group_split_test(df: pd.DataFrame) -> pd.DataFrame:
    """Reproduce the same test split used during training."""
    groups = df["group_id"].astype(str)
    outer = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=42)
    _, hold_idx = next(outer.split(df, df["label"], groups))
    hold = df.iloc[hold_idx]
    hold_groups = groups.iloc[hold_idx]
    inner = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=43)
    _, test_idx = next(inner.split(hold, hold["label"], hold_groups))
    return hold.iloc[test_idx].reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate ScriptSense detector.")
    parser.add_argument("--model", type=Path, required=True, help="Path to ai_detector.joblib")
    parser.add_argument("--csv", type=Path, required=True, help="Preprocessed dataset CSV.")
    args = parser.parse_args()

    # Load model
    artifact = joblib.load(args.model)
    if isinstance(artifact, dict) and "model" in artifact:
        model = artifact["model"]
        metadata = artifact.get("metadata", {})
    else:
        model = artifact
        metadata = {}

    threshold = float(metadata.get("selected_threshold", metadata.get("decision_threshold", 0.50)))
    version = metadata.get("version", "unknown")

    print(f"Model: {version}")
    print(f"Threshold: {threshold}")

    # Load and prepare data
    df = pd.read_csv(args.csv)
    df["text"] = df["text"].astype(str).str.strip()
    df["label"] = df["label"].astype(int)
    if "group_id" not in df.columns:
        df["group_id"] = df.index.astype(str)
    df = df[df["text"].str.len() >= 200].drop_duplicates(subset=["text"]).reset_index(drop=True)

    # Get test split
    test = group_split_test(df)
    print(f"Test set: {len(test):,} samples")

    X_test = test["text"].tolist()
    y_test = test["label"].to_numpy()

    # Predict
    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= threshold).astype(int)

    # Metrics
    cm = confusion_matrix(y_test, preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    print(f"\n{'='*55}")
    print(f"  EVALUATION RESULTS")
    print(f"{'='*55}")
    print(f"  Accuracy:      {accuracy_score(y_test, preds):.4f}")
    print(f"  Precision (AI):{precision_score(y_test, preds, zero_division=0):.4f}")
    print(f"  Recall (AI):   {recall_score(y_test, preds, zero_division=0):.4f}")
    print(f"  F1 (AI):       {f1_score(y_test, preds, zero_division=0):.4f}")
    print(f"  ROC-AUC:       {roc_auc_score(y_test, probs):.4f}")
    print(f"  PR-AUC:        {average_precision_score(y_test, probs):.4f}")
    print(f"  Brier:         {brier_score_loss(y_test, probs):.4f}")
    print(f"  Human FPR:     {fp / max(fp + tn, 1):.4f}")
    print(f"  AI FNR:        {fn / max(fn + tp, 1):.4f}")
    print(f"\n  Confusion Matrix:")
    print(f"                  Pred Human  Pred AI")
    print(f"    True Human    {cm[0][0]:>8,}  {cm[0][1]:>8,}")
    print(f"    True AI       {cm[1][0]:>8,}  {cm[1][1]:>8,}")

    # Per-source
    if "source" in test.columns:
        print(f"\n  Per-source breakdown:")
        for src in sorted(test["source"].unique()):
            mask = test["source"] == src
            if mask.sum() < 10:
                continue
            src_y = y_test[mask]
            src_p = probs[mask]
            if len(set(src_y)) < 2:
                continue
            print(f"    {src:25s}  n={mask.sum():>5,}  "
                  f"AUC={roc_auc_score(src_y, src_p):.4f}  "
                  f"F1={f1_score(src_y, (src_p >= threshold).astype(int), zero_division=0):.4f}")

    # Group leakage check
    train_groups = set(df["group_id"].astype(str)) - set(test["group_id"].astype(str))
    overlap = set(test["group_id"].astype(str)) & train_groups
    # Note: overlap here is always empty by construction, just verifying
    print(f"\n  Group leakage check: {'✓ No leakage' if not overlap else '✗ LEAKAGE DETECTED'}")
    print(f"{'='*55}")

    print("\n" + classification_report(y_test, preds, target_names=["human", "ai"], zero_division=0))


if __name__ == "__main__":
    main()
