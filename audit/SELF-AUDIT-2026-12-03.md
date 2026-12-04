# Self-audit, 2026-12-03

Run against the specification in `SELF-AUDIT-PROMPT.md`, which was written first. Every number
below was recomputed from primary data — the instance JSON, the result JSONL, the files in the
repository, the live remote — and not taken from any earlier message, commit, document or slide.

Prompted by a teammate's independent audit finding a defect in the agent feedback path that I had
missed, on a circuit I had been reporting results from.

---

## 1. What is wrong

### 1.1 The condition comparison I reported is void

I told the user, twice, that the running experiment showed the predicted ordering:

| `lb_opamp_47_9` | no testing | raw results | tidy results |
|---|---|---|---|
| as I reported it | 2/10 | 3/10 | 4/10 |

**It cannot mean what I said.** On `lb_opamp_47_9` the agent-facing wrapper asks the evaluator for
measurement key `1.89_27`; the evaluator's `--quick` path is hard-coded to `(1.8, 27)` and emits
`1.8_27`. The lookup misses. Conditions B and C print a failure with no numbers.

All three conditions on that circuit were therefore blind. 2, 3, 4 is noise between three identical
treatments, not a feedback effect. I reported a trend in the predicted direction without checking
whether the mechanism that was supposed to produce it had actually run.

Verified by execution, not by reading:

```
keys the --quick run actually emitted:  ['1.8_27']
the wrapper asks for:                   '1.89_27'
lookup result: MISSING
```

### 1.2 The defect affects three circuits, not one

The teammate's audit examined held-out circuits and found `lb_opamp_47_9`. Checking all ten:

| circuit | wrapper asks | evaluator emits | |
|---|---|---|---|
| `lb_opamp_33_7` | `1.89_27` | `1.8_27` | **broken** (development) |
| `lb_opamp_47_9` | `1.89_27` | `1.8_27` | **broken** (held out) |
| `lb_opamp_8_7` | `1.89_27` | `1.8_27` | **broken** (development) |
| the other seven | — | — | correct |

The static method was validated in both directions before being trusted: it predicts MISSING for
`lb_opamp_47_9` and FOUND for `filter_F2_tow_thomas` and `lb_opamp_43_9`, and running all three
evaluators confirms each prediction.

### 1.3 How much data it costs

| | rows affected | of |
|---|---|---|
| trial 1 | **22** | 156 |
| the stopped subtlety run | **27** | 60 |

**Trial 1's conclusion survives.** Dropping the dead rows leaves A 50/52, B 40/41, C 40/41 — still
three conditions at the ceiling, which is what trial 1 was reported as showing.

**The subtlety run's conclusion does not.** Of 60 clean rows, 33 are valid measurements, and only
**28 of those are subtle instances**, of which 2 verified. Broken down, the usable feedback
evidence is: `lb_opamp_43_9` A 0/11, B 0/6, C 0/1, and `lb_opamp_47_9` A 2/10. There is no usable
B-versus-C comparison in it at all.

### 1.4 What does survive, and it is worth keeping

Restricting to condition A, where the defect cannot apply because that condition has no simulator,
on the same circuit:

| condition A, `lb_opamp_47_9` | repaired |
|---|---|
| blatant damage, three faults | **5/5** |
| subtle damage | **2/21** |

Same condition, same circuit, same grader — only the damage differs. **The subtlety manipulation
works.** That is the one claim from the run that is not confounded, and it is the claim the dataset
extension was built to support.

### 1.5 Smaller corrections

| claim | measured | |
|---|---|---|
| repository had 29 commits | 35 at the time | wrong: hard-coded into an `echo`, never counted |
| median tokens, condition C: 42,197 | 42,197.5 | rounding |
| median wall, A 130 s / B 226 s | 131 s / 227 s | rounding |
| "3 of the 5 failures are timeouts" | 3 of 5 | **confirmed** — a 4th run timed out but still passed |
| experiment would cost ~$121 | tracking to ~$205 | estimate drawn from trial 1's cheaper tasks |

