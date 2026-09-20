# ScriptSense / IPD — Academic Writing Analysis Platform

A complete student–teacher web application for reviewing academic writing patterns. It supports document upload, paragraph-level screening, writing-style comparison across submissions, citation-structure warnings, teacher review decisions, and a reproducible machine-learning training pipeline.

> **Important:** The score is a probabilistic screening signal. It cannot prove misconduct, calculate a literal percentage written by AI, or identify ChatGPT, Claude, Gemini, or another provider. A teacher must make the final decision using context and additional evidence.

## What is included

### Student experience

- Account registration and login
- Join a course using a course code
- View assignments and due dates
- Upload PDF, DOCX, or TXT work
- Read paragraph-level analysis
- View teacher feedback and review status
- Track consistency with earlier submissions

### Teacher experience

- Create courses and share course codes
- Create assignments
- View enrolled students
- Review all submissions
- Inspect paragraph heatmaps and explanations
- See citation-structure warnings
- Compare a student's recent writing profile
- Save one of three human decisions:
  - No concern
  - Needs clarification
  - Academic-integrity concern

### Technical implementation

- React 19 + TypeScript + Vite frontend
- FastAPI backend with automatic OpenAPI documentation
- SQLAlchemy database layer
- SQLite by default; PostgreSQL through Docker Compose
- JWT authentication and PBKDF2 password hashing
- PDF extraction with PyMuPDF
- DOCX extraction with python-docx
- Real training pipeline using:
  - word TF-IDF n-grams
  - character TF-IDF n-grams
  - 16 stylometric features
  - class-balanced logistic regression
  - probability calibration
  - group-aware train/validation/test splits
  - validation-based decision threshold
- Pytest end-to-end API test
- Seeded demonstration course and submissions
- Docker files and operating-system setup scripts

## Project structure

```text
ipd-complete/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── ml.py
│   │   ├── models.py
│   │   ├── security.py
│   │   └── seed.py
│   ├── model_artifacts/
│   ├── tests/
│   ├── training/
│   │   ├── data/dataset_template.csv
│   │   ├── prepare_hc3.py
│   │   └── train.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-training.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
├── scripts/
├── docker-compose.yml
├── MODEL_CARD.md
└── README.md
```

## Requirements

For local development:

- Python 3.11 or newer
- Node.js 20 or newer
- npm 10 or newer

Docker Desktop is optional.

## Fast setup on Windows

Open PowerShell in the project root:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_windows.ps1
.\scripts\start_windows.ps1
```

Open:

- Frontend: `http://localhost:5173`
- API documentation: `http://localhost:8000/docs`

## Manual local setup

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.seed
python -m uvicorn app.main:app --reload --port 8000
```

macOS/Linux activation:

```bash
source .venv/bin/activate
```

### 2. Frontend

Open a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

## Demo accounts

Run `python -m app.seed` once, then sign in with:

| Role | Email | Password |
|---|---|---|
| Teacher | `teacher@scriptsense.dev` | `Teacher@123` |
| Student | `student@scriptsense.dev` | `Student@123` |
| Admin | `admin@scriptsense.dev` | `Admin@123` |

The seed creates:

- one course with code `DEMO2026`
- three assignments
- three sample submissions
- student writing-history data

## Docker setup

```bash
docker compose up --build
```

Open:

- Frontend: `http://localhost:3000`
- Backend docs: `http://localhost:8000/docs`

Docker uses PostgreSQL and persistent volumes for the database, uploads, and model artifacts.

## Model modes

### Demo mode

The application starts without a fake trained model. Until a real artifact is present, it uses a clearly labeled low-confidence heuristic so that the complete workflow remains runnable.

The UI displays:

```text
Demo analysis
No trained artifact is loaded
```

Do not present demo-mode scores as accuracy results.

### Trained mode

After training, place this file at:

```text
backend/model_artifacts/ai_detector.joblib
```

Restart the backend. The UI then displays the trained model version.

## Prepare a starter dataset

