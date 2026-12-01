# Full project audit — prompt

Goal: check the project against its own proposal, line by line, with evidence.
No claim is accepted because a document asserts it. Every claim is either
confirmed by running something, or marked NOT VERIFIED.

## Rules

1. A claim is PASS only if a command I ran produced the evidence.
2. A claim is FAIL if evidence contradicts it.
3. A claim is PARTIAL if some of it holds and some does not — say which part.
4. A claim is NOT VERIFIABLE HERE if it needs people, money, or time I do not have
   (team roles, Cohen's kappa, repeated trials). Say so; do not guess.
5. Numbers get recomputed, never copied from a manifest or a markdown file.
   The manifest is a claim too.
6. Report in plain words. No jargon where a short word works.

## Claims extracted from the two PDFs

### A. Part 1 — the dataset (required by the course topic)

| # | Claim | Source | How to check |
|---|---|---|---|
| A1 | 8-12 reference designs | proposal II.A | count directories in references/ |
| A2 | Four families: active filters, multi-stage amps, two-stage op-amp, bias/reference | proposal II.A | read family field of each circuit |
| A3 | Sources: Sizing Benchmark Suite + SGAnalog primary, LOADBench for extra multi-stage | proposal II.A | read provenance of each circuit |
| A4 | Every reference passes electrical verification before fault injection | proposal II.A | re-simulate all 10 references over the full grid |
| A5 | References pass at nominal AND at small supply/temperature variations | proposal II.A | confirm the grid is 3 supplies x 3 temperatures |
| A6 | Three fault categories: connectivity, structural, parameter | topic + II.B | count by category |
| A7 | Combined faults follow once single faults validated | proposal II.B | search for any multi-fault instance |
| A8 | Seeded generator | proposal II.B | find the seed in code; run twice, compare |
| A9 | Fuzzer is netlist-aware (real devices, real nodes) | proposal II.B | read the fuzzer |
| A10 | ~3 rule-based + 2-3 fuzzed verified faults per design | proposal II.B | retained per design per method |
| A11 | Every mutation stored as a reversible JSON patch | proposal II.B | apply+reverse all, compare SHA-256 |
| A12 | Each retained instance starts from a passing reference | proposal II.B | A4 covers this |
| A13 | Each retained instance measurably fails after mutation | proposal II.B | re-check failing specs from stored metrics |
| A14 | Each retained instance recovers a passing circuit when reversed | proposal II.B | re-simulate a reversed sample |
| A15 | Each retained instance is distinct | proposal II.B | look for duplicate (category,target) pairs |
| A16 | Rejections recorded with reasons, incl. parse/convergence failures | proposal II.B | count rejected records and their reasons |
| A17 | Acceptance rate recorded per generation method | proposal II.B | read it from the manifest AND recompute |
| A18 | Instance record stores the full field list | proposal II.C | check every required field on every instance |
| A19 | Agent-visible inputs separated from reference/patch/verifier | proposal II.C | check what a built task directory contains |
| A20 | Split: development about one-third, held-out about two-thirds | proposal II.C | count designs and instances per split |
| A21 | No variants of one design cross the split | proposal II.C | check ancestry groups |
| A22 | Dataset analysis covers coverage, categories, yield, recoverability, limits | Part 1 del. 3 | read the analysis, confirm each section exists |

### B. Part 2 Option A — the evaluation

| # | Claim | Source | How to check |
|---|---|---|---|
| B1 | Runner invokes Claude Code non-interactively in a fresh directory | proposal III.A | read the runner |
| B2 | Protected files unavailable to the agent | proposal III.A | list a built workspace |
| B3 | Grader re-simulates a clean copy outside the agent workspace | proposal III.A | read the grader |
| B4 | Hidden suite authored separately, outside agent workspace | proposal III.A | read hidden_tests.py |
| B5 | Hidden suite frozen before any agent run | proposal III.A | check file dates vs run dates |
| B6 | Hidden suite uses stimuli no feedback condition exposes | proposal III.A | compare hidden tests to visible specs |
| B7 | Every reference passes the hidden suite | proposal III.A | run hidden tests on all 10 references |
| B8 | Three conditions A/B/C as defined | proposal III.B | read task_builder and simulate |
| B9 | Condition A uses exactly zero simulation calls | proposal III.B | confirm the tool is withheld |
| B10 | B and C: at most 1 sim per candidate, 5 per task | proposal III.B | read the budget code |
| B11 | B and C get the same observations, different format only | proposal III.B | compare the two output paths |
| B12 | Neither B nor C reveals fault location or hidden tests | proposal III.B | inspect what is printed |
| B13 | Same time budget, calibrated on dev pilots, frozen before held-out | proposal III.B | find the calibration record |
| B14 | Agent emits a structured diagnosis before each edit | proposal III.C | read the task contract |
| B15 | Diagnosis scored 4 ways incl. Cohen's kappa | proposal III.C | find the scoring code |
| B16 | Primary metric: verified repair = legal + visible + hidden | proposal III.D | read the grader |
| B17 | Failures stay in the denominator | proposal III.D | read the runner's accounting |
| B18 | Results by family, category, method, difficulty | proposal III.D | find the aggregation |
| B19 | Logs model id, date, version, prompts, settings, final circuits | proposal III.D | read results.json |
| B20 | One full 3-condition evaluation, then repeated trials | proposal III.D | count real agent runs |

### C. Submission

| # | Claim | Source | How to check |
|---|---|---|---|
| C1 | GitHub repository | topic, Overall | is it a git repo? |
| C2 | README: structure, how to run, where dataset and results are | topic, Overall | does it exist and cover those? |
| C3 | Enough to reproduce the verification | topic, Overall | can the pipeline run from a clean copy? |
| C4 | Proprietary dependencies documented | topic, Overall | look for that note |
| C5 | IEEE-format report | proposal IV | does a draft exist? |

### D. Schedule (proposal IV)

| Window | Promised | Check |
|---|---|---|
| Nov 13-22 | references, specs, injection, fuzzing, split | done? |
| Nov 23-30 | runner, hidden suite, grader, pilots, frozen settings | done? |
| Dec 1-8 | held-out experiments, diagnosis scoring, analysis | started? |
| Dec 9/11 | presentation | exists? |
| Dec 15 | report + repo | exists? |

## Output

One table, every claim, one of PASS / FAIL / PARTIAL / NOT VERIFIABLE, with the
evidence in one short line. Then a plain-words summary: what is real, what is
missing, what would break if a stranger cloned the repo today.
