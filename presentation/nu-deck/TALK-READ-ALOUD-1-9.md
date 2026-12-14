# Read this out — slides 1 to 9

About seven and a half minutes.

Every paragraph is one breath. The blank line between paragraphs is a pause — take it,
it is what stops a read script sounding read. Nothing here needs editing; the numbers
are written the way you say them.

---

## SLIDE 1 — Title. About 15 seconds.

We built a benchmark of broken analog circuits, and then we used it to ask one question.

When an AI agent is trying to fix a circuit, how much does it help to let it run a simulator?

---

## SLIDE 2 — What we built, what we asked, what we found. About 60 seconds.

Three parts.

First, the benchmark. Ten analog circuits. Before we touched any of them we checked every
one against its full specification at nine combinations of supply voltage and temperature.
Only then did we inject faults. Seven hundred and eighty of them, and every one is
reversible.

Second, the experiment. We take seventy-six of those broken circuits, and we hand each one
to the same repair agent three times over. Once with no simulator. Once with a simulator
that returns raw numbers. Once with a simulator that returns a pass or a fail.

Same tasks, same agent, same budgets. The only thing that changes is what comes back.

Third, the result. And I will give it away now, so that the rest of the talk is evidence
rather than suspense.

Being able to measure is worth about twelve points of repair rate. Changing the format of
what it prints back is worth nothing we can detect.

---

## SLIDE 3 — Part one. About 2 seconds.

Part one. What we built.

---

## SLIDE 4 — How would you fix a broken circuit? About 60 seconds.

This is what a person does when they are handed one of these files. And it is a loop, not
a list.

Find out what the circuit was supposed to do. Read the file, and work out what circuit it
actually describes. Run it, and see which requirement it misses. Guess which single part
would cause that. Check the things a healthy design always obeys. Then change that one
part, and run it again.

And if it still fails, you do not go back to the start. You go back to the guess. You have
just measured it, so what you are short of is a better theory, not another measurement.

Now look at the two red boxes. Step three and step six. The two places where you run the
circuit.

Those are the only two steps in the whole loop that need a simulator. And they are exactly
the two that condition A takes away.

---

## SLIDE 5 — The circuit we will break. About 60 seconds.

Start with the job. A filter decides which frequencies get through. This one lets
everything below one megahertz pass unchanged, and kills everything above it. Think of the
bass control on a stereo, but sharp.

Now left to right. The signal comes in on the left, and goes through two resistors in a
row. Between them and after them, two capacitors.

A capacitor passes fast signals and blocks slow ones. So the capacitor hanging down to
ground is a drain. Fast wiggles leak away through it, and never reach the output. That is
the filtering. That is all it is.

The triangle is an amplifier. For today it is a sealed box that copies its input to its
output. Inside there are eight transistors, and we never open it.

And then the whole thing happens twice. Two stages, back to back. That is what makes the
cut sharp instead of gentle.

---

## SLIDE 6 — Four kinds of fault, on that same circuit. About 65 seconds.

Top left. Parameter. Nothing moves. Every wire is where it was, and every part is still
there. One number changed. A ten kilohm resistor is now two and a half.

The filter still works, and still looks completely healthy. But the corner it cuts at has
moved to eleven fifty kilohertz, and the specification says it has to be under ten fifty.
These are the hardest to spot, because nothing is visibly wrong.

Top right. Structural. A part is gone. We deleted one capacitor. The rejection drops from
fifty-six decibels to twenty-seven.

Bottom left. Connectivity. Every part is present, every value is right, and one wire is on
the wrong pin. The amplifier's two inputs are swapped. It used to push back against its own
output. Now it pushes the same way, so it runs away and sticks, and the signal is simply
gone.

Bottom right. Combined. Two or three of those at once. And these are nasty for one specific
reason. An agent that finds one of them, and fixes it, still fails.

---

## SLIDE 7 — A quarter of our edits broke nothing at all. About 60 seconds.

