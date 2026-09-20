# Build and Validation Report

Package: ScriptSense / IPD complete rebuild  
Version: 2.0.0

## Completed

- Full FastAPI backend
- Full React/TypeScript frontend
- Student, teacher, and administrator roles
- JWT authentication and secure password hashing
- Courses, enrollment, assignments, submissions, and reviews
- PDF, DOCX, and TXT extraction
- Paragraph-level screening and explanations
- Writing-style comparison across prior submissions
- Citation-structure warnings
- Seeded demonstration data
- Calibrated training and evaluation pipeline
- SQLite local mode and PostgreSQL Docker mode
- Documentation, setup scripts, tests, and Docker files

## Validation performed

- Python source compiled successfully with `compileall`.
- The end-to-end backend test passed.
- The API flow was exercised from account creation through teacher review.
- A real Uvicorn process returned healthy `/api/health` and model-status responses.
- The seed workflow created both role accounts, a course, assignments, and submissions.
- The training command was smoke-tested with a synthetic balanced dataset.
- The generated artifact was loaded by the runtime inference engine.
- React TypeScript/TSX source passed syntax transpilation and a strict validation pass with temporary declarations.
- The archive was checked after packaging.

## Important interpretation

The synthetic training smoke test validates code plumbing only. Its metric values are not evidence of real-world detector quality. No synthetic artifact is included in the final package.

The application therefore launches in visibly labeled demo mode until the owner trains a model on a representative dataset. This avoids shipping fake weights or presenting invented accuracy.

## Frontend package note

`node_modules` is intentionally excluded. Run `npm install` using the public npm registry before starting or building the frontend.
