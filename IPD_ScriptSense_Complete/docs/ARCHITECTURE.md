# Architecture

## System overview

```mermaid
flowchart LR
    Browser[React + TypeScript] -->|JWT + REST| API[FastAPI]
    API --> DB[(SQLite / PostgreSQL)]
    API --> Files[Upload storage]
    API --> Extract[PDF / DOCX / TXT extraction]
    Extract --> Analyze[Detector engine]
    Analyze --> Artifact[Calibrated model artifact]
    Analyze --> Paragraphs[Paragraph scores]
    API --> Style[Writing profile comparison]
    API --> Citation[Citation structure rules]
    Teacher[Teacher review] --> API
```

## Backend layers

- `config.py`: environment variables and paths
- `database.py`: engine, session factory, declarative base
- `models.py`: relational data model
- `security.py`: password hashing and JWT creation/validation
- `ml.py`: extraction, chunking, features, inference, style comparison, citation warnings
- `main.py`: REST API, authorization, orchestration
- `seed.py`: repeatable demonstration data
- `training/train.py`: model fitting, calibration, threshold selection, and evaluation

## Data model

```mermaid
erDiagram
    USER ||--o{ COURSE : teaches
    USER ||--o{ ENROLLMENT : joins
    COURSE ||--o{ ENROLLMENT : contains
    COURSE ||--o{ ASSIGNMENT : contains
    ASSIGNMENT ||--o{ SUBMISSION : receives
    USER ||--o{ SUBMISSION : creates
    SUBMISSION ||--o{ PARAGRAPH : contains
    SUBMISSION ||--o| REVIEW : receives
    USER ||--o{ REVIEW : records
```

## Upload flow

1. The student uploads a PDF, DOCX, or TXT file.
2. The API verifies enrollment, extension, size, and extractable text length.
3. The original bytes are stored using a randomized server filename.
4. Text is normalized and divided into chunks of approximately 60–260 words.
5. Each chunk is scored by the loaded model or the clearly marked demo fallback.
6. A word-count-weighted document score is calculated.
7. Stylometric features are compared with up to five earlier submissions.
8. Citation-structure rules identify limited formatting warnings.
9. Submission, paragraph results, and warnings are saved in one transaction.
10. The teacher sees the report and records a separate human review.

## Authorization

- Students can access courses they joined and their own submissions.
- Teachers can access only courses they created and submissions in those courses.
- Administrators can access all resources.
- Passwords are stored with PBKDF2-HMAC-SHA256 and random salts.
- API requests use signed HS256 JWT access tokens.

## Development and production databases

The default configuration uses SQLite for a low-friction demonstration. Docker Compose switches the same SQLAlchemy models to PostgreSQL through `DATABASE_URL`.

For a serious deployment, add Alembic migrations rather than relying on `create_all`.
