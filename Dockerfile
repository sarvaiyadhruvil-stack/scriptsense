# =====================================================================
#  ScriptSense — single-service image for Hugging Face Spaces (Docker)
#  Stage 1 builds the React frontend; stage 2 runs the FastAPI backend,
#  serves that frontend, and downloads the trained model at startup.
#  Serves on port 7860 (the Hugging Face Spaces default).
# =====================================================================

# ---------- Stage 1: build the React frontend ----------
FROM node:20-slim AS frontend
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
# Empty base URL => the built site calls the same origin that serves it.
ENV VITE_API_BASE_URL=""
RUN npm run build          # outputs /fe/dist

# ---------- Stage 2: Python backend + model ----------
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/backend \
    FRONTEND_DIR=/app/frontend_dist \
    UPLOAD_DIR=/tmp/uploads \
    MODEL_CACHE_DIR=/tmp/scriptsense_model \
    HF_HOME=/tmp/hf

WORKDIR /app

# PyTorch (CPU build) first, then the rest of the dependencies.
COPY deploy/requirements-deploy.txt /app/requirements.txt
RUN pip install --no-cache-dir torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r /app/requirements.txt

# Application code and the ML package used for inference.
COPY backend/ /app/backend/
COPY ml/ /app/ml/
# Built frontend from stage 1.
COPY --from=frontend /fe/dist /app/frontend_dist

# Make working dirs writable (HF Spaces may run as a non-root user).
RUN mkdir -p /tmp/uploads /tmp/scriptsense_model /tmp/hf \
 && chmod -R 777 /app /tmp/uploads /tmp/scriptsense_model /tmp/hf

EXPOSE 7860
WORKDIR /app/backend
CMD ["uvicorn", "app.deploy:app", "--host", "0.0.0.0", "--port", "7860"]
