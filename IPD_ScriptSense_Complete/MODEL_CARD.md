# ScriptSense Detector Model Card

## Model purpose

The detector is designed to produce a review signal for English academic passages. It is one component of a larger teacher workflow and is not an authorship-verification system.

## Intended uses

- Prioritize documents for manual review
- Show paragraph-level variation in writing patterns
- Support comparison with a student's earlier verified work
- Demonstrate a reproducible machine-learning pipeline in an academic project

## Out-of-scope uses

- Proving that a student committed misconduct
- Estimating a literal percentage of text written by AI
- Identifying a particular provider such as ChatGPT, Claude, or Gemini
- Automatically reducing marks, blocking a submission, or starting discipline
- High-stakes use without local validation and human review
- Reliable analysis of scanned PDFs before OCR
- Languages that were not represented in training and testing

## Architecture

The training pipeline combines three feature branches:

1. Word TF-IDF features using unigrams and bigrams
2. Character TF-IDF features using three- to five-character word-boundary n-grams
3. Sixteen stylometric features covering sentence variation, vocabulary, punctuation, transitions, personal voice, contractions, passive-voice proxy, formatting, numbers, and phrase repetition

The combined representation is classified with class-balanced logistic regression. Output probabilities are calibrated using sigmoid calibration.

## Data requirements

The project does not ship a production-quality pretrained artifact because no representative, consented project dataset was supplied. A real deployment must train on:

- verified human academic writing
- AI responses to matching prompts
- multiple subjects and genres
- multiple model families and generation settings
- raw and edited AI-assisted samples
- writers representative of the intended student population

All related responses from one author or prompt family must stay in the same split.

## Evaluation

The training command creates a held-out report containing:

- accuracy
- AI precision, recall, and F1
- ROC-AUC
- Brier score
- human false-positive rate
- AI false-negative rate
- confusion matrix
- per-class report

The decision threshold is selected on validation data while attempting to keep the human false-positive rate below a configurable maximum. Test data is not used to choose the threshold.

## Interpretation

The application uses three presentation bands:

- Low signal
- Uncertain signal
- High signal

The trained artifact stores its low and high thresholds. Scores between the thresholds are intentionally shown as uncertain.

Confidence is also reduced for short documents and probabilities near the middle of the range. This confidence label is a product heuristic, not a formal statistical confidence interval.

## Known limitations

- Detection quality can fall on unseen generators, domains, editing styles, and languages.
- Human editing and paraphrasing can change the score substantially.
- Formulaic human academic writing may resemble generated prose.
- Writers using English as an additional language may be affected differently.
- A document-level average can hide mixed authorship; paragraph scores help but do not solve attribution.
- Explanations identify broad text patterns, not causal proof of how the classifier reached every decision.
- Writing-profile comparison can be distorted when earlier work is not verified or when the assignment genre changes.

## Human oversight

A teacher should examine:

- drafts and revision history
- citations and source notes
- consistency with previous verified work
- the student's ability to explain the submission
- assignment conditions and accessibility needs
- whether the model was validated on comparable work

The detector score alone is insufficient evidence for disciplinary action.
