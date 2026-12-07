---
title: ScriptSense
emoji: 🛡️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# ScriptSense — A Two-Engine Academic Integrity Platform

ScriptSense analyses the **origin** of written work (human vs AI) and, separately, its
**overlap with existing sources** — as two independent reports, never one opaque score.
It is a probabilistic, human-in-the-loop decision-support tool, **not** an automatic verdict
and **not** a reproduction of any commercial detector.

## Two engines

1. **AI-writing origin analysis** — a multi-task `microsoft/deberta-v3-base` model predicts a
   four-class origin taxonomy:
   `HUMAN_ONLY`, `AI_GENERATED`, `AI_PARAPHRASED_OR_REFINED`, `MIXED_OR_AI_ASSISTED`,
   plus an auxiliary binary (human-vs-AI) head. Confidences are calibrated with
   temperature scaling on held-out data, thresholds are set under a false-positive
   constraint on human writing, and the engine can return **`INSUFFICIENT_EVIDENCE` /
   `UNCERTAIN`** instead of guessing.
2. **Source-similarity detection** — document fingerprinting, BM25 lexical retrieval and BGE
   semantic retrieval with passage alignment (early components implemented; not yet
   integrated into the serving path).

## Results (35% development model)

Measured on three held-out sets: binary **AUROC 0.988–0.995**, and strong recall on edited AI
text (TXD-22 paraphrased/mixed recall 0.912 / 0.894; RAID paraphrased recall 0.917). A known
limitation is reported openly: a 14.4% human false-positive rate on SemEval at the global
threshold, caused by cross-domain threshold transfer rather than ranking failure.

## Tech stack

- **ML:** PyTorch, Hugging Face Transformers (DeBERTa-v3), temperature-scaling calibration.
- **Backend:** FastAPI (per-tenant auth, document retention).
- **Frontend:** React + Vite + Tailwind CSS.
- **Storage:** MongoDB (falls back to a local JSON store when no database is configured).

## Repository layout

```
backend/   FastAPI service (app/deploy.py is the single-service deployment entrypoint)
frontend/  React + Vite dashboard
ml/        data pipeline, training, calibration, evaluation, inference, similarity
paper/     the research paper (LaTeX + PDF)
docs/      model card, data card, limitations
Dockerfile single-service image (builds the frontend, runs the API, serves both)
```

## Run locally

Backend (needs the trained model folder; set `SCRIPTSENSE_MODEL_DIR` in `backend/.env`):
```
cd backend
python -m uvicorn app.main:app --port 8000
```
Frontend:
```
cd frontend
npm install
npm run dev
```
Then open http://localhost:5173.

## Deploy (Hugging Face Spaces)

This repo is a ready-to-build Docker Space. See `deploy/DEPLOY_HUGGINGFACE.md` for the full
steps (upload the 710 MB model to a Hugging Face model repo, set `MODEL_REPO`, push). The
model weights are intentionally **not** stored in Git.

---

*Dhruvil Sarvaiya · Harsh Senghani · Aryamman Devaani · Prerana Shimpi · Guide: Prof. Stevina Dias ·
Department of Information Technology, SVKM's Dwarkadas J. Sanghvi College of Engineering.*
