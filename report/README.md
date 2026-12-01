# The report

`main.tex` — IEEE conference format, same class as the proposal.

## State

Everything that does not depend on the held-out run is **written**: introduction, related
work, the whole of benchmark construction, the whole of evaluation design, and limitations.
Twelve `\PENDING{}` markers show exactly what is still missing; they render in red so none
can be forgotten in a late read-through.

The three places the data overturned the proposal are already written in, each as a
`Correction to the proposal` paragraph rather than a quiet edit:

- **sources** — only LOADBench of the four named sources delivered
- **budgets** — 20,000 tokens was wrong by 5x against the measured 23,116 minimum
- **split** — first drawn inverted, redrawn 30 November before any held-out run

## Numbers

Never typed. `refresh.py` regenerates `numbers.tex` from `dataset-release/dataset.json`, and
`main.tex` uses the macros. Run it before every compile:

```
python3 report/refresh.py
```

If the dataset changes, the report changes with it. The alternative — typing `84` in twelve
places — is the same class of error this project exists to catch.

## Not done

**This has never been compiled.** There is no LaTeX toolchain on the build machine. Compile
it on Overleaf or install one before trusting the formatting or the page count:

```
pdflatex main && pdflatex main
```

Expect to fix spacing and table widths on the first real compile.
