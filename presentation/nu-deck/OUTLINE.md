# Final presentation — outline, built on the Northeastern template

Rebuild from scratch on `NU ECE Presentation Template 16x9widescreen-.pptx`.
16 minutes of talking, 4 minutes of questions.

This file is the thing to argue with. Nothing is built yet.

---

## 1. The brief (this is the prompt that gets executed once the outline is agreed)

> Build a 16-minute conference talk on the Northeastern ECE template about a
> circuit-debugging benchmark and the experiment run against it.
>
> The spine is one real circuit. Everything abstract about the benchmark —
> what a fault is, how one is made, what the four categories mean, and why a
> change to a netlist is **not** automatically a fault — is shown happening to
> that one circuit, with its real netlist lines and its real measured numbers,
> before the talk ever says "780".
>
> Use the template's own masters, layouts, fonts and colours. Do not invent a
> second visual language on top of it. Every number on a slide comes from a
> file in this repository and is checked before it is typed.
>
> Leave backup slides after the closing slide for the four minutes of
> questions, because questions are worth a fifth of the grade.

## 2. Why the talk is shaped this way

The scoring rubric is 100 points:

| category | points |
|---|---|
| Slides and verbal communication | 20 |
| Problem statement | 10 |
| **Methods — "technical approach is sound and well-justified"** | **25** |
| **Results — "experiments are appropriate and comprehensive"** | **25** |
| **Q&A — "demonstrates deep technical knowledge"** | **20** |

Methods is the single biggest block, and the circuit walkthrough *is* the
methods section. Q&A is a fifth of the grade on its own, which is why the
deck ends with backup slides rather than with everything crammed into the
sixteen minutes.

## 3. How a person actually debugs an analog circuit

This is the thread the whole talk hangs on. Hand an engineer a netlist and a
complaint, and they do roughly six things:

1. **Read the specification.** What is this circuit supposed to do, and in
   what numbers is that written down?
2. **Read the netlist as a circuit, not as text.** Which lines are a mirror,
   which is the diode the loop references, which are the outputs.
3. **Simulate, and find out what actually fails** — which number, at which
   supply and temperature, and by how much.
4. **Reason backwards from the symptom.** "The output current is seven times
   too high" points at whatever sets the current, not at everything.
5. **Check the invariants that are always true in a healthy design** — every
   transistor's bulk tied to its own source, a diode-connected device setting
   a gate, matched devices carrying the same size.
6. **Change one thing, re-simulate, confirm.**

The experiment is a direct cut through that list. Condition A gets steps 1, 2,
4 and 5 and nothing else — it has to reason from the circuit alone. Conditions
B and C also get 3 and 6. Framed that way, the three conditions stop looking
arbitrary and start looking like the obvious thing to measure.

## 4. The example circuit — decided

You asked for a circuit that can carry **all** the fault types and is still
simple enough for an audience to follow. Those pull in opposite directions,
so here is what the data actually says.

No single circuit in the set exercises all eleven fault operators. The two
best candidates:

| | `bias_B1_beta_multiplier` | `lb_opamp_1_1` |
|---|---|---|
| netlist lines | 10 | 11 |
| **characters per line** | **about 55** | **about 400** |
| visible specifications | 2 | 4 |
| all four fault categories | yes | yes |
| operators present | 6 of 11 | 7 of 11 |
| rejected candidates recorded with measured numbers | **17, on this circuit** | fewer |

The line length is what decides it. An `lb_opamp_1_1` device line carries a
wall of geometry arithmetic — `ad='int((nf+1)/2) * W/nf * 0.29'` and six more
like it — so you can never show a real line on a slide, only an abridged one.
On the beta-multiplier you can show the whole netlist, the whole one-line
diff, and the measured numbers either side of it, and everything on the screen
is the truth rather than a tidied version of it.

**So: walk through `bias_B1_beta_multiplier`, and borrow two slides' worth of
examples from `lb_opamp_1_1` for the two operators the beta-multiplier has no
instance of.** Both borrowed lines are short enough to quote:

- **Two pins of one device exchanged** (`rb3-conn-output-gate-drain-swap`) —
  the output transistor's drain and gate swap places. Two words change
  position on the line and nothing else. All four specifications fail.

  ```
  -  XNormalTransistorNmos3  out            outFirstStage  ...
  +  XNormalTransistorNmos3  outFirstStage  out            ...
  ```

