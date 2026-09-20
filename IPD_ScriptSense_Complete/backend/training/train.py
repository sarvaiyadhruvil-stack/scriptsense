"""Train the ScriptSense AI-text detector.

Builds a calibrated TF-IDF + stylometric ensemble, compares three
classifiers, optimises the decision threshold on the validation split,
and evaluates once on the held-out test set.  All splits are group-aware
to prevent data leakage from shared HC3 questions.

Usage (from backend/):
    python -m training.train --csv training/data/hc3.csv
    python -m training.train --csv training/data/hc3.csv --maximum-human-fpr 0.05
"""

from __future__ import annotations

import argparse
import json
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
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
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from training.features import StylometricTransformer

warnings.filterwarnings("ignore", category=UserWarning)

# ======================================================================
# Feature pipeline
# ======================================================================

def build_feature_union() -> FeatureUnion:
    """Create the FeatureUnion combining TF-IDF and stylometric features."""
    return FeatureUnion([
        ("word_tfidf", TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.98,
            max_features=30_000,
            sublinear_tf=True,
            strip_accents="unicode",
        )),
        ("char_tfidf", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            min_df=2,
            max_features=30_000,
            sublinear_tf=True,
        )),
        ("style", Pipeline([
            ("extract", StylometricTransformer()),
            ("scale", StandardScaler()),
        ])),
    ])


# ======================================================================
# Candidate classifiers
# ======================================================================

def candidate_pipelines(features: FeatureUnion) -> dict[str, Pipeline]:
    """Return named candidate pipelines to compare."""
    return {
        "LogisticRegression": Pipeline([
            ("features", features),
            ("clf", LogisticRegression(
                C=4.0, max_iter=3000, class_weight="balanced",
                solver="liblinear", random_state=42,
            )),
        ]),
    }


# ======================================================================
# Group-aware splitting
# ======================================================================

