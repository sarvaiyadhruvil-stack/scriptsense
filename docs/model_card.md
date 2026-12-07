# Model card: ScriptSense AI-writing detector

## Status (2026-10-25): no production model has been trained
Only a **smoke run** exists: `smoke_deberta_mt_s1`. It was trained on a documented 3,000-row stratified subset for 1 epoch to verify the pipeline. Its metrics are not results, and it must not be used for real decisions. The analyzer adds a warning to `limitations` whenever a subset-trained model is loaded.

## Architecture
- Encoder: `microsoft/deberta-v3-base` (MIT), 184M parameters. Baseline: `roberta-base` (MIT), run on identical splits.
- A four-way provenance head (`HUMAN_ONLY`, `AI_GENERATED`, `AI_PARAPHRASED_OR_REFINED`, `MIXED_OR_AI_ASSISTED`) and an auxiliary binary head (human-only vs. AI-involved). Both heads read the first-token representation.
- Loss: class-weighted (inverse-sqrt frequency) four-way cross-entropy plus 0.5 × binary cross-entropy. Labels marked UNKNOWN are masked out of their head's loss.
- Calibration: separate temperature scaling for each head, fitted on validation only. The deployed threshold is chosen on validation human writing at a declared false-positive rate. `auto` picks 1% when there are at least 10 expected false positives, otherwise 5%.

## Training configuration and hardware constraints
The configuration is `ml/configs/ai_detector.yaml`: max_length 384, learning rate 2e-5, AdamW (weight decay 0.01), warmup 0.06, effective batch 16 (4 × accumulation 4), bf16 autocast with **fp32 master weights**, gradient checkpointing, early stopping on validation four-way macro-F1.

Measured on an RTX 3050 Laptop GPU with 4 GB VRAM:
- Batch 4 with frozen word embeddings peaks at 3.48 GB and runs at about 12 samples/s.
- Batch 8 needs 5.2–6.0 GB and spills into system RAM, dropping to about 2 samples/s.
- **The word-embedding matrix is frozen** (98M of 184M parameters) to fit the GPU. Run an unfrozen comparison before making final claims.
- At about 12 samples/s, one epoch over the 276,514 training rows takes about 6.3 hours. The full protocol (DeBERTa and RoBERTa baselines, 3 seeds, 3 ablations) needs roughly 10+ multi-epoch runs. That is about 1–2 weeks on this laptop, or a few hours per run on a 24 GB+ GPU.

## Bug found and fixed
transformers 5.x loads checkpoints in their stored dtype, and the deberta-v3-base checkpoint is fp16. Training those fp16 parameters produced NaN losses within 50 steps. The model now loads with `dtype=torch.float32`.

## Evaluation protocol
`ml/scripts/evaluate_detector.py` produces the following:
- Per held-out set: four-way macro-F1, per-class precision/recall/F1 and confusion matrix; binary AUROC, AUPRC and F1; human FPR and AI recall at the deployed threshold; flag rate by true class (paraphrased, mixed); Brier score, ECE and reliability bins.
- Grouped-bootstrap 95% CIs for macro-F1, AUROC and human FPR.
- Slices by domain, generator, attack type and length.
- An unseen-generator subset (`cohere*`) on the RAID challenge set.
- Every evaluation on a final set is logged to `final_eval_audit.jsonl`.

## Results
None yet for a full model. This section must be filled from `runs/<run>/eval/metrics_summary.csv` once full runs finish. Do not insert target numbers here.
