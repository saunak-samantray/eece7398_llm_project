# Subtlety, count and composition: a factorial extension to the fault set

**2026-12-02.** Written against the measured dataset, not from intent. Every number below was
produced by the scripts named beside it; nothing here is an estimate unless it says so.

---

## 1. The question this answers

Trial 1 put all three feedback conditions at the ceiling — A 50/52, B 51/52, C 50/52. The
explanation we settled on is that the damage was too easy to see: every fault in the frozen set is
a 4–10x scaling, a deleted device, a swapped device type or a rewired terminal, and all four are
visible by reading the netlist. If the fault is visible, the simulator is redundant, and a
condition that removes the simulator loses nothing.

That explanation makes a prediction. Make the damage invisible on the page and condition A should
degrade, because reading stops working and measuring becomes the only route. Nothing in the frozen
set tests that, so the set was extended.

## 2. What "subtle" had to mean, and what we got wrong first

A fault is only retained if it fails at least one visible spec. So the question is how small a
change can be and still break something.

A direct sweep over 1.1x … 10x on the development amplifiers said: **gentle changes to transistor
widths break nothing.** The circuits have design margin; that is what good analog design is. From
that we concluded that a subtle *single* fault was impossible and that subtlety required
multiplicity.

**That conclusion was too strong, and the generator disproved it.** The sweep had only looked at
four width parameters on one amplifier. Across five circuits there are **16 single faults at 1.5x
that fail a visible spec on their own**:

| where | why it has no margin |
|---|---|
| a filter's resistors and capacitors | they *are* the transfer function — f0 and Q are fixed by the ratios, so a 1.5x resistor moves the corner frequency directly |
| a few amplifier device sizes | e.g. `param_lNormalTransistorPmos14` on `lb_opamp_47_9` sits on the gain/bandwidth trade-off with nothing to spare |

The corrected statement is not about fault count at all:

> **Subtlety is governed by margin, not by how many things you change.** Where a circuit has margin
> you need several changes to use it up; where it has none, one gentle change is enough.

Both regimes are now in the dataset, which is better than either would have been alone.

## 3. The three factors

| factor | levels | how it is set |
|---|---|---|
| **subtlety** | blatant / subtle | blatant = 4–10x, deletion, type swap, rewiring — the faulty line looks wrong. subtle = gentle scaling only (1.5x or 0.667x), and in a chain every part also passes every visible spec **alone** |
| **count** | 1, 2, 3 | how many edits the instance applies |
| **composition** | single / same_type / mixed_type | by the fault categories the parts mix (parameter, structural, connectivity) |

crossed against conditions **A** (no simulator) / **B** (raw output) / **C** (structured output).

### Why one cell is empty and will stay empty

**subtle × mixed_type is 0, by construction.** Only a gentle numeric scaling can be invisible on
the page. A deleted device is a commented-out card; a swapped type is a changed model name; a
rewired terminal is a changed terminal list. Each is a visibly different line *shape*, whatever its
electrical size. So a subtle chain is always parameter-only, and "mixed category" and "subtle"
cannot hold at once.

That is a finding about what analog damage can look like, not a gap in the search. The generator
does probe for it: it screens deletions, type swaps and terminal swaps for electrical harmlessness
and would build a mixed chain if one existed. Where a probe turned out harmless alone, the chain it
would produce is labelled `mixed_visibility`, never `subtle` — one of its lines does give itself
away, and the interesting thing about such an instance is that repairing the line you can see is
not enough.

## 4. How a subtle chain is built

Each part is verified harmless **before** the chain is assembled, which is what makes the result
mean anything: `n+1` simulations per candidate instead of 1.

1. The reference must pass every visible spec at all nine conditions, or generation refuses to run.
2. Every candidate edit is applied alone and simulated. It sorts into *fails alone* (a subtle
   single fault), *harmless alone* (usable as a chain part), or unusable.
3. Chains are grown **against one visible spec at a time**. Parts that eat margin on different
   specs do not compound, so a blind combinatorial sweep mostly wastes simulations; ordering the
   harmless parts by the margin each takes off one chosen spec finds compounding sets in about one
   simulation per part added. A part that does not move that spec is dropped rather than spent.
4. An element is never used twice — two edits to one device is one fault site, not two.
5. The chain must fail a visible spec, and reversing it must restore the reference byte-for-byte
   and pass again.

`dataset-build/stage4-faults/subtle.py`. The three-fault blatant cell, which did not exist and
would otherwise confound count with subtlety, is built the same way from already-retained single
faults by `dataset-build/stage4-faults/combine.py`, with the category mix controlled rather than
observed.

## 5. The design as built

117 instances on five circuits, of which 69 are new. Every subtle instance is also
free of the matched-pair tell described above: no edit changes a value that another part shared.

| subtlety | 1 fault | 2 same | 2 mixed | 3 same | 3 mixed | total |
|---|---|---|---|---|---|---|
| **blatant** | 38 | 7 | 3 | 9 | 15 | 72 |
| **subtle** | 16 | 17 | **0** | 12 | **0** | 45 |

Per circuit:

| circuit | split | blatant 1 / 2 / 3 | subtle 1 / 2 / 3 | total |
|---|---|---|---|---|
| `filter_F1_sallen_key_lp4` | development | 6/1/4 | 3/0/0 | 14 |
| `filter_F2_tow_thomas` | held_out | 9/1/6 | 3/4/1 | 24 |
| `lb_opamp_8_7` | development | 7/2/4 | 4/4/5 | 26 |
| `lb_opamp_43_9` | held_out | 8/3/5 | 3/7/1 | 27 |
| `lb_opamp_47_9` | held_out | 8/3/5 | 3/2/5 | 26 |

The two development circuits are in so the subtlety effect can be checked against a split the
method was tuned on; the held-out three are what the headline comparison uses.

**Solvability.** Every new instance was put through the oracle before any of it was scored: the
perfect repairer verified 69/69, the do-nothing 0/69, with zero
infrastructure failures. No agent calls, so this cost nothing but simulation.

## 6. What it would cost to run, and the cheapest decisive version

Trial 1 cost $139.29 for 156 runs, so about **$0.89 a run**, and its median task used 36k-43k
tokens depending on condition.

| option | instances | runs (x3 conditions) | estimated cost |
|---|---|---|---|
| everything, five circuits | 117 | 351 | ~$313 |
| everything, held-out only | 77 | 231 | ~$206 |
| **new instances only, held-out** | **45** | **135** | **~$121** |

The third is the recommendation, and it is not a reduced experiment — it is the whole design.
Trial 1 already measured the blatant 1-fault and 2-fault cells on exactly these three circuits
under exactly these three conditions, so those cells are already filled at no further cost. Only
the 45 cells trial 1 could not cover need buying.

Three-fault blatant tasks are longer than trial 1's median, so treat the figure as a floor.

## 7. What the result will mean either way

- **Condition A falls behind on the subtle set.** The reading-not-measuring explanation of trial 1
  is confirmed, and the dataset now separates the conditions, which is the headline the project
  was built to produce.
- **All three stay level.** The explanation is wrong, or at least incomplete, and the ceiling is
  not about visibility. Then the next place to look is the task budget, not the damage: three of
  trial 1's five failures were timeouts on the slowest circuits.

Both outcomes are publishable, and the second is only reachable because the oracle test proves
every task in the set is solvable before any of them is scored.