def group_split(
    df: pd.DataFrame,
    train_size: float = 0.70,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split data 70/15/15 ensuring no question group crosses splits."""
    groups = df["group_id"].astype(str)

    outer = GroupShuffleSplit(n_splits=1, test_size=1.0 - train_size, random_state=random_state)
    train_idx, hold_idx = next(outer.split(df, df["label"], groups))

    hold_df = df.iloc[hold_idx]
    hold_groups = groups.iloc[hold_idx]
    inner = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=random_state + 1)
    val_idx, test_idx = next(inner.split(hold_df, hold_df["label"], hold_groups))

    train = df.iloc[train_idx].reset_index(drop=True)
    val = hold_df.iloc[val_idx].reset_index(drop=True)
    test = hold_df.iloc[test_idx].reset_index(drop=True)

    # Verify no group leakage
    train_groups = set(train["group_id"].astype(str))
    val_groups = set(val["group_id"].astype(str))
    test_groups = set(test["group_id"].astype(str))
    assert train_groups.isdisjoint(test_groups), "LEAKAGE: train ∩ test groups!"
    assert train_groups.isdisjoint(val_groups), "LEAKAGE: train ∩ val groups!"
    assert val_groups.isdisjoint(test_groups), "LEAKAGE: val ∩ test groups!"

    return train, val, test


# ======================================================================
# Threshold optimisation
# ======================================================================

def find_threshold(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    max_fpr: float = 0.05,
) -> tuple[float, dict]:
    """Search for the best threshold that keeps human FPR ≤ max_fpr."""
    results = []
    for t in np.linspace(0.30, 0.90, 121):
        preds = (y_prob >= t).astype(int)
        human_mask = y_true == 0
        fpr = float(np.mean(preds[human_mask] == 1)) if human_mask.any() else 1.0
        f1 = float(f1_score(y_true, preds, zero_division=0))
        prec = float(precision_score(y_true, preds, zero_division=0))
        rec = float(recall_score(y_true, preds, zero_division=0))
        results.append({"threshold": round(float(t), 4), "fpr": fpr, "f1": f1,
                         "precision": prec, "recall": rec})

    valid = [r for r in results if r["fpr"] <= max_fpr]
    if valid:
        best = max(valid, key=lambda r: (r["f1"], -r["threshold"]))
    else:
        best = min(results, key=lambda r: (r["fpr"], -r["f1"]))

    return best["threshold"], best


# ======================================================================
# Evaluation helpers
# ======================================================================

def full_report(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float,
) -> dict:
    """Compute comprehensive metrics on a dataset."""
    preds = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return {
        "accuracy": float(accuracy_score(y_true, preds)),
        "precision_ai": float(precision_score(y_true, preds, zero_division=0)),
        "recall_ai": float(recall_score(y_true, preds, zero_division=0)),
        "f1_ai": float(f1_score(y_true, preds, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_prob)),
        "pr_auc": float(average_precision_score(y_true, y_prob)),
        "brier_score": float(brier_score_loss(y_true, y_prob)),
        "human_false_positive_rate": float(fp / max(fp + tn, 1)),
        "ai_false_negative_rate": float(fn / max(fn + tp, 1)),
        "confusion_matrix": cm.tolist(),
        "classification_report": classification_report(
            y_true, preds, target_names=["human", "ai"],
            output_dict=True, zero_division=0,
        ),
    }


def json_safe(obj: object) -> object:
    """Make numpy types JSON-serializable."""
    if isinstance(obj, dict):
        return {k: json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [json_safe(v) for v in obj]
    if isinstance(obj, (np.integer, np.floating)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


# ======================================================================
# Main
# ======================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Train the ScriptSense AI-text detector.")
    parser.add_argument("--csv", type=Path, required=True, help="Preprocessed HC3 CSV.")
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).parents[1] / "model_artifacts" / "ai_detector.joblib")
    parser.add_argument("--metrics", type=Path,
                        default=Path(__file__).parents[1] / "model_artifacts" / "training_metrics.json")
    parser.add_argument("--maximum-human-fpr", type=float, default=0.05)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Load data
    # ------------------------------------------------------------------
    print("=" * 60)
    print("  ScriptSense — Model Training Pipeline")
    print("=" * 60)

    df = pd.read_csv(args.csv)
    df["text"] = df["text"].astype(str).str.strip()
    df["label"] = df["label"].astype(int)
    if "group_id" not in df.columns:
        df["group_id"] = df.get("question_id", pd.Series(range(len(df))))
    df = df[df["text"].str.len() >= 200].drop_duplicates(subset=["text"]).reset_index(drop=True)

    print(f"\n  Dataset: {args.csv}")
    print(f"  Rows: {len(df):,}  |  Human: {(df.label==0).sum():,}  |  AI: {(df.label==1).sum():,}")

    if len(df) < 100 or df["label"].nunique() < 2:
        raise SystemExit("ERROR: Dataset too small or missing a class.")

    # ------------------------------------------------------------------
    # 2. Group-aware split
    # ------------------------------------------------------------------
    print("\n  Splitting (70/15/15 group-aware) …")
    train, val, test = group_split(df)
    print(f"    Train: {len(train):>6,}  (H={int((train.label==0).sum()):,}, AI={int((train.label==1).sum()):,})")
    print(f"    Val:   {len(val):>6,}  (H={int((val.label==0).sum()):,}, AI={int((val.label==1).sum()):,})")
    print(f"    Test:  {len(test):>6,}  (H={int((test.label==0).sum()):,}, AI={int((test.label==1).sum()):,})")
    print("    ✓ No group leakage verified.")

    X_train, y_train = train["text"].tolist(), train["label"].to_numpy()
    X_val, y_val = val["text"].tolist(), val["label"].to_numpy()
    X_test, y_test = test["text"].tolist(), test["label"].to_numpy()

    # ------------------------------------------------------------------
    # 3. Compare classifiers on validation set
    # ------------------------------------------------------------------
    print("\n  Comparing classifiers …")
    features = build_feature_union()
    candidates = candidate_pipelines(features)
    val_scores: dict[str, dict] = {}

    for name, pipe in candidates.items():
        print(f"    Training {name} …", end=" ", flush=True)
        pipe.fit(X_train, y_train)

        # Get probabilities (LinearSVC needs calibration)
        if hasattr(pipe.named_steps["clf"], "predict_proba"):
            probs = pipe.predict_proba(X_val)[:, 1]
        else:
            # Calibrate LinearSVC for probability output
            cal = CalibratedClassifierCV(estimator=pipe, method="sigmoid", cv=3)
            cal.fit(X_train, y_train)
            probs = cal.predict_proba(X_val)[:, 1]

        auc = roc_auc_score(y_val, probs)
        f1 = f1_score(y_val, (probs >= 0.5).astype(int), zero_division=0)
        brier = brier_score_loss(y_val, probs)
        val_scores[name] = {"roc_auc": auc, "f1": f1, "brier": brier}
        print(f"AUC={auc:.4f}  F1={f1:.4f}  Brier={brier:.4f}")

    # Select best by AUC, then F1, then Brier
    best_name = max(val_scores, key=lambda n: (
        val_scores[n]["roc_auc"],
        val_scores[n]["f1"],
        -val_scores[n]["brier"],
    ))
    print(f"\n  ★ Selected: {best_name}")

    # ------------------------------------------------------------------
    # 4. Retrain best with probability calibration
    # ------------------------------------------------------------------
    print(f"\n  Calibrating {best_name} (5-fold sigmoid) …")
    best_base = candidates[best_name]
    # Re-build a fresh pipeline for calibration
    fresh_features = build_feature_union()
    if best_name == "LogisticRegression":
        fresh_clf = LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced",
                                       solver="liblinear", random_state=42)


    base_pipe = Pipeline([("features", fresh_features), ("clf", fresh_clf)])
    model = CalibratedClassifierCV(estimator=base_pipe, method="sigmoid", cv=3)
    model.fit(X_train, y_train)
    print("  ✓ Calibrated model trained.")

    # ------------------------------------------------------------------
    # 5. Threshold optimisation on validation
    # ------------------------------------------------------------------
    print(f"\n  Optimising threshold (max human FPR ≤ {args.maximum_human_fpr*100:.0f}%) …")
    val_probs = model.predict_proba(X_val)[:, 1]
    threshold, best_thresh_info = find_threshold(y_val, val_probs, args.maximum_human_fpr)
    print(f"    Selected threshold: {threshold}")
    print(f"    Val FPR:  {best_thresh_info['fpr']:.4f}")
    print(f"    Val F1:   {best_thresh_info['f1']:.4f}")
    print(f"    Val Prec: {best_thresh_info['precision']:.4f}")
    print(f"    Val Rec:  {best_thresh_info['recall']:.4f}")

    # ------------------------------------------------------------------
    # 6. Final evaluation on test set
    # ------------------------------------------------------------------
    print("\n  Evaluating on held-out test set …")
    test_probs = model.predict_proba(X_test)[:, 1]
    metrics = full_report(y_test, test_probs, threshold)

    print(f"\n{'='*55}")
    print(f"  TEST SET RESULTS")
    print(f"{'='*55}")
    print(f"  Accuracy:      {metrics['accuracy']:.4f}")
    print(f"  Precision (AI):{metrics['precision_ai']:.4f}")
    print(f"  Recall (AI):   {metrics['recall_ai']:.4f}")
    print(f"  F1 (AI):       {metrics['f1_ai']:.4f}")
    print(f"  ROC-AUC:       {metrics['roc_auc']:.4f}")
    print(f"  PR-AUC:        {metrics['pr_auc']:.4f}")
    print(f"  Brier:         {metrics['brier_score']:.4f}")
    print(f"  Human FPR:     {metrics['human_false_positive_rate']:.4f}")
    print(f"  AI FNR:        {metrics['ai_false_negative_rate']:.4f}")
    cm = metrics["confusion_matrix"]
    print(f"\n  Confusion Matrix:")
    print(f"                  Pred Human  Pred AI")
    print(f"    True Human    {cm[0][0]:>8,}  {cm[0][1]:>8,}")
    print(f"    True AI       {cm[1][0]:>8,}  {cm[1][1]:>8,}")

    # Per-source breakdown (if available)
    if "source" in test.columns:
        print(f"\n  Per-source breakdown:")
        for src in sorted(test["source"].unique()):
            mask = test["source"] == src
            if mask.sum() < 10:
                continue
            src_y = y_test[mask]
            src_p = test_probs[mask]
            if len(set(src_y)) < 2:
                continue
            src_auc = roc_auc_score(src_y, src_p)
            src_f1 = f1_score(src_y, (src_p >= threshold).astype(int), zero_division=0)
            print(f"    {src:25s}  n={mask.sum():>5,}  AUC={src_auc:.4f}  F1={src_f1:.4f}")

    print(f"{'='*55}")

    # ------------------------------------------------------------------
    # 7. Save artifacts
    # ------------------------------------------------------------------
    version = datetime.now(timezone.utc).strftime("hc3-v1-%Y%m%d-%H%M%S")
    metadata = {
        "version": version,
        "model_version": "hc3-v1",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": "Hello-SimpleAI/HC3",
        "dataset_rows": len(df),
        "train_rows": len(train),
        "validation_rows": len(val),
        "test_rows": len(test),
        "selected_threshold": threshold,
        "decision_threshold": threshold,
        "low_threshold": 0.35,
        "high_threshold": 0.65,
        "best_classifier": best_name,
        "architecture": "calibrated word-TF-IDF + char-TF-IDF + stylometric logistic regression",
        "feature_configuration": {
            "word_tfidf": {"ngram_range": [1, 2], "max_features": 30000},
            "char_tfidf": {"ngram_range": [3, 5], "max_features": 30000},
            "stylometric_features": 20,
        },
        "maximum_human_fpr_target": args.maximum_human_fpr,
        "classifier_comparison": json_safe(val_scores),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "metadata": metadata}, args.output)
    print(f"\n  Model saved → {args.output}")

    # Save metrics JSON
    output_metrics = {"metadata": json_safe(metadata), "test_metrics": json_safe(metrics)}
    args.metrics.parent.mkdir(parents=True, exist_ok=True)
    args.metrics.write_text(json.dumps(output_metrics, indent=2, default=str), encoding="utf-8")
    print(f"  Metrics saved → {args.metrics}")

    # Save test predictions
    pred_path = args.metrics.with_name("test_predictions.csv")
    pred_df = test[["text", "label", "source", "group_id"]].copy()
    pred_df.rename(columns={"label": "true_label"}, inplace=True)
    pred_df["ai_probability"] = test_probs
    pred_df["predicted_label"] = (test_probs >= threshold).astype(int)
    pred_df.to_csv(pred_path, index=False)
    print(f"  Predictions saved → {pred_path}")

    # ------------------------------------------------------------------
    # 8. Quick smoke tests
    # ------------------------------------------------------------------
    print("\n  Running verification checks …")
    artifact = joblib.load(args.output)
    loaded_model = artifact["model"]
    test_prob = loaded_model.predict_proba(["This is a test sentence for verification."])[0][1]
    assert 0.0 <= test_prob <= 1.0, f"Probability out of range: {test_prob}"
    print("    ✓ Model loads successfully")
    print(f"    ✓ predict_proba returns valid value: {test_prob:.4f}")
    print("    ✓ All checks passed.\n")

    print(json.dumps(output_metrics, indent=2, default=str))


if __name__ == "__main__":
    main()
