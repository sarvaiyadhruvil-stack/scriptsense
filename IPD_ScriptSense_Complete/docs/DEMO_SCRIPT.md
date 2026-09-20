# Demonstration Script

## Five-minute presentation

### 1. Introduce the problem

“AI-writing detectors are often shown as one number, but that number can be misunderstood as proof. ScriptSense is an academic review platform that combines a screening signal with paragraph explanations, writing history, citation checks, and a teacher's final decision.”

### 2. Show the teacher workflow

Sign in:

```text
teacher@scriptsense.dev
Teacher@123
```

Open the dashboard and point out:

- courses
- assignments
- total submissions
- pending human reviews

Open the demo course and show the generated course code.

### 3. Show the student workflow

Sign out and sign in:

```text
student@scriptsense.dev
Student@123
```

Open an assignment and upload a PDF, DOCX, or TXT document containing at least 80 extractable words.

Explain the processing flow:

```text
Upload → text extraction → paragraph chunks → model signal
       → writing profile → citation checks → stored report
```

### 4. Explain the report

Show:

- overall AI-pattern likelihood
- low, uncertain, or high signal band
- model confidence
- paragraph heatmap
- expandable section explanations
- style consistency with previous submissions
- citation-structure warnings

Say clearly:

“The score is a screening signal. It does not prove misconduct or identify a specific provider.”

### 5. Return to the teacher

Open the same report as the teacher. Record a decision and comment. Explain that the review is stored independently from the detector result.

### 6. Show the machine-learning evidence

Open `backend/model_artifacts/training_metrics.json` after training. Present:

- confusion matrix
- ROC-AUC
- Brier score
- AI recall
- human false-positive rate

Emphasize that the threshold was selected on validation data, not on the final test set.

## Common viva questions

### Why did you use FastAPI?

The model and document-processing code are Python-based. FastAPI provides validation, dependency injection, asynchronous file upload support, and automatic OpenAPI documentation with a small amount of code.

### Why Logistic Regression instead of a transformer first?

A calibrated TF-IDF and stylometric baseline is fast on a CPU, easy to reproduce, easier to inspect, and suitable for proving the complete pipeline. A transformer is a later experiment, not a substitute for good data and evaluation.

### What is TF-IDF?

TF-IDF gives higher importance to words or character patterns that are useful in a document but not equally common everywhere. Word n-grams capture phrases, while character n-grams capture punctuation, formatting, and subword patterns.

### Why character n-grams?

They can represent punctuation, contractions, spelling patterns, affixes, and fragments without requiring a fixed vocabulary. They complement word-level features.

### Why calibrate probabilities?

A classifier score is not automatically a meaningful probability. Calibration maps raw decision scores to probabilities that better reflect observed frequencies on validation folds.

### Why group-aware splitting?

Responses to the same prompt or edited versions of the same passage are highly related. Keeping them across different splits would leak information and inflate the test result.

### Which metric matters most?

No single metric is sufficient. For this use case, the human false-positive rate is especially important because incorrectly flagging genuine work can harm students. ROC-AUC, F1, calibration, and subgroup results should also be examined.

### Can it detect ChatGPT versus Claude?

Not reliably enough to make that product claim. Model versions, prompts, editing, and domain changes make provider attribution unstable. ScriptSense reports broad pattern likelihood rather than vendor attribution.

### How is student progress calculated?

The backend extracts sixteen stylometric features and compares a new document with up to five earlier submissions. It reports consistency and the largest changes. This is descriptive evidence, not identity proof.

### What would you add next?

- Alembic migrations
- OCR for scanned PDFs
- audit logs and retention controls
- background job processing for large files
- stronger citation verification against source metadata
- subgroup evaluation dashboard
- transformer benchmark against the baseline
- draft/version-history integration