- **A matched pair broken** (`bm-ormalTransistorPmos5-x1.6`) — a device whose
  length was *defined as* its partner's is given a number of its own, 1.6
  times different. Only the phase margin fails; everything else still looks
  healthy. This is the mismatch bug a layout edit introduces in real work.

  ```
  -  .param param_lNormalTransistorPmos5 = param_lDiodeTransistorPmos2
  +  .param param_lNormalTransistorPmos5 = 1.87
  ```

**`bias_B1_beta_multiplier` — a self-biased beta-multiplier current
reference.** Small enough to put on a slide whole, and still rich enough to
carry every point.

- **Ten lines of netlist.** The entire design fits on one slide at readable
  size.
- **Two visible specifications, and both are one number.** Output current
  between 5 and 20 microamps, and the mirror ratio between 1.8 and 2.2 —
  checked at nine points (three supplies × three temperatures).
- **A story a non-specialist can follow in thirty seconds.** It makes a
  current that barely depends on the supply, by balancing a device ratio
  against a resistor instead of against the supply voltage.
- **A hidden specification that matters.** Start-up is deliberately *not* a
  visible spec. The circuit has a second, dead solution where nothing
  conducts, and a 3 megohm resistor exists only to kick it out of that state.
  That makes this circuit the natural place to explain why there is a hidden
  test suite at all.
- **It carries 55 faults in the released dataset** — 24 connectivity, 20
  structural, 9 parameter, 2 combined — so every category can be shown on it,
  with two operators each: a terminal moved and a passive terminal moved
  (connectivity), a device deleted and a device type flipped (structural), a
  width scaled and an inline size scaled (parameter), and two edits at once
  (combined).

The netlist, in full:

```
XM1  vbn vbn 0   0   nfet_01v8  w=8  l=1 m=1      diode: the reference the loop is built on
XM2  vbp vbn sR  0   nfet_01v8  w=8  l=1 m=4      four of the same device in parallel
XR0  sR  r1  0       res_high_po  w=1.41 l=7.8    the three resistors that set the current
XR1  r1  r2  0       res_high_po  w=1.41 l=7.8
XR2  r2  0   0       res_high_po  w=1.41 l=7.8
XM3  vbp vbp vdd vdd pfet_01v8  w=16 l=1 m=1      PMOS mirror, forces both branches equal
XM4  vbn vbp vdd vdd pfet_01v8  w=16 l=1 m=1
XMo1 o1  vbp vdd vdd pfet_01v8  w=16 l=1 m=1      output copy, ×1
XMo2 o2  vbp vdd vdd pfet_01v8  w=16 l=1 m=2      output copy, ×2 — hence ratio 2
Rkick vdd vbn 3Meg                                start-up only; carries almost nothing
```

## 5. "Changing something is not a fault" — the evidence

This is the point you said you have to make, and this circuit makes it better
than any argument could, because the rejected candidates are recorded with
their measured numbers.

**The pair that does the work.** The same operator — take a mirror device's
gate off the bias net and tie it to its own drain — applied to two different
devices:

| the edit | device | output current (5–20 µA) | mirror ratio (1.8–2.2) | verdict |
|---|---|---|---|---|
| gate → its own drain | `XM4` | 10.1 µA ✓ | 2.000 ✓ | **rejected — not a fault** |
| gate → its own drain | `XMo1` | 21.6 µA ✗ | 0.913 ✗ | **kept — a fault** |

Identical kind of change. One is a bug, one is not, and only the simulator
can tell you which.

**Three more rejects from this same circuit, all real, all recorded:**

| the edit | measured | why it was thrown out |
|---|---|---|
| `XM1` nfet → pfet | 17.5 µA, ratio 2.0 | the most violent-looking edit on the page, and both specs still pass |
| `XM1` gate moved from `vbn` to `vbp` | 10.4 µA, ratio 2.0 | a genuine mis-wire that the circuit shrugs off |
| `Rkick` deleted | operating point unchanged | the start-up resistor is gone, and the DC solver finds the good solution anyway — this one is a real bug that the *visible* specs cannot see, which is the hidden suite's whole reason to exist |

**And the number for the whole dataset.** 1207 candidate faults were
generated. 780 were kept. Of the 427 thrown away:

- **305 were rejected because the circuit still met every specification** —
  the change was real and the circuit did not care;
- 107 would not simulate at all;
- 15 were duplicates of a change already made.

So a fault, in this benchmark, is defined by three conditions together: one
line changes, the netlist still simulates, and at least one specification that
used to pass now fails. Nothing else counts.

