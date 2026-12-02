# How the whole thing works, step by step

Written for someone who has never seen the project. No shortened words. One idea at a time.
Every piece of code below is really in the repository; the file is named above it.

---

# Part one — getting circuits that work

## Step 1. A circuit is a text file

The computer never sees a drawing. It sees lines of text. One part per line.

```
C1 n1 o1 1e-11
R3 s2 n2 10000.0
```

Line one is a capacitor named `C1`, joined to wires `n1` and `o1`, of size `1e-11`.
Line two is a resistor named `R3`, joined to wires `s2` and `n2`, of size `10000`.

Two parts that name the same wire are connected. That is the whole idea.

## Step 2. Where the circuits came from

We have ten. Six were published by other people and four we wrote ourselves.

| how many | what they are | where from |
|---|---|---|
| 5 | two-stage amplifiers | a published collection called LOADBench |
| 1 | three-stage amplifier | a published collection called AnalogGym |
| 2 | filters | written by us from textbook design equations |
| 2 | reference circuits | written by us |

We did not pick these by taste. We started with a larger pool and threw away everything that
would not simulate cleanly, or had no measurable behaviour worth checking.

## Step 3. Decide what "working" means, in numbers

For each circuit we write down a short list of requirements. It is a plain data file, not code.
Here is the real one for the filter, exactly as stored:

```json
"f0_Hz":        { "op": "between", "lo": 47500, "hi": 52500 },
"q":            { "op": "between", "lo": 4,     "hi": 6     },
"peak_gain_dB": { "op": "between", "lo": 5,     "hi": 7     },
"lp_dc_gain_dB":{ "op": "between", "lo": -9,    "hi": -7    }
```

Four measurements, each with a window it must land inside. There is no opinion anywhere. Later,
"broken" will mean exactly one thing: at least one of these numbers fell outside its window.

## Step 4. Prove the circuit works before we touch it

Not once — **nine times**.

Three supply voltages: 1.62, 1.8, 1.98.
Three temperatures: minus 40, 27, and 125 degrees.
Three times three is nine.

A circuit that works warm and fails cold is not a working circuit. If any of the nine falls
outside a window, the circuit does not enter the collection at all.

---

# Part two — running one simulation

This is the engine everything else sits on. The program that does the predicting is called
**ngspice**. It is free and widely used, and it is the same program a real engineer would use.

## Step 5. What one simulation run actually does

File: `dataset-build/stage4-faults/references/<circuit>/evaluator.py`

In plain words, for one supply voltage and one temperature:

1. **Make a fresh empty folder.** Nothing from a previous run can leak in.
2. **Take the test harness file and edit two numbers in it** — the supply voltage and the
   temperature. This is how the nine conditions are produced from one description.
3. **Copy in the circuit** being tested, plus its size settings.
4. **Run ngspice on it**, with a ten-minute cut-off.
5. **Read the numbers it wrote out** and work out the four measurements.
6. **Read the log it printed** and look for words that mean real failure.

Here is the actual code for steps two and four, shortened:

```python
tb = (HERE/'testbench.cir').read_text()
tb = re.sub(r'^\.param vdd=[\d.]+', f'.param vdd={vdd}', tb)   # set the supply
tb = re.sub(r'temp=-?[\d.]+ tnom=27', f'temp={T} tnom=27', tb) # set the temperature
(d/'testbench.cir').write_text(tb)

p = subprocess.run([NG, '-b', 'testbench.cir'], cwd=d, capture_output=True, timeout=600)
```

`NG` is the path to ngspice. `-b` means run without asking questions. That one line is where
the actual electrical prediction happens.

## Step 6. Did the run succeed, or did it collapse?

This is a different question from "is the circuit good". A circuit can run perfectly and still be
a bad circuit. And a broken-enough circuit will not run at all.

```python
fatal = [line for line in log if re.search(
    r'could not find a valid modelname|incomplete or empty netlist'
    r'|no convergence|singular matrix|Simulation interrupted', line)]
ok = (rc == 0) and not fatal
```

`rc` is the program's exit code; zero means it finished normally. `fatal` collects log lines that
mean the simulation genuinely fell over. Both must be clean.

We deliberately do **not** silence model errors. If a part is wired to a model that does not
exist, we want that to shout, not to be quietly tolerated.

## Step 7. The actual pass-or-fail test

You asked whether it is just an if-else. It is. This is the whole thing:

File: `dataset-build/stage5-eval/task_ctx.py`