### 1.6 A disclosure problem that is mine

**129 of 153 instance names disclose the kind of fault**, and the builder puts the instance name in
the first line of the agent's task file. 24 of the 52 held-out instances additionally carry a
literal `* removed <component>` comment in the netlist the agent receives.

The teammate found this for the original dataset. The part that is mine: the subtle instances I
generated this week are named `sb4-subtle-2`, which discloses both that the fault is subtle and
that it has two parts. I built that leak and did not notice it.

---

## 2. What is right

Every item here could have failed and did not.

### 2.1 Dataset counts, recomputed from the instance JSON

| | claimed | measured |
|---|---|---|
| circuits | 10 | 10 |
| original retained instances | 84 | 84 |
| three-fault instances | 24 | 24 |
| subtle instances | 45 | 45 |
| total | 153 | 153 |
| candidates tried | 131 | 131 |
| rejected: will not simulate / still passes / duplicate | 26 / 17 / 4 | 26 / 17 / 4 |
| circuit split | 4 dev, 6 held out | 4, 6 |
| original instance split | 32 dev, 52 held out | 32, 52 |
| categories: structural / parameter / combined / connectivity | 30 / 23 / 16 / 15 | 30 / 23 / 16 / 15 |
| methods: rule-based / fuzzed / combined | 30 / 38 / 16 | 30 / 38 / 16 |
| subtle by fault count | 16 / 17 / 12 | 16 / 17 / 12 |

### 2.2 Reversibility, checked with an independent implementation

The patch engine was reimplemented inside the audit rather than imported, so a defect in
`patches.py` could not hide itself.

| | |
|---|---|
| instances checked | **153** |
| apply then reverse gives a byte-identical reference | **153/153** |
| stored case directory matches what the patch produces | **153/153** |
| patch errors, hash mismatches, missing case directories | 0, 0, 0 |

### 2.3 The subtle instances

| | |
|---|---|
| `symmetry_tell` recomputed from the reference and matching the stored value | **45/45** |
| every value recomputed as 0 — no edit breaks a matched pair | confirmed |
| chain parts cross-checked against the stored screen record as "harmless alone" | **70/70** |

### 2.4 The split obeys the ancestry rule

Derived from the netlists, not from a metadata field:

- `filter_F1_sallen_key_lp4` (development) embeds `SimpleOpAmp1_1` = `lb_opamp_1_1` (development)
- `filter_F2_tow_thomas` (held out) embeds `SimpleOpAmp43_9` = `lb_opamp_43_9` (held out)

No filter is in a different split from the amplifier it contains.

### 2.5 Trial 1

| | claimed | measured |
|---|---|---|
| runs | 156 | 156 |
| A / B / C | 50/52, 51/52, 50/52 | identical |
| total cost | $139.29 | $139.29 |
| cost A / B / C | $40.03 / $51.60 / $47.65 | identical |
| specification-overfitting cases | 0 | 0 |
| infrastructure failures | 0 | 0 |

**Verdicts rebuilt from the stored measurements, ignoring the stored verdict: 156/156 agree.** The
grader is internally consistent. This independently reproduces the teammate's equivalent finding.

### 2.6 The oracle

| | perfect repairer | do-nothing | infrastructure failures |
|---|---|---|---|
| 45 subtle instances | **45/45** | 0/45 | 0 |
| 24 three-fault instances | **24/24** | 0/24 | 0 |

Every task in the extension is solvable, and the grader rejects a non-repair.

### 2.7 Repository

| | |
|---|---|
| local and remote `main` | identical (`d06dc5e`) |
| uncommitted | 1 file, this audit's own specification |
| key-shaped secrets in tracked files | **0** |
| tracked `.env` / credentials files | **0** |
| home paths in `dataset-release/` | **0** |
| home paths in `trial1-runs/` | **0** |
| `runs/` still ignored | yes |

