# EECE 7398 final report

The IEEEtran conference document builds to 14 US Letter pages including the appendices and references. It has six figures, 20 tables and eight references. See [the audit notes](AUDIT-2026-12-15.md) for the evidence and limitations.

## Build from the checked-in inputs

From the repository root, use pdfLaTeX with IEEEtran, the standard Times and Courier fonts, cite, booktabs, hyperref and the packages listed at the top of `main.tex`.

```bash
python3 report/texcheck.py report/main.tex
mkdir -p output/pdf
(
  set -e
  cd report
  for pass in 1 2 3
  do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=../output/pdf -jobname=EECE7398-Final-Report main.tex
  done
)
```

For Overleaf, set `main.tex` as the root document. Include `numbers.tex`, `yield-table.tex`, `results-macros.tex`, `results-appendix.tex`, `part2-macros.tex`, `part2-tables.tex`, `disclosures.tex` and the six PDFs under `figures/`. No BibTeX pass is required. The legacy pilot-only `results-tables.tex` is unused.

## Regenerate from the experiment records

Run these commands from the repository root before rebuilding after a data or generator change. They need NumPy, SciPy and Matplotlib. No simulator or agent run is required.

```bash
python3 report/refresh.py
python3 report/results_tables.py
python3 report/part2_results.py
python3 report/make_figs.py
```

The release supplies the dataset macros and yield table. The pilot generator reads the pilot and its analysis CSVs. Its warning concerns the unused pilot-only tables. The main report uses the pilot macros and appendix plus the two completed passes and their companion diagnosis files.

| Report term | File under `dataset-build/stage5-eval/` | Scope |
|---|---|---|
| Pilot | `trial1-complete-2026-12-01.json` | 52 tasks across tiers, 156 runs |
| Run 1 | `trial2-complete-228-balanced.json` | 76 hard tasks, 228 runs |
| Run 2 | `trial2-rep-final2.json` | Same 76 hard tasks, 228 runs |

Use the frozen `trial2-hard-sample.json` list. The final release includes additional hard instances, so reseeding the sampler changes the task list. The generator verifies coverage and diagnosis verdicts before writing its tables. It also emits `part2-rows.csv` for the four results plots. The other two figures illustrate the procedures.

The two passes repeat the same tasks. Cross-pass comparisons score each task from zero to two for each condition, then compare 76 paired scores. The three Holm-adjusted values apply to the sign tests. The report's power scenario uses two-pass task wins. The separate power calculation in `full_analysis.py` uses pooled within-pass discordance and answers a different question.
