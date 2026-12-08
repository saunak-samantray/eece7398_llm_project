# Final presentation deck — 9 December 2026

Sixteen slides, written for a 16-minute talk with 4 minutes of questions, against the
course's scoring rubric (Methods 25, Results 25–30, Q&A 20, slides 15–20, problem 10).

Every number on these slides comes from the committed analysis of the **pre-registered**
sample — `dataset-build/stage5-eval/trial2-complete-228.json` and `analysis-228/` — not
from the 246-run file that includes the six easy-tier tasks added on 6 December. Where a
number comes from the larger file it says so on the slide.

## The two figures are generated, not drawn

```bash
python3 make_figures.py
```

reads `analysis-228/rates.csv` and `trial2-complete-228.json` and rewrites
`project/slides/_fig-rates.svg` and `_fig-circuits.svg`. The SVGs are then embedded
inline in `headline.html` and `bcnull.html`. Re-run it after any re-analysis so a slide
cannot drift away from the numbers behind it.

## Claims that are deliberately *not* made

- No B-versus-C effect. p = 0.6875, interval through zero, per-circuit direction split.
- No "zero reversals" claim. There are five, and all five losing runs hit the 900 s wall.
- No diagnosis or localization figures. Those cover five circuits of ten until Pratosh and
  Jingshu run `diagnosis.py score` against their own run roots.

## Structure

`project/deck.json` is the slide order, `project/deck.css` the shared rules (a copy of the
short deck's, plus a block of additions at the end), and `project/slides/<id>.html` one file
per slide. Speaker notes are the `<aside>` at the end of each slide, timed to sum to 16
minutes.
