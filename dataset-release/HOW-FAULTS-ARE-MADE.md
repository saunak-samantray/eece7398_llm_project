# How the faults are made

Three things decide what breaks: **which operator** is applied, **which element** it is applied to, and **whether two operators are stacked**. This page is the whole space.

## The operators

Each operator edits exactly one line, so every fault is a single-line change that can be undone exactly. That is what makes the dataset reversible.

### Parameter — device sizing scaled

*category:* **parameter** — *instances in the dataset:* **17** across 6 circuits

One `.param` literal in `params.cir` is multiplied by a fixed factor. The netlist topology is untouched: every wire is where it should be, and only a width, length or multiplier is wrong. Shrinking a width cuts that device's transconductance and drive current; stretching a length does the same while raising output resistance. These are the faults that survive a glance at the netlist, because nothing *looks* disconnected.

### Parameter — device card sizing scaled

*category:* **parameter** — *instances in the dataset:* **6** across 2 circuits

Same idea as a `.param` scale, but the circuit writes its sizing inline on the device card (`w=8 l=1 m=1`), so the number is edited on the device itself.

### Parameter — continuation-block sizing scaled

*category:* **parameter** — *instances in the dataset:* **1** across 1 circuits

Sizing held in a `+ NAME=VALUE` continuation block is scaled. Only `fan_smc` stores its sizing this way.

### Parameter — passive value scaled

*category:* **parameter** — *instances in the dataset:* **4** across 2 circuits

A resistor or capacitor value is multiplied by a factor. In a filter this moves the corner frequency or the Q directly, since the transfer function is built from these values; in a reference it changes a current-setting ratio.

### Connectivity — two terminals of one device swapped

*category:* **connectivity** — *instances in the dataset:* **15** across 8 circuits

Two pins of a single device are exchanged, for example drain with gate. The device is still present and still connected to the same set of nets, so a net-count check cannot see it, but the device is now doing a different job in the circuit.

### Connectivity — one terminal moved to a different net

*category:* **connectivity** — *instances in the dataset:* **7** across 3 circuits

One terminal is pointed at another net that already exists in the circuit. This is the classic mis-wire: a gate taken from the wrong node, or a bulk tied to the wrong rail.

### Connectivity — passive terminal moved

*category:* **connectivity** — *instances in the dataset:* **1** across 1 circuits

One end of a resistor or capacitor is moved to a different existing net, changing what the passive network actually computes.

### Structural — device deleted

*category:* **structural** — *instances in the dataset:* **34** across 10 circuits

A device card is commented out. The device is gone: its bias path, its load, or its compensation disappears with it. Commenting rather than deleting keeps the change a single-line edit, which is what makes it exactly reversible.

### Structural — passive deleted

*category:* **structural** — *instances in the dataset:* **5** across 3 circuits

A resistor or capacitor is commented out, removing a branch of the passive network.

### Structural — device type replaced by its complement

*category:* **structural** — *instances in the dataset:* **10** across 5 circuits

An nfet becomes a pfet or the reverse. The connections are unchanged, so the netlist still reads plausibly, but the device now conducts under the opposite gate condition and the stage usually stops working altogether.

## How a target is chosen

Two strategies run on every circuit, and they are deliberately different in kind.

### Rule-based — aimed by hand

Seven rules look for the elements an engineer would suspect first, identifying them by their role in the netlist rather than by name:

| rule | what it looks for | what it does |
|---|---|---|
| `rb1` | the input-pair device (its gate is on `in1`) | shrink its width to 5% |
| `rb2` | a sizing alias shared by a matched pair | replace it with a differing literal |
| `rb3` | the output device (its drain is on `out`) | swap drain with gate |
| `rb4` | a diode-connected device (drain tied to gate) | delete it |
| `rb5` | the first capacitor | scale it ×4 |
| `rb6` | the first resistor | scale it ×0.25 |
| `rb7` | the last passive | delete it |

A rule that finds nothing is skipped, which is why flat decks and `fan_smc` produce fewer rule-based faults than the LOADBench op-amps — the role names those rules key on are a LOADBench convention.

### Fuzzing — randomised, seeded, reproducible

The fuzzer draws a category uniformly from parameter / connectivity / structural, then draws an element. With probability 0.45 it targets the passive network instead of a transistor, where the circuit has passives. Parameter factors come from a fixed set (×0.1, ×0.25, ×4, ×10 for devices; ×0.1, ×0.3, ×3, ×10 for passives). Every combination it has already tried is remembered and never repeated, and it gives up after 400 attempts rather than loop forever.

The generator is seeded (`random.Random(2026)`), so the same code produces the same dataset. Fuzzing is not there to find *better* faults than the rules — it is there to cover the elements no rule names, and to be a fair sample rather than a curated one.

### Combined faults — two edits, chained

A combined fault stacks two single faults that already passed the operators. The rules are strict:

