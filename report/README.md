# The report

`main.tex` — IEEE conference format (`\documentclass[conference]{IEEEtran}`), which is the
template the assignment requires.

## State

Complete. Every section is written, there are no `\PENDING{}` markers left, and every
number comes from a generator rather than from a keyboard.

Structure: introduction, related work, benchmark construction, evaluation design, results
(twelve subsections), discussion, limitations, disclosures, conclusion, team members and
division of work, and a code-and-data appendix. Six figures — two block diagrams of the
method and four of the result — and sixteen tables.

Estimated at roughly 14 pages of body text plus the appendix, against a target of 14–16.
**That estimate is from a word-and-float count, not a compile.** The real number comes out
of Overleaf.

## Vocabulary, because the file names are not a guide

The repository's result files grew in a different order than the experiments did, so the
paper fixes one vocabulary and states the mapping:

| the paper says | the file is | what it is |
|---|---|---|
| the pilot | `trial1-complete-2026-12-01.json` | 156 runs, 52 tasks across all tiers |
| run 1 | `trial2-complete-228-balanced.json` | 228 runs, the 76 hard pre-registered tasks |
| run 2 | `trial2-rep-final2.json` | 228 runs, the same 76 tasks, repeated |

Run 1 and run 2 are two passes of **one** pre-registered experiment under identical
settings, not two different experiments.

## Numbers

Never typed. Two generators, both run before every compile:

```bash
python3 report/refresh.py
```

```bash
python3 report/part2_results.py && python3 report/make_figs.py
```

`refresh.py` regenerates `numbers.tex` (the dataset: instance counts, categories, tiers)
from `dataset-release/dataset.json`. `part2_results.py` regenerates `part2-macros.tex`
(220 macros), `part2-tables.tex` (12 tables) and `part2-rows.csv` from the two 228-run
files. `make_figs.py` draws all six figures from that same CSV, so a figure cannot quietly
disagree with a table.

`results_tables.py` still generates `results-macros.tex` and `results-appendix.tex` from the
pilot. The pilot appears in the paper only as the first negative result — it saturated and
could not rank the conditions — so `results-tables.tex` is no longer `\input`.

### One statistical point worth keeping in mind

Do not pool the two passes as 152 independent McNemar pairs. The same task is measured in
both passes and the two measurements are correlated, so pooling that way counts every task
twice and overstates significance — it turns A vs C from p = 0.0414 into p = 0.0037.
`part2_results.py` scores each task 0, 1 or 2 by how many of its two passes a condition
solved and compares those score vectors over 76 tasks instead. Its output reproduces
`dataset-build/stage5-eval/full_analysis.py` exactly, by a separate code path.

## Checking it without a LaTeX toolchain

There is no TeX on the build machine. Before handing the source to Overleaf:

```bash
python3 report/texcheck.py report/main.tex
```

It is not a compiler. It checks for missing `\input` files, macros used but never defined
(an undefined results macro renders as nothing at all, which is easy to miss), unmatched
`\begin`/`\end`, dangling `\ref` and `\cite`, missing figure files, and tabular rows whose
cell count disagrees with the column spec. That last check found a real break in the
paired-comparison table.

## Not done

**This has never been compiled.** Compile on Overleaf — upload `main.tex` together with
`numbers.tex`, `results-macros.tex`, `part2-macros.tex`, `part2-tables.tex`,
`results-appendix.tex`, `disclosures.tex` and the whole `figures/` directory:

```bash
pdflatex main && pdflatex main
```

Expect to adjust float placement and one or two table widths on the first real compile. The
two widest tables (`tab:paired`, eleven columns, and `tab:headline`) are the likeliest to
need `\footnotesize` or a trimmed column.
