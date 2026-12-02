# Presentation sources

The published pages live on claude.ai; these are the files they were built from,
kept here so they survive and so the next edit starts from the real source.

| folder | published as | what it is |
|---|---|---|
| `short-deck/` | Slides artifact | 9 slides, the 12-minute talk |
| `full-deck/` | Slides artifact | 33 slides, every design decision, with schematics |
| `reference-page/` | HTML artifact | the whole dataset on one page, with its own copy of the images |

A deck is `project/deck.json` (the index and slide order), `project/deck.css`
(shared rules) and one `project/slides/<id>.html` per slide. Speaker notes are the
`<aside>` at the end of each slide file.

`reference-page/img/` holds the 14 SVGs the page uses, copied out of
`dataset-release/` and renamed. The full deck references the same images as
uploaded assets rather than files, so it has no `img/` folder of its own.