- both edits must land in the **same file**;
- they must touch **different elements** — two edits to one device is still one fault site;
- part 2 is **regenerated against the netlist part 1 already changed**, so the pair is a real sequence and not two independent edits that happen to be bundled;
- the parts are **hash-chained**: part 1's output hash must equal part 2's input hash. Reversal replays them backwards and checks the reference comes back.

Chaining is why combined faults are the least efficient to generate — stacking two edits roughly doubles the chance of producing a netlist the simulator refuses.

## The permutations, in numbers

Per circuit the generator asks for: the rule-based set (up to 7, whichever rules match), 6 or 7 fuzzed candidates, and 3 combined. Every candidate is then put through the four acceptance gates.

| generated by | candidates | retained | acceptance |
|---|---|---|---|
| combined | 30 | 16 | **53%** |
| fuzzed | 64 | 38 | **59%** |
| rule based | 37 | 30 | **81%** |
| **total** | **131** | **84** | **64%** |

Why they differ: rule-based injection is aimed at elements known to matter, so four in five land. Fuzzing pays for its coverage — about two in five of its candidates either still meet every spec or will not simulate. Combined faults are hardest of all, and notably **none** of them were rejected for still passing: two faults always break something, the question is only whether the result still runs.

### Why candidates were rejected

| reason | count |
|---|---|
| does not simulate | 26 |
| duplicate | 4 |
| still passes every spec | 17 |

| method | reason | count |
|---|---|---|
| combined | does not simulate | 11 |
| combined | duplicate | 3 |
| fuzzed | does not simulate | 13 |
| fuzzed | duplicate | 1 |
| fuzzed | still passes every spec | 12 |
| rule based | does not simulate | 2 |
| rule based | still passes every spec | 5 |

## Operator coverage per circuit

Which operators actually produced a retained instance on each circuit. Blank means that operator never applied there — usually because the circuit has no element of that kind.

| circuit | param scale | device param | inline param | passive scale | pin swap | rewire | passive rewire | remove | passive remove | type swap |
|---|---|---|---|---|---|---|---|---|---|---|
| `bias_B1_beta_multiplier` |  | 4 |  |  |  |  | 1 | 5 |  |  |
| `fan_smc` |  |  | 1 |  |  | 2 |  | 4 | 1 |  |
| `filter_F1_sallen_key_lp4` |  |  |  | 2 | 1 |  |  | 4 | 1 |  |
| `filter_F2_tow_thomas` | 1 |  |  | 2 | 1 |  |  | 4 | 3 |  |
| `lb_opamp_1_1` | 2 |  |  |  | 3 |  |  | 4 |  | 2 |
| `lb_opamp_33_7` | 2 |  |  |  | 2 |  |  | 2 |  | 2 |
| `lb_opamp_43_9` | 4 |  |  |  | 4 | 2 |  | 3 |  | 1 |
| `lb_opamp_47_9` | 3 |  |  |  | 1 | 3 |  | 4 |  | 3 |
| `lb_opamp_8_7` | 5 |  |  |  | 2 |  |  | 2 |  | 2 |
| `ref_R1_bandgap` |  | 2 |  |  | 1 |  |  | 2 |  |  |

## Difficulty

Assigned from data already recorded, with no extra simulation:

| tier | rule | instances |
|---|---|---|
| easy | every spec fails, or the amplifier is grossly dead (gain below 0 dB) | 42 |
| medium | several specs fail | 23 |
| hard | exactly one spec fails while the rest still look healthy | 19 |

Difficulty measures **how loud the failure is, not how many faults there are**. A two-fault instance usually breaks everything at once and lands in *easy*: it is harder to diagnose completely, because both edits must be found, but easier to notice. Those are different axes and the dataset keeps them apart.

## Where faults show up across the nine points

Every instance was re-run over all nine supply/temperature points, so each one records *where* it fails:

| conditions failing | instances |
|---|---|
| 9 of 9 | 78 |
| 8 of 9 | 3 |
| 7 of 9 | 2 |
| 6 of 9 | 1 |

**6 instances are corner-dependent** — they pass at some of the nine points and fail at others. Every one of them is a **parameter** fault:

- `lb_opamp_1_1` / `fz1-parameter` — fails at 7/9
- `lb_opamp_43_9` / `rb1-param-input-width` — fails at 7/9
- `lb_opamp_47_9` / `fz1-parameter` — fails at 8/9
- `lb_opamp_47_9` / `fz5-parameter` — fails at 8/9
- `lb_opamp_8_7` / `fz4-parameter` — fails at 8/9
- `lb_opamp_8_7` / `rb1-param-input-width` — fails at 6/9

Structural, connectivity and combined faults fail everywhere. Breaking a connection or deleting a device is not a marginal effect; mis-sizing a transistor is. This is the measured reason the dataset is graded at nine points rather than one.
