# ScriptSense: limitations and responsible use

## What the AI-writing report is
- It is a **probabilistic model signal** about text-origin patterns. It is not proof of authorship, of AI use or of misconduct, and it must never trigger a penalty automatically.
- It is **not designed to reproduce or match Turnitin** or any other commercial detector. Those systems' models, data, thresholds and corpora are proprietary. Scores are not comparable across tools.
- `ai_involvement_estimate` is always `null`. No validated definition of "percentage of the document written by AI" exists yet. `flagged_text_share` only describes which windows crossed the threshold.

## Known weaknesses
- **AI-paraphrased/refined and mixed-authorship text is much harder to detect** than raw AI output. Per-class recall is reported separately for these classes and is expected to be lower.
- **Human false positives are possible**, especially for short passages, formulaic or scientific prose, non-native English writing, heavily edited text and template-like genres. The deployed threshold is chosen to cap the false-positive rate *on validation human writing*. Real documents may differ from that data.
- **Training data covers limited domains and generators.** These are SemEval-2024 Task 8 (Wikipedia, WikiHow, Reddit, arXiv, PeerRead), RAID (news, books, abstracts, reviews, Reddit, recipes, Wikipedia, poetry) and TXD-22 (short Q&A answers, about 300 words). Generators released after these datasets, and genres outside them such as legal or clinical writing, are out of distribution.
- **The class labels follow dataset provenance.** In particular, `AI_PARAPHRASED_OR_REFINED` in RAID means DIPPER-paraphrased output, and in TXD-22 it means the "AI-generated and AI-refined" class. Other "humanizer" tools may behave differently.
- **English only.** Non-English input is not supported.
- **Too-short input** (below the configured eligible-word minimum) returns `insufficient_evidence` instead of a score.
- **Excluded material:** references and bibliography sections, headings, tables and formula-heavy blocks are skipped, and the skipped word counts are reported. This exclusion is heuristic.

## Similarity report
- Similarity is measured only against ScriptSense's own indexed corpus. Its scope and last-indexed date are shown with every report. There is **no internet-wide coverage**.
- A match shows overlapping text. It is not a finding of plagiarism: quotations, citations, common phrases and permitted reuse all produce matches.

## Data and privacy
- The original uploaded file is deleted right after text extraction. The extracted text and its reports are kept until the configured retention period (`DOCUMENT_RETENTION_DAYS`) ends, then purged.
- Documents are visible only to their owner and to admins.