886 tracked files carry `/home/saunak/...`, all in generated simulator inputs and logs. Harmless
while the repository is private; it is in the committed history, so it would need a rewrite before
any switch to public.

---

## 3. The teammates' findings, reproduced independently

Derived here from primary data rather than cited.

| their finding | this audit |
|---|---|
| trial 1 is 151/156, A 50 / B 51 / C 50 of 52 | **agree**, exactly |
| all reconstructed verdicts agree with the saved flags | **agree** — 156/156 |
| nominal-key mismatch on `lb_opamp_47_9` | **agree**, and extended: 3 circuits, not 1 |
| 24 held-out tasks carry a deletion marker | **agree** — 24 of 52 |
| task titles disclose the fault category | **agree**, and it extends to my own instance names |

I disagree with none of it.

---

## 4. What this audit did not cover

- **The 153 instances were not re-simulated.** Reversibility is proved at the byte level; that the
  faulty netlist still fails a spec is taken from the stored measurement, not re-measured.
- **Seven of the ten evaluators were checked statically**, not by execution. The method was
  validated against three that were executed, in both directions, but a circuit whose evaluator
  departs from both known forms would be missed.
- **Repository visibility was not verified.** No API access here; private is the user's statement
  at creation time.
- **The two open pull requests were not tested.** PR #3 claims to fix both the key mismatch and the
  title disclosure, and claims nine remaining test failures. Neither claim is checked here.
- **The agent's actual tool use was not audited.** Per-call transcripts were not retained, so what
  the agent read or ran inside its workspace cannot be reconstructed.
- **No human rating has been done.** The proposal's explanation-validity endpoint needs two
  independent raters and a Cohen's kappa; that work has not started.

---

### Added 2026-12-04 — two of those gaps have since been closed

The audit ran across midnight, so its findings are dated 3 December and this note the 4th. Every
number in sections 1 to 3 was re-verified on 4 December and all 25 of them reproduced.

- **The two pull requests have now been tested here.** Both branches merge cleanly. PR #3's own
  suite passes 61/61. The older regression suite leaves 12 failures with both merged, not the 9
  its changelog states; one is a stale expectation about the tool list, and one about a hidden
  check needs its author.
- **The held-out instances have now been re-simulated** under the fixed harness, which closes the
  "not re-simulated" gap for the 45 held-out subtle and three-fault tasks: the perfect repairer
  verified 45/45 and the do-nothing 0/45, with no infrastructure errors. The 52 original held-out
  tasks and all 56 development tasks remain un-re-simulated.
- **A new finding, from that run:** the healthy `filter_F2_tow_thomas` reference measures
  0.019755 V on its hidden output-offset check against a 0.02 V limit — 1.2% of margin. The stated
  derivation rule (the reference's own worst value, doubled) would have given about 0.04 V, so that
  limit needs explaining before it is relied on.
  > **Retracted 4 December.** This finding was wrong in both halves, and it is a fifth instance of
  > the pattern named in section 5 below. 0.019755 is the *margin* printed by the acceptance log,
  > not the measurement; the reference measures **0.000245 V** and clears the limit by a factor of
  > 80. And the limit does follow a stated rule — `hidden_tests.FLOOR` sets an absolute 20 mV floor
  > for this quantity, with the reasoning written beside it, because doubling a near-zero worst
  > value gives a hair trigger. I asserted a number read off a log without opening the measurement
  > it summarised, which is exactly the shape the audit says to stop doing.

The other four gaps stand as written.

## 5. What the pattern in my errors looks like

Three of the four mistakes share one shape: **a number or a trend asserted before the thing that
would make it meaningful was checked.** The commit count came from a hard-coded string rather than
a count. The condition ordering was reported before verifying the feedback path was alive. The cost
estimate reused a rate from tasks of a different kind.

The dataset work, where every claim passes, is the work where a machine check existed and ran. The
claims that failed are the ones where I was the only check.
