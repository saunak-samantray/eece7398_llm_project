# Presentation sources

The published pages live on claude.ai; these are the files they were built from,
kept here so they survive and so the next edit starts from the real source.

| folder | published as | what it is |
|---|---|---|
| `final-deck/` | Slides artifact | **16 slides, the 9 December final talk — the only deck with Part 2 results** |
| `short-deck/` | Slides artifact | 9 slides, the 12-minute progress-review talk. Superseded: its fourth section argues the conditions did not separate, which the full experiment contradicts |
| `full-deck/` | Slides artifact | 33 slides, every design decision, with schematics |
| `dataset-deck/` | Slides artifact | 30 slides, the dataset and the implementation, with real code |
| `plain-deck/` | Slides artifact | 47 slides, the plain-language explainer: no shortened words, one idea a page |
| `procedure-deck/` | Slides artifact | 23 slides, the procedure end to end — 17 numbered steps, each with the code behind it |
| `reference-page/` | HTML artifact | the whole dataset on one page, with its own copy of the images |

`procedure-deck/` is the slide form of `report/how-it-works-step-by-step.md`; the
two are meant to stay in step, so a change to one belongs in the other.

A deck is `project/deck.json` (the index and slide order), `project/deck.css`
(shared rules) and one `project/slides/<id>.html` per slide. Speaker notes are the
`<aside>` at the end of each slide file.

`reference-page/img/` holds the 14 SVGs the page uses, copied out of
`dataset-release/` and renamed. The full deck references the same images as
uploaded assets rather than files, so it has no `img/` folder of its own.
