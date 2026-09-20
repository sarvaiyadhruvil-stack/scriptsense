# Dataset Guide

## Objective

Train a detector that recognizes patterns in the type of academic writing the application will actually receive. A large generic dataset can create a strong-looking test score while performing poorly on local student assignments.

## Recommended sources

### HC3 starter data

The included `prepare_hc3.py` script converts paired human and ChatGPT answers into the project CSV format. It is useful for proving the training pipeline and learning basic generated-text patterns.

HC3 repository: `https://huggingface.co/datasets/Hello-SimpleAI/HC3`

### Local academic data

Collect verified writing only with permission. Suitable sources include:

- your own assignments
- consenting classmates' de-identified assignments
- openly licensed essays and reports
- instructor-created human examples

Remove names, roll numbers, email addresses, phone numbers, institution IDs, and sensitive personal information.

### Matching AI data

Create AI responses to the same prompts and target lengths as the human examples. Include multiple model families, dates, generation settings, and levels of editing.

Suggested categories:

- raw generated response
- lightly edited grammar and wording
- heavily edited or paraphrased response
- mixed human and generated sections
- generated response with deliberate spelling or grammar mistakes

Do not label lightly edited output as fully verified human writing. Store the editing level.

## CSV schema

```csv
text,label,source,generator,genre,group_id,editing_level
```

| Column | Meaning |
|---|---|
| `text` | Passage with at least 80 words |
| `label` | `0` for verified human, `1` for AI-generated/assisted |
| `source` | Dataset or collection source |
| `generator` | `human`, `chatgpt`, `claude`, `gemini`, model ID, etc. |
| `genre` | essay, report, reflection, technical answer, research note, etc. |
| `group_id` | Prompt/author family kept together across splits |
| `editing_level` | none, raw, light, heavy, mixed |

Example:

```csv
text,label,source,generator,genre,group_id,editing_level
"A consented human essay of at least eighty words...",0,consented_student,human,essay,cloud_017,none
"A generated answer to the same assignment prompt...",1,generated,chatgpt,essay,cloud_017,raw
"A lightly revised generated answer to the same prompt...",1,generated,claude,essay,cloud_017,light
```

## Minimum and target sizes

Pipeline smoke test:

- at least 60 total passages
- at least 25 passages per class

Presentable first baseline:

- 3,000 human passages
- 3,000 AI passages
- at least 500 local academic passages per class

Stronger project:

- 5,000–10,000 total passages
- multiple disciplines and assignment genres
- multiple human authors
- multiple generator families
- an external test set collected independently

## Prevent leakage

The following items must remain in one split:

- all answers to the same assignment prompt
- raw and edited versions of the same generated response
- chunks from the same original document
- ideally, all documents by the same human author

Use `group_id` to enforce this. A random row split can let the model memorize topics or near-duplicate wording and produce misleading results.

## Suggested split design

- 70% training
- 15% validation
- 15% internal test
- separate external test from unseen prompts, writers, and generators

The included trainer tries a group-aware split first and falls back to a stratified row split only when the available group structure cannot create all three classes correctly. For final research, prepare enough groups so fallback is not needed.

## Quality checks

Before training:

- remove exact duplicates
- remove passages below 80 words
- verify every label manually or by provenance
- balance subject and length between classes
- inspect encoding and extraction artifacts
- track source licenses and consent
- keep a frozen external test set

After training, compare performance across:

- essay vs. technical report
- short vs. long passage
- raw vs. edited AI output
- native and additional-language English writers, where ethically collected
- seen vs. unseen generators
- seen vs. unseen prompts

## Dataset ethics

- Obtain informed consent for private student writing.
- De-identify data before it enters the training folder.
- Define who can access raw text.
- Set a deletion and retention policy.
- Do not publish or redistribute writing without permission.
- Document the license of every public dataset.
- Give students a route to challenge or contextualize a detector result.