On the left, we went inside the amplifier, and we shrank one of its input transistors to
five percent of its design width. That is a twentyfold change on a part. It looks violent.

Measure the filter afterwards, and all three specifications still pass. The circuit does
not care.

On the right, we changed one resistor from ten kilohm to two and a half. One number, on one
line. The corner moves out of band, and the specification fails.

So a fault, in this benchmark, is not an edit. It is three things at once. The line changes
and reverses exactly. The netlist still simulates. And at least one specification that used
to pass now fails.

The only way to tell those two pictures apart is to simulate and measure.

That is also why this is a benchmark, and not a pile of mutated files. A quarter of
everything we generated was thrown away for being harmless.

---

## SLIDE 8 — The three ways we break a circuit. About 65 seconds.

Seven rules we wrote go after the part an engineer would suspect first. The input pair, the
output device, the diode-connected load.

Each rule finds its target by the part it plays in the circuit, not by its name. So the same
seven rules work on a circuit they have never seen.

The middle card is the bulk of the dataset, and it is the one people miss. For most of these
we do not sample. We enumerate.

Every pair of ports on every subcircuit call. Every transistor that could be wrongly
diode-connected. Every rail a terminal could land on. A smaller number were drawn at random
instead, from a fixed seed, so the whole thing reproduces exactly.

The third is built to resist being read. Twenty-nine of those eighty-five are chains, where
every part on its own passes every requirement, and they only fail together.

You cannot localise one of those by reading the netlist, because no single line looks wrong.

---

## SLIDE 9 — Ten circuits, 780 faults, two labels each. About 60 seconds.

Ten circuits. Five op-amps, a bandgap reference, a bias generator, two active filters and a
fan controller. Six of them come from public benchmark sets. We wrote the other four.

The box on the left is the thing I would defend hardest. We verify the healthy circuit
against its full specification at all nine corners first, and only then do we inject.

That is what lets us say a failure was caused by the fault, rather than inherited from a
design that never really worked.

Every fault then carries two labels. The first is what was changed. Five hundred and eight
connectivity, a hundred and sixteen structural, eighty-seven parameter, sixty-nine combined.

The second is how many specifications come out failing. One, two, three, four or more. That
rule is seven lines of code, and nothing is labelled by hand.

The experiment runs on the single-symptom group, because exactly one specification out of
range means the same thing on every circuit in the set.

---
---

# Do not read this part

## If you are running behind

| slide | drop this first |
|---|---|
| 2 | "and every one is reversible" |
| 4 | the whole paragraph beginning "And if it still fails" |
| 5 | the stereo line, and the sealed-box paragraph |
| 6 | every number except "fifty-six to twenty-seven" |
| 7 | the three-things list |
| 8 | two of the three "every ..." examples |
| 9 | the list of circuits, say "five op-amps and five others" |

## Four answers to have ready

**Why did you stop calling them easy, medium and hard?**

Those names claimed that fewer symptoms make a task harder to diagnose, and we only tested
that once. On one op-amp the agent solved ten of eighteen four-or-more tasks, against
eighteen of twenty-seven single-symptom ones, which points the wrong way. Fisher exact gives
p equals nought point five four, so it does not show the names were backwards either. It
shows we never earned them. So we report the count, which is what we actually measured.

**How do you know you drew the filter right?**

It is a fourth-order Butterworth, which is a named textbook shape. The design equations
predict fifty-six decibels of rejection at five megahertz, and the simulator measures
fifty-five point seven to fifty-six point one across every corner.

**Doesn't enumeration flood you with one kind of fault?**

Where the space is bigger than the budget there is a cap, and the cap is spread evenly
across kinds rather than taking the first N.

**Where did the four circuits you wrote come from?**

The two filters each wrap a LOADBench op-amp as a sealed block. The bandgap started from the
Sizing Suite topology, which we had to correct before it would pass at every corner.
