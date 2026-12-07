# Data card: ScriptSense AI-writing detector dataset (build of 2026-10-25)

Every number below is copied from the generated manifests in `data/manifests/`. Merged table SHA-256 prefix: `785eba4cd1dfbeb0`. Split manifest `splits.csv.gz` prefix: `f61fe085255bf5cc`.

## Sources

| Source | Version / hash | License note | Raw rows used |
|---|---|---|---:|
| SemEval-2024 Task 8, Subtask A monolingual | Zenodo 11002158, zip MD5 `a126d336…` | **Not stated in the Zenodo record.** The owner confirmed research use on 2026-10-25. Do not redistribute. | 159,029 (train 119,757 / dev 5,000 / gold test 34,272) |
| RAID train.csv | HF `liamdugan/raid`, SHA-256 `52f04cee…` | MIT per the dataset card. Generations derive from third-party texts. | 131,871 sampled from 5,615,820 |
| TXD-22 | Mendeley v1, DOI 10.17632/prcjcggtjf.1, SHA-256 `232c260f…` | CC BY 4.0. Attribution: Iqbal & Kashem. | 66,000 |
| ScriptSense academic matched set | — | — | **0. Not collected.** It needs consented human writing, and none exists. |

The SemEval Subtask C mixed-boundary benchmark is downloaded (inside the zip) but **not ingested yet**.

## Label mapping
The mapping lives in `ml/scriptsense_ml/data/label_mapping.py` and is unit-tested.
- SemEval: 0 → `HUMAN_ONLY`, 1 → `AI_GENERATED`.
- RAID:
  - `attack=none`: human → `HUMAN_ONLY`; AI → `AI_GENERATED`.
  - `paraphrase` (DIPPER): AI → `AI_PARAPHRASED_OR_REFINED`. Human rows of this type are excluded from the sample.
  - Character/format perturbations (homoglyph, whitespace, number, zero-width, upper/lower, article deletion, misspelling, alternative spelling, insert paragraphs) keep their origin label. They are never labelled "humanized".
  - `synonym`: 4-way label is **UNKNOWN** and only the binary head trains on it.
- TXD-22: the 17 AI systems → `AI_GENERATED`; "Human written" → `HUMAN_ONLY`; "AI-generated and AI-refined" → `AI_PARAPHRASED_OR_REFINED`; the three human-involving mixed classes → `MIXED_OR_AI_ASSISTED`. The original label is kept in `source_label`.

## Processing pipeline (actual counts)
| Step | Rows removed |
|---|---:|
| Degenerate repetition loops (unique-trigram ratio < 0.3) | 5,741 (RAID 5,458, SemEval 283; only 9 were human rows) |
| Exact duplicate model text, same labels (collapsed) | 7,130 (includes 5,076 duplicates inside the SemEval official test set) |
| Exact duplicate model text, conflicting labels (all copies dropped) | 14 |
| Cross-source near-duplicates (MinHash Jaccard ≥ 0.8), same labels | 2 |
| Components pinned to two different evaluation splits | 37 |

- 356,900 rows before processing → **343,976 rows** after.
- 343 publisher-pinned training rows were moved *into* an evaluation split because they share lineage or near-duplicate groups with evaluation rows. Details are in `split_moves_and_conflicts.csv.gz`.
- Leakage audit: 0 group keys, 0 exact-text hashes and 0 normalized-text hashes span more than one split. The training script re-checks this and refuses to run on failure.

## Final splits (four-way class counts)
| Source / split | HUMAN_ONLY | AI_GENERATED | AI_PARA/REFINED | MIXED/ASSISTED | UNKNOWN (binary only) |
|---|---:|---:|---:|---:|---:|
| semeval_a / train | 63,165 | 56,145 | 0 | 0 | 0 |
| raid / train | 11,256 | 66,952 | 24,207 | 0 | 2,351 |
| txd22 / train | 2,386 | 40,521 | 2,385 | 7,146 | 0 |
| **train total: 276,514** | 76,807 | 163,618 | 26,592 | 7,146 | 2,351 |
| semeval_a / validation | 2,460 | 2,500 | 0 | 0 | 0 |
| raid / validation | 664 | 2,319 | 1,012 | 0 | 95 |
| txd22 / validation | 316 | 5,377 | 318 | 944 | 0 |
| semeval_a / test (official) | 11,196 | 17,979 | 0 | 0 | 0 |
| txd22 / test (prompt-grouped) | 295 | 5,082 | 297 | 885 | 0 |
| raid / challenge | 1,341 | 10,031 | 3,967 | 0 | 384 |

The planned 284,557 training rows were a pre-dedup target. The actual figure is **276,514**.

## Deviations from the CLAUDE.md plan and known gaps
- **RAID human rows** (11,256 in train) were added to the 100k AI budget. Without them, RAID domains such as recipes and poetry would appear only as AI text, and the model could learn "domain ⇒ AI". RAID has only 13,371 clean human documents, so the 25k human target could not be met.
- **RAID validation pool** (5% of lineages) was added so that early stopping, calibration and thresholds see RAID domains.
- **The RAID challenge pool has 15,723 rows, not 20,000**, because there were not enough clean human rows in challenge lineages. It holds out 10% of lineages, and *all* `cohere`/`cohere-chat` generations appear only there (unseen-generator evaluation).
- **`MIXED_OR_AI_ASSISTED` comes from TXD-22 alone**: 7,146 train rows and 885 test rows, all short Q&A answers. Mixed-authorship results will not generalize beyond that format.
- **Human writing is scarce in TXD-22's held-out data** (295 test rows), so a 1% false-positive operating point cannot be estimated reliably on that set.
- TXD-22 has no domain column. Its 30 academic domains are not recoverable from the CSV.
- TXD-22 uses mixed encodings: 43,583 UTF-8 lines and 26,714 Windows-1252 lines. Each line was decoded per line, and no line needed a lossy fallback.
