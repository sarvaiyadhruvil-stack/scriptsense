# ScriptSense research paper (LaTeX)

A complete, compilable LaTeX project for the paper **"ScriptSense: A Two-Engine Academic
Integrity Platform for AI-Writing Origin Analysis and Source-Similarity Detection."**

## How to compile

### Overleaf (recommended)
1. Zip the whole `paper/` folder (or upload it).
2. New Project → Upload Project → choose the zip.
3. Set the **Main document** to `main.tex` and the **Compiler** to **pdfLaTeX** (Menu → Settings).
4. Click **Recompile**. The bibliography builds automatically (Overleaf runs BibTeX for you).

### Local (TeX Live / MiKTeX)
From inside `paper/`:
```bash
pdflatex main
bibtex main
pdflatex main
pdflatex main
```
(The 4-step sequence resolves citations and cross-references.)

## Layout
```
paper/
  main.tex            preamble, title/abstract/keywords, \input of sections, bibliography
  references.bib      all references (each checked against a primary source)
  sections/
    01_introduction.tex
    02_background.tex
    03_literature.tex
    04_proposed_system.tex
    05_architecture.tex
    06_methodology_detector.tex
    07_methodology_similarity.tex
    08_implementation.tex
    09_evaluation.tex
    10_outcomes_applications.tex
    11_limitations.tex
    12_future_conclusion.tex
  figures/            (TikZ diagrams are inline in the sections; this folder is for any
                       external images you add later)
```

## Before you submit — two things to edit
1. **Authors / affiliation.** In `main.tex`, replace the placeholder authors, email and
   affiliation (the `\author[...]{...}`, `\ead{...}` and `\affiliation[...]{...}` block) with
   your real team and institution.
2. **Pending results.** Section 9 now reports **measured** results for the 35% development model
   (read from `runs/deberta_multitask_35pct_s1_local/eval`), including the honest SemEval
   false-positive finding. The only remaining **red** `\pending{...}` cells are in the ablation
   table (`tab:res-ablation`) — the RoBERTa baseline, the source ablations and the full-data
   model, which have not been run yet. Fill those once the runs are done. Nothing in the paper is
   a fabricated result; `\pending` marks only experiments not yet performed.

The confusion-matrix / reliability figures in `figures/` are the real eval plots from the run;
keep that folder when you upload to Overleaf.

## Notes
- Document class: `elsarticle` (Elsevier) in single-column `preprint` mode — robust and
  available everywhere. To switch to a two-column Elsevier look, change `preprint` to `5p` in
  `main.tex` (you may then need `table*` for the widest tables, which are already marked).
- Citations are numbered IEEE-style via `\bibliographystyle{elsarticle-num}`.
- Every `\cite` key resolves to an entry in `references.bib`; every `\cref`/`\ref` resolves to a
  `\label`. The project was structurally linted before delivery.