```python
def spec_ok(v, s):
    if v is None:            return False          # no number came back at all
    if s['op'] == 'between': return s['lo'] <= v <= s['hi']
    return v > s['limit'] if s['op'] == '>' else v < s['limit']
```

`v` is the measured number. `s` is the requirement from Step 3. Four lines.

Run it over every requirement and you get the list of what failed:

```python
failing = [name for name, req in requirements.items() if not spec_ok(measured[name], req)]
```

Empty list means the circuit is fine. Non-empty means it is broken, and the list says how.

---

# Part three — breaking circuits on purpose

## Step 8. Yes, there is a program that does it

File: `dataset-build/stage4-faults/generate.py`, about 270 lines.

It makes damage in two ways at once.

**By rule.** Specific edits an engineer would recognise as realistic mistakes: shrink the input
transistor, break a matched pair, swap two terminals of a device, delete a load, change a
capacitor, change a resistor.

**By random search.** A seeded random generator picks a part, picks a kind of damage, and picks a
size. Seeded means it picks the *same* things every time it runs, so anyone can reproduce the
collection exactly. This exists so that the results are not limited to the kinds of damage we
happened to think of.

## Step 9. The three kinds of damage

| kind | what changes | an example from the collection |
|---|---|---|
| **parameter** | a number | `C1 n1 o1 1e-11` becomes `C1 n1 o1 4e-11` |
| **structural** | a part is gone or is a different type | the line becomes `* removed C1` |
| **connectivity** | a part is joined to the wrong wire | two of its terminals trade places |

## Step 10. Every edit is written down so it can be undone

File: `dataset-build/patches.py`

We never just change the file. We save a small record:

```json
{ "old_line": "C1 n1 o1 1e-11\n",
  "new_line": "C1 n1 o1 7e-12\n",
  "reference_sha256": "...", "faulty_sha256": "..." }
```

Those last two are fingerprints. A fingerprint is a long code worked out from the file's exact
contents. Same contents, same code. One character different, completely different code.

Before the edit is applied, the file's fingerprint must match the one recorded. After, it must
match the other. So the record cannot be applied to the wrong file, and running it backwards is
guaranteed to give back exactly what we started with.

```python
def apply(data, patch, reverse=False):
    if sha(data) != patch[before]:  raise PatchError('input hash mismatch')
    out = data.replace(old, new, 1)
    if sha(out)  != patch[after]:   raise PatchError('output hash mismatch')
    return out
```

A multi-part fault is just several of these records in order, each one's "after" matching the
next one's "before".

## Step 11. The rule that decides whether a broken circuit is kept

This comes straight from the project proposal, which says a kept instance must *"still simulate
but measurably fail at least one specification"*.

In code, for each candidate:

1. Check the healthy circuit passes all nine conditions. If not, **stop everything** — we will not
   build puzzles on a foundation we have not verified.
2. Apply the edit. Simulate.
3. Then one of three things:

| what happened | what we do | why |
|---|---|---|
| it will not run at all | throw away | a dead circuit is not a puzzle, it is a crash |
| it runs and still passes everything | throw away | nothing is wrong, so there is nothing to find |
| it runs but fails a requirement | **keep** | this is a real repair task |

4. Undo the edit. The file must come back **identical, character for character**, and it must pass
   again. Otherwise throw away.
5. If an identical fault is already in the collection, throw away.

Out of 131 candidates we kept 84. Of the 47 thrown away: 26 would not run, 17 still passed
everything, 4 were duplicates.

## Step 12. The hard kind, added this week

File: `dataset-build/stage4-faults/subtle.py`

The damage above is easy to see by reading, because a part four to ten times bigger than its
neighbours stands out on the page. So we built damage that does not stand out.

One extra step at the front makes the difference:

1. **Test every candidate change on its own.** Forty possible changes means forty separate
   simulations. Most still pass everything — a well-designed circuit has room to spare. Those are
   the **harmless pieces**.
2. **Stack the harmless pieces**, two and then three, simulating after each.
3. Keep a stack only when it fails a requirement.

A real result, three changes to one amplifier:

```
param_lNormalTransistorPmos16   2.77   ->  4.16
param_wNormalTransistorNmos12   334.6  ->  501.9
param_wNormalTransistorPmos18   194.96 ->  292.44
```

Each of those three passed everything alone. We checked, one at a time. All three together, the
amplifier fails. There is no line you can point at, so reading cannot find it.

