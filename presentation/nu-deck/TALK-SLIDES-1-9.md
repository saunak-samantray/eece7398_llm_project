# Talk script, slides 1 to 9

Built from the speaker notes in `circuit-debugging-final(2).pptx`, trimmed to fit.

## The problem with the current notes

| slide | notes as written | this script |
|---|---|---|
| 1 Title | 18 s | 15 s |
| 2 Outline | 72 s | 60 s |
| 3 Part 1 divider | 3 s | 2 s |
| 4 How would you fix it | 76 s | 59 s |
| 5 The filter | 119 s | 59 s |
| 6 Four kinds of fault | 121 s | 64 s |
| 7 A quarter broke nothing | 78 s | 59 s |
| 8 Three ways we break it | 124 s | 64 s |
| 9 Ten circuits, two labels | 155 s | 62 s |
| **total** | **12.8 min** | **7.4 min** |

Measured at 150 words a minute, which is an unhurried speaking pace. If you run faster
than that, you gain time; do not plan on it.

Twelve minutes and forty-eight seconds of slides 1 to 9 leaves three minutes for the
experiment and every result, in a sixteen-minute slot. Seven minutes here leaves nine.

Everything below is written to be said out loud. Say the **bold** sentences whatever
happens; they carry the argument. The indented "if you are behind" notes mark what to
drop first.

---

## Slide 1 — Title (20 s)

> We built a benchmark of broken analog circuits, and then we used it to ask one
> question. **When an AI agent is trying to fix a circuit, how much does it help to
> let it run a simulator?**

Then move. Do not read the authors.

---

## Slide 2 — What we built, what we asked, what we found (50 s)

> Three parts.
>
> **First, the benchmark.** Ten analog circuits. Before we touched any of them we
> checked every one against its full specification at nine combinations of supply
> voltage and temperature. Only then did we inject faults — 780 of them, every one
> reversible.
>
> **Second, the experiment.** We take 76 of those broken circuits and hand each one to
> the same repair agent three times over. Once with no simulator. Once with a
> simulator that returns raw numbers. Once with a simulator that returns a pass or a
> fail. Same tasks, same agent, same budgets. **The only thing that changes is what
> comes back.**
>
> **Third, the result, and I will give it away now** so the rest of the talk is
> evidence rather than suspense. **Being able to measure is worth about twelve points
> of repair rate. Changing the format of what it prints back is worth nothing we can
> detect.**

> *If you are behind:* cut "every one reversible" and the word "nine".

---

## Slide 3 — Part 1 divider (5 s)

> Part one. What we built.

---

## Slide 4 — How would you fix a broken circuit? (40 s)

Walk the arrows. Do not read the boxes — the room reads faster than you talk.

> This is what a person does when they are handed one of these files, and **it is a
> loop, not a list.** Find out what it was supposed to do. Read the file and work out
> what circuit it actually describes. Run it, and see which requirement it misses.
> Guess which single part would cause that. Check the things a healthy design always
> obeys. Change that part, and run it again.
>
> And if it still fails, you go back to the guess — not to the start. You have just
> measured it. What you are short of is a better theory, not another measurement.
>
> **Now look at the two red boxes. Three and six — the two places where you run the
> circuit. Those are the only two steps in the whole loop that need a simulator, and
> they are exactly the two that condition A takes away.**

The red caption is not on this slide any more, so that last sentence is the only place
the audience learns what the red means. It is not optional.

> *If you are behind:* cut the loop-back paragraph. Keep the red-box paragraph.

---

## Slide 5 — The circuit we will break (70 s)

Do not rush this one. Every slide after it is this same picture with one thing in red.

> Start with the job. **A filter decides which frequencies get through.** This one lets
> everything below one megahertz pass unchanged, and kills everything above it. Think
> of the bass control on a stereo, but sharp.
>
> Left to right. The signal comes in on the left, through two resistors in a row.
> Between them and after them, two capacitors. **A capacitor passes fast signals and
> blocks slow ones, so the capacitor hanging down to ground is a drain** — fast wiggles
> leak away through it and never reach the output. That is the filtering. That is all
> it is.
>
> The triangle is an amplifier. For today it is a sealed box that copies its input to
> its output. Inside there are eight transistors; we never open it.
>
> And then the whole thing happens twice, two stages back to back, which is what makes
> the cut sharp instead of gentle.

> *If you are behind:* cut the stereo line and the sealed-box sentence.

---

## Slide 6 — Four kinds of fault, on that same circuit (60 s)

Plain English first, then **one** number. Not three.

