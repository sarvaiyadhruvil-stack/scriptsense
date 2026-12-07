# ScriptSense ML (`ml/`)

Data preparation, training, calibration, evaluation and inference for the AI-writing detector,
plus the similarity-engine building blocks. See `../docs/` for the data card, model card, limitations and audit.

Raw and processed data and model artifacts live **outside the repo** in `SCRIPTSENSE_DATA_DIR`
(default `%USERPROFILE%\scriptsense_data`). Manifests are written to `../data/manifests/` and are tracked.

## Setup
```bash
python -m venv %USERPROFILE%/scriptsense_data/venv
%USERPROFILE%/scriptsense_data/venv/Scripts/python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cu128
%USERPROFILE%/scriptsense_data/venv/Scripts/python -m pip install -r ml/requirements.txt
```

## Pipeline (run from the repo root; `PY` = the venv python)
| Step | Command |
|---|---|
| Download + verify hashes | `PY ml/scripts/download_datasets.py txd22 semeval raid_train` |
| Profile raw data | `PY ml/scripts/inspect_datasets.py txd22 semeval raid` |
| Canonical rows | `PY ml/scripts/prepare_semeval.py`, `PY ml/scripts/prepare_txd22.py`, `PY ml/scripts/prepare_raid.py` (≈20 min, two passes over 11.8 GB) |
| Quality filter, dedup, grouped splits, leakage audit | `PY ml/scripts/deduplicate_and_split.py` |
| Train | `PY ml/scripts/train_detector.py --set run_name=deberta_multitask_s1` |
| RoBERTa binary baseline | `PY ml/scripts/train_detector.py --set run_name=roberta_binary_s1 model_name=roberta-base mode=binary freeze_word_embeddings=false` |
| Ablation example | `... --set run_name=abl_no_raid_para ablation={exclude_raid_paraphrase: true}` |
| Smoke subset | `... --set run_name=smoke max_train_rows=3000 max_val_rows=1000 epochs=1` |
| Calibrate (validation only) | `PY ml/scripts/calibrate_thresholds.py --run <run_name>` |
| Evaluate held-out sets | `PY ml/scripts/evaluate_detector.py --run <run_name>` |
| Tests | `cd ml && PY -m pytest` |

To serve a model, set `SCRIPTSENSE_MODEL_DIR=<data dir>/artifacts/runs/<run_name>/best` in `backend/.env`.