**Choosing what to stack.** Trying every combination would be millions of runs. Instead, for each
harmless piece we record how much room it ate up against one particular requirement. Then we stack
the pieces eating room off the *same* requirement. Pieces pulling in different directions do not
add up, so they are dropped. This turns the search into roughly one simulation per piece.

**One more trap we had to close.** A gentle change can still give itself away. Change one
capacitor of a matched pair and leave its twin alone, and anyone who knows the circuit sees that
the pair no longer matches — however small the change was. So the program now also records, for
every edit, how many other parts carried that same original value, and prefers edits whose value
was unique in the first place.

---

# Part four — testing the assistant

## Step 13. Build the work folder

File: `dataset-build/stage5-eval/task_builder.py`

The assistant gets a fresh folder containing only:

- the broken circuit files,
- a written task description,
- the list of requirements with their numbers,
- a file to write its diagnosis into,
- and, in two of the three setups, a testing command.

It does **not** get the healthy circuit, the record of what we changed, the grading code, or the
extra checks. A separate function walks the folder before handing it over and refuses to continue
if any of those appear.

## Step 14. The three setups

| setup | can it test its work? | what it sees when it does |
|---|---|---|
| **first** | no — the command is simply absent | nothing |
| **second** | yes | the raw numbers the program prints, no targets, no verdict |
| **third** | yes | the same numbers in a table: value, target, distance, pass or fail |

Everything else is held identical: same puzzles, same instructions, same time limit, same number
of attempts, same grading.

Comparing the first with the second asks whether testing helps at all.
Comparing the second with the third asks whether the *form* of the answer matters.

## Step 15. Grading a repair

File: `dataset-build/stage5-eval/grader.py`

The assistant's finished circuit is **copied out** of its folder first, so the grading runs
somewhere the assistant cannot reach.

Then three gates, in order:

```python
legal        = simulation_ok                       # does it still run at all
visible_pass = legal and not any(failures)         # all nine conditions, all requirements
hidden_pass  = hidden_tests.run(...)               # checks it was never told about

verified_repair = legal and visible_pass and hidden_pass
```

Only all three together count as a repair.

## Step 16. Why there are hidden checks

If you know exactly which four numbers you are marked on, there is a shortcut: make those four
come out right and ignore everything else. The circuit would pass and still be wrong.

So we measure more than we tell: how much electricity it draws, whether it reports a difference
when both inputs are the same, how fast it can change its output, how far a reference drifts.

The limits are not our opinion. We take the **healthy circuit's own worst result** across the nine
conditions and allow twice that. The bar is set by what the real circuit actually achieves.

## Step 17. Proving every puzzle is solvable, before spending anything

This is the step that protects every number we report.

If we hand out a hundred puzzles and sixty are fixed, that is only a real score if all hundred
*could* be fixed. We once had eleven that were impossible for weeks, because one requirement had
been set from a family average instead of from that circuit's own healthy behaviour, and nobody
could ever meet it. Three findings we were about to report turned out to be wrong.

So now, before any real test, two fake solvers run over every puzzle.

**The perfect repairer** does no thinking. It opens our saved undo record and applies it. Then it
is graded exactly like a real attempt. **It must pass every single time.** If it fails, either the
puzzle is impossible or our grading is broken.

**The do-nothing** hands the broken circuit straight back. **It must fail every single time.** If
it passes, our grading is too soft.

Latest results:

| | perfect repairer | do-nothing |
|---|---|---|
| the new invisible-damage puzzles | 45 of 45 passed | 0 of 45 passed |
| the three-change puzzles | 24 of 24 passed | 0 of 24 passed |

Sixty-nine for sixty-nine, and zero for sixty-nine.

Both fake solvers are a few lines of code, so this costs nothing but computer time.

---

# The whole thing on one page

```
  pick circuits  ->  write down what "working" means
                 ->  prove each one works at all nine conditions
                            |
                            v
  make an edit   ->  save an undo record with fingerprints
                 ->  simulate
                 ->  won't run?  throw away
                     still fine? throw away
                     fails?      keep
                 ->  undo it, must come back identical and pass
                            |
                            v
  build a work folder with only what the assistant may see
                 ->  run it three ways: no testing / raw results / tidy results
                 ->  copy the answer out and grade it
                     runs + all visible requirements + hidden checks = repaired
                            |
                            v
  before any of that, prove every puzzle is solvable:
     the perfect repairer must pass everywhere
     the do-nothing must fail everywhere
```