## 6. The figures — one per fault, already drawn

`make_schematics.py` draws the circuit once and then draws each fault as an
overlay on that same layout, so the audience learns the picture once and after
that only the red part moves. Eight figures exist now, in `figures/`:

| file | what it shows |
|---|---|
| `bias-00-reference` | the healthy circuit |
| `bias-01-parameter` | `XM1`'s width scaled ×0.125 — topology untouched |
| `bias-02-connectivity` | `XM2`'s bulk moved from ground to the supply |
| `bias-03-structural` | `XM1` deleted — the diode the loop references |
| `bias-04-combined` | `XMo1` and `XM2` both deleted |
| `bias-05-notfault-XM4` | `XM4`'s gate on its own drain — **still passes, rejected** |
| `bias-06-fault-XMo1` | the same edit on `XMo1` — **both specs fail, kept** |
| `bias-07-notfault-Rkick` | start-up resistor deleted — **operating point unchanged** |

The script refuses to build if a figure quotes a netlist line that is not in
the released reference netlist. I tested that by feeding it a wrong line; it
stopped with a mismatch rather than drawing it.

**Still to draw:** a two-stage op-amp figure for the two operators the
beta-multiplier has no instance of — the pin swap and the broken matched pair.

## 7. The slides

Seventeen content slides, about sixteen minutes and fifty seconds. Parts 2
and 3 are deliberately lean so the fault diagrams can each have a slide. The
two marked **cut** go first if you run long.

| # | slide | figure | layout | sec |
|---|---|---|---|---|
| 1 | Title — the question as the title | — | TitleSlide1a | 25 |
| 2 | A circuit that simulates is not a circuit that works, and the six things a person does when handed one | — | Two Column_a | 50 |
| — | *Section: The benchmark* | — | Section Header | 8 |
| 3 | **Meet the circuit** — what it makes and how | `bias-00-reference` | Content with Image_a | 85 |
| 4 | **What "working" means** — ten lines, two numbers, nine corners, healthy first | — | Two Column_a | 70 |
| 5 | **Parameter fault** — and how any fault is made | `bias-01-parameter` | Content with Image_a | 55 |
| 6 | **Connectivity fault** — a terminal moved | `bias-02-connectivity` | Content with Image_a | 45 |
| 7 | **Structural fault** — a device deleted | `bias-03-structural` | Content with Image_a | 45 |
| 8 | **Combined fault** — two edits, both must be found | `bias-04-combined` | Content with Image_a | 40 |
| 9 | **Not every change is a fault** — same edit, two devices | `bias-05` + `bias-06` | Two Column_a | 85 |
| 10 | **The bug the specs cannot see** — and why there is a hidden suite | `bias-07-notfault-Rkick` | Content with Image_a | 50 |
| 11 | 1207 → 780. The gates, the categories, the tiers | — | Table | 55 |
| — | *Section: The experiment* | — | Section Header | 8 |
| 12 | Three conditions, mapped onto the six debugging steps | — | Two Column_a | 65 |
| 13 | The harness, the budgets, and 76 tasks frozen before any run | — | Two Column_a | 65 |
| 14 | Three gates, and the third one is hidden | — | Two Column_a | 55 |
| — | *Section: The result* | — | Section Header | 8 |
| 15 | **Simulator access raises the repair rate** | rates figure | Chart | 85 |
| 16 | The *format* of the feedback does nothing — **cut** | per-circuit figure | Chart | 50 |
| 17 | What surprised us: three hidden failures, five reversals, all clock | — | Two Column_a | 70 |
| 18 | Conclusion — what we claim, what we do not | — | Title and Content_Black | 60 |
| 19 | Thank you / questions | — | End Slide_Dark | — |

That is 1024 seconds, about 17 minutes. Dropping slide 16 brings it to 16:14.

**Backups, after the closing slide:** everything we cannot claim · cost and
wall time · the five reversals in detail · per-circuit rates · how difficulty
is assigned · the op-amp pin swap and broken matched pair · human rating of
the explanations.

## 8. Settled

- **Circuit:** `bias_B1_beta_multiplier`, with the pin swap and the broken
  matched pair borrowed from `lb_opamp_1_1` for the backup slides.
- **Schematic:** redrawn clean and landscape. Done — eight figures.
- **Balance:** the benchmark and the walkthrough take about nine minutes of
  seventeen; the experiment three; the results three and a half.
- **Theme:** neutral — black, white, grey and Northeastern red.