> **Top left, parameter.** Nothing moves. Every wire is where it was, every part is
> still there. One number changed — a ten kilohm resistor is now two and a half. The
> filter still works and still looks healthy, but the corner has moved to eleven fifty
> kilohertz and the specification says it must be under ten fifty. **These are the
> hardest to spot, because nothing is visibly wrong.**
>
> **Top right, structural.** A part is gone. We deleted a capacitor. Rejection drops
> from fifty-six decibels to twenty-seven.
>
> **Bottom left, connectivity.** Every part present, every value right, one wire on the
> wrong pin — the amplifier's two inputs are swapped. It used to push back against its
> own output; now it pushes the same way, so it runs away and sticks. The signal is
> simply gone.
>
> **Bottom right, combined.** Two or three at once. Nasty for one specific reason:
> **an agent that finds one of them and fixes it still fails.**

> *If you are behind:* drop every number except "fifty-six to twenty-seven".

---

## Slide 7 — A quarter of our edits broke nothing at all (55 s)

This is the slide that makes it a benchmark. Say it slowly.

> On the left, we went inside the amplifier and shrank one of its input transistors to
> **five percent** of its design width. A twentyfold change. It looks violent. Measure
> the filter afterwards and **all three specifications still pass. The circuit does not
> care.**
>
> On the right, we changed one resistor from ten kilohm to two and a half. One number,
> one line. The corner moves out of band and the specification fails.
>
> **So a fault here is not "an edit".** It is three things at once: the line changes
> and reverses exactly, the netlist still simulates, and at least one specification
> that used to pass now fails. **The only way to tell those two pictures apart is to
> simulate and measure.**
>
> That is also why this is a benchmark and not a pile of mutated files. **A quarter of
> everything we generated was thrown away for being harmless.**

> *If you are behind:* cut the three-things list. Keep the two pictures and the last line.

---

## Slide 8 — The three ways we break a circuit (55 s)

> **Seven rules we wrote** go after the part an engineer would suspect first — the
> input pair, the output device, the diode-connected load. Each rule finds its target
> by the part it plays in the circuit, not by its name, **so the same seven rules work
> on a circuit they have never seen.**
>
> **The middle card is the bulk of it, and it is the one people miss. For most of these
> we do not sample. We enumerate.** Every pair of ports on every subcircuit call. Every
> transistor that could be wrongly diode-connected. Every rail a terminal could land
> on. A smaller number were drawn at random, from a fixed seed, so the whole thing
> reproduces exactly.
>
> **The third is built to resist being read.** Twenty-nine of those eighty-five are
> chains where every part on its own passes every requirement, and they only fail
> together. **You cannot localise one of those by reading the netlist, because no
> single line looks wrong.**

> *If you are behind:* cut the three "every..." examples down to one.

---

## Slide 9 — Ten circuits, 780 faults, two labels each (65 s)

> Ten circuits: five op-amps, a bandgap reference, a bias generator, two active filters
> and a fan controller. **Six come from public benchmark sets. We wrote the other
> four.**
>
> **The box on the left is the thing I would defend hardest. We verify the healthy
> circuit against its full specification at all nine corners first, and only then
> inject.** That is what lets us say a failure was caused by the fault, rather than
> inherited from a design that never really worked.
>
> Every fault then carries two labels. **What was changed** — five hundred and eight
> connectivity, a hundred and sixteen structural, eighty-seven parameter, sixty-nine
> combined. And **how many specifications come out failing** — one, two, three, four or
> more. That rule is seven lines of code. **Nothing is labelled by hand.**
>
> The experiment runs on the single-symptom group, because **exactly one specification
> out of range means the same thing on every circuit in the set.**

> *If you are behind:* cut the circuit list to "five op-amps and five others".

---

## Four things moved to Q&A

Have these ready. Do not say them unprompted.

**"Why did you stop calling them easy, medium and hard?"**
Those names claimed that fewer symptoms make a task harder to diagnose, and we only
tested it once. On `lb_opamp_43_9` the agent solved 10 of 18 four-or-more tasks against
18 of 27 single-symptom ones — which points the wrong way. Fisher exact gives p = 0.54,
so it does not show the names were backwards either. It shows we never earned them. So
we report the count, which is what we actually measured.

**"How do you know you drew the filter right?"**
It is a fourth-order Butterworth, a named textbook shape. The design equations predict
56 dB of rejection at five megahertz; the simulator measures 55.7 to 56.1 across every
corner.

**"Isn't enumeration just going to flood you with one kind of fault?"**
Where the space is bigger than the budget there is a cap, and the cap is spread evenly
across kinds rather than taking the first N.

**"Where do the four circuits you wrote come from?"**
The two filters each wrap a LOADBench op-amp as a sealed block. The bandgap started from
the Sizing Suite topology, which we had to correct before it would pass at every corner.
