# Specification: the plain-language deck

A deck that explains the whole project to someone who knows nothing about it, in order,
with nothing assumed.

## Who it is for

Someone intelligent who has not done analog circuit design and is not comfortable with
abbreviations. They should be able to read it start to finish and afterwards explain the
project to someone else.

## Hard rules

1. **No abbreviations anywhere in the prose.** Write "operational amplifier", not "op-amp".
   "Decibels", not "dB". "Proportional to absolute temperature" is itself too jargon-heavy —
   say "a current that rises as the chip gets hotter".
   The only exceptions are things that are names rather than shortenings: `ngspice` is the
   name of a program, `SKY130` is the name of a manufacturing process. Say what each one is
   the first time it appears, then use it.

2. **One idea per page.** If a page needs two paragraphs of explanation it is two pages.

3. **Nothing is assumed.** Before the first circuit appears, the reader must already know
   what a netlist is, what a transistor is doing in these circuits, and what "passing a
   specification" means.

4. **Every number is real.** Taken from the dataset, not estimated. If a figure is not to
   hand, leave it out rather than guess.

5. **Plain sentences.** Short. No em-dash asides, no "not X but Y", no rhetorical questions.

## Structure

### Part one — before any circuit (5 pages)
- Cover
- The question we are trying to answer, in three sentences
- What a circuit is, as a file: show a two-line netlist and label every part of it
- What a specification is: the circuit must do these things, measured as numbers
- What a simulator does: `ngspice` reads the file and predicts what the circuit would do

### Part two — the ten circuits (20 pages, two each)
For each circuit, in this order: the three amplifiers in development, then the held-back
ones, then the filters, then the two reference circuits.

Page one of each pair:
- The picture
- What it does, in two or three sentences
- **Where you would find one** — a real product or situation. This is the part that makes
  it memorable and it must be concrete.
- What it is judged on, in words not symbols

Page two of each pair:
- The netlist, in full where it fits (up to 22 lines in one column, else two columns)
- Three or four labels pointing at what the lines mean

### Part three — breaking the circuits (6 pages)
- Why we break working circuits on purpose
- Damage type one: remove a part, or change a part into a different kind of part
- Damage type two: change a number
- Damage type three: move a wire
- Two kinds of damage at once
- How we undo the damage, and why being able to undo it is the whole point

### Part four — when a broken circuit counts (3 pages)
- The four questions every broken circuit has to pass
- What we threw away and why — with the real counts
- What "still passes everything" told us, which we only understood later

### Part five — splitting the set (3 pages)
- Practice problems and exam problems
- Which circuits went where
- The trap: one circuit contains another, so they must stay on the same side

### Part six — the procedure, start to finish (7 pages)
- The whole thing as a numbered list, one line per step
- Step: choose circuits that work
- Step: prove they work at nine different conditions
- Step: break them
- Step: build a sealed folder for the assistant
- Step: let it work
- Step: mark it, away from the assistant
- Where `ngspice` runs in all of this, and how many times

### Part seven — what happened (3 pages)
- The three conditions we compared
- What we found
- What it means, and what we would do next

### Part eight
- Where the circuits came from (sources and licences)

## Style of the pictures

Reuse the schematics already published as artifact assets. They are drawn from the
netlists and checked against them. Put each on a white plate, because they have a white
background baked in and the deck is otherwise light grey.

## What this deck is not

It is not the twelve-minute talk, and it is not the technical deck. It does not need to
defend the result or pre-empt an examiner. It needs to make someone understand.
