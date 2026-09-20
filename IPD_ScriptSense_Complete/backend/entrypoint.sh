#!/usr/bin/env sh
set -eu
if [ "${SEED_DEMO:-false}" = "true" ]; then
  python -m app.seed
fi
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