Install the additional training dependency:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements-training.txt
```

Download and convert a balanced HC3 starter subset:

```powershell
python -m training.prepare_hc3 `
  --output training/data/hc3.csv `
  --limit-per-class 3000
```

HC3 is useful for bootstrapping, but it is not enough for an academic-assignment product. Add consented, de-identified student writing and matching AI-generated responses to the same prompts. Follow `docs/DATASET_GUIDE.md`.

Merge HC3 with one or more custom CSV files:

```powershell
python -m training.merge_datasets `
  training/data/hc3.csv `
  training/data/academic_custom.csv `
  --output training/data/combined_training.csv `
  --balance
```

Required CSV columns:

```csv
text,label,source,generator,genre,group_id,editing_level
```

Labels:

- `0`, `human`, or `student` = verified human writing
- all other values are treated as the AI-assisted class by the current script

Each passage must contain at least 80 words. Put all responses and edited variants from the same assignment prompt under the same `group_id`.

## Train the model

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m training.train `
  --csv training/data/combined_training.csv `
  --maximum-human-fpr 0.05
```

Generated files:

```text
backend/model_artifacts/ai_detector.joblib
backend/model_artifacts/training_metrics.json
backend/model_artifacts/test_predictions.csv
```

The training script performs:

1. text cleanup and duplicate removal
2. group-aware 70/15/15 splitting
3. class-balanced model fitting
4. probability calibration
5. validation-set threshold selection
6. held-out test evaluation
7. artifact and prediction export

## Recommended data volume for the strongest project result

A useful first baseline:

- 3,000 verified human passages
- 3,000 AI-generated passages
- 500–1,000 domain-specific academic samples per class

A stronger final evaluation should include writing from authors, prompts, subjects, and model families never used during training.

Do not mix edited versions of the same response across training and testing. That causes leakage and misleading accuracy.

## Evaluation metrics

`training_metrics.json` reports:

- accuracy
- precision for the AI class
- recall for the AI class
- F1 score
- ROC-AUC
- Brier score
- confusion matrix
- human false-positive rate
- AI false-negative rate
- per-class classification report

For educational use, the human false-positive rate is especially important. Do not choose a model based only on overall accuracy.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register a student or teacher |
| POST | `/api/auth/login` | Log in |
| GET | `/api/auth/me` | Current user |
| GET/POST | `/api/courses` | List or create courses |
| POST | `/api/courses/join` | Join using a course code |
| GET | `/api/courses/{id}` | Course details |
| GET/POST | `/api/courses/{id}/assignments` | List or create assignments |
| GET | `/api/assignments/{id}` | Assignment and submissions |
| POST | `/api/assignments/{id}/submissions` | Upload and analyze work |
| GET | `/api/submissions/{id}` | Full analysis report |
| POST | `/api/submissions/{id}/review` | Save a teacher decision |
| GET | `/api/dashboard` | Role-specific dashboard |
| GET | `/api/system/model-status` | Active detector status |

Interactive schemas are available at `/docs`.

## Run tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

The included test covers registration, course creation, enrollment, assignment creation, document upload, report retrieval, teacher review, and dashboard totals.

## Before production deployment

- Change `JWT_SECRET`.
- Use HTTPS.
- Restrict CORS origins.
- Configure PostgreSQL backups.
- Add database migrations.
- Encrypt or avoid storing extracted document text.
- Define upload and data-retention policies.
- Add malware scanning and MIME-type verification.
- Add rate limiting and audit logs.
- Obtain student consent for training data.
- Validate performance by language, subject, and student population.
- Never automate disciplinary action from the detector score.

## Documentation

- `docs/ARCHITECTURE.md` — system and data flow
- `docs/DATASET_GUIDE.md` — collecting and splitting training data
- `docs/DEMO_SCRIPT.md` — presentation workflow and viva questions
- `MODEL_CARD.md` — intended use, metrics, and limitations
- `BUILD_REPORT.md` — validation performed on this package

## License

MIT. Dataset licenses remain separate; review each source before redistribution or commercial use.
