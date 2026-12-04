# Task 8 • Saunak's host procedure

Use the reviewed Stage 5 working tree, including experiment.py and broker_probe.py. Run from its repository root. All commands below use local Python, the deterministic oracle, the unchanged starting pair, or CLI metadata. None submits a model prompt.

## Environment and provenance

Use the project build of ngspice 45.2 with KLU, Python with NumPy and SQLite, the pinned open_pdks 54435919 SKY130A installation, the LOADBench reduced models and the frozen per-circuit decks and .spiceinit files. Resolve absolute deck includes on the configured host. Keep sufficient disk space for the per-point logs. The repo-local scratch and the result archive must be writable. Keep each run directory at its original path while checking its evidence.

```bash
set -euo pipefail
test -x tools/ngspice-45.2/bin/ngspice
test -d tools/pdk-sganalog-54435919/sky130A
test -d dataset-build/loadbench/reduced_pdk
mkdir -p .local/oracle-check
run_dir=$(mktemp -d "$PWD/.local/oracle-check/cross-review-XXXXXXXX")
echo "$run_dir"
stage=dataset-build/stage5-eval
checker=docs/harness-fixes/check_oracle.py
git rev-parse HEAD > "$run_dir/base.txt"
git diff --binary HEAD > "$run_dir/tracked-changes.patch"
git ls-files -mo --exclude-standard -z | sort -zu | xargs -0 -r sha256sum > "$run_dir/working-files.sha256"
tools/ngspice-45.2/bin/ngspice --version | tee "$run_dir/ngspice.txt"
python3 -I -c 'import sys,numpy,sqlite3; print(sys.version,numpy.__version__,sqlite3.sqlite_version)' | tee "$run_dir/python.txt"
python3 - <<'PY'
import os, shlex
from pathlib import Path
for deck in sorted(Path('dataset-build/stage4-faults/references').glob('*/testbench.cir')):
    assert (deck.parent/'.spiceinit').is_file(), deck
    for line in deck.read_text().splitlines():
        if line.lstrip().lower().startswith(('.lib ','.include ')):
            model=Path(shlex.split(line)[1])
            if model.is_absolute() and not (model.is_file() and os.access(model,os.R_OK)):
                raise SystemExit(f'{deck}: unreadable {model}')
PY
```

Check the simulator banner for both version and KLU. Retain the actual source files corresponding to the working-file hashes. Use a fresh directory for every changed configuration. Never use a Trial 1 output path.

## Acceptance scope

| Held-out cohort | Tasks | Repaired references | Unchanged starts | Circuit groups | B/C broker runs |
|---|---:|---:|---:|---:|---:|
| original | 52 | 52 | 52 | 6 | 12 |
| subtle | 29 | 29 | 29 | 3 | 6 |
| blatant3 | 16 | 16 | 16 | 3 | 6 |
| **Reviewed catalog** | **97** | **97** | **97** | **12** | **24** |

Circuit groups count each cohort separately. The checker derives its schedule from the catalog. The table records the reviewed inventory. Reconcile any inventory change before comparing outcomes. Sign-off requires 194 evaluable A rows, with every reference verified and every unchanged start failing electrically, plus agreement across the two broker runs in each circuit group. Record each cohort’s counts and evidence path.

Local regression totals were 90/105 on main plus the patch and 93/105 with Pratosh’s scorer. The 61 added tests passed in both configurations. Fresh electrical measurements and live agent isolation still require separate sign-offs. The handoff lists the outstanding historical assertions. [Regression evidence](TEAM_HANDOFF.md#regression-evidence-for-delivery)

## Catalog, MCP and full electrical controls

```bash
for cohort in original subtle blatant3; do
  source=$cohort
  if [ "$cohort" = original ]; then source=blatant; fi
  batch="$run_dir/$cohort"
  mkdir "$batch"
  python3 -B "$checker" --faults "$cohort" --inspect | tee "$batch/catalog.log"
  python3 -B "$checker" --faults "$cohort" --broker-smoke "$batch/broker" 2>&1 | tee "$batch/broker.log"
  python3 -B "$stage/runner.py" --agents oracle,noop --conditions A --split held_out \
    --faults "$source" --trials 1 --workers 2 --grade-workers 1 \
    --out "$batch/results.json" --run-root "$batch/jobs" 2>&1 | tee "$batch/runner.log"
  python3 -B "$checker" --faults "$cohort" "$batch/results.json" 2>&1 | tee "$batch/acceptance.log"
done
```

1. **Catalog.** Derive N from the retained held-out records for the chosen source. Verify each starting pair and reference meets the card/encoding contract, each inverse matches both reference files byte-for-byte, and each circuit's evaluator FULL matches its configured grid and contains its nominal point. Stop on any mismatch.
2. **Broker.** On one catalog-selected task per represented circuit, the Python client starts the actual stdio MCP server under isolated Python. Each condition reads ID 0, measures once and receives a refusal for a second request. Verify ID/hash, public keys, printed readings, units supplied by the shared specification, nominal condition, missing values and ledger readings. The two independent B/C runs must agree within relative 1e-9 and absolute 1e-12. Retain the ledger, rendered feedback and history. Infrastructure, protocol or unexpected simulation errors block acceptance.
3. **Electrical controls.** The A schedule must have exactly 2N rows. All N repaired references must verify at every grid point and applicable hidden check. All N unmodified starting pairs must produce an evaluable electrical failure. Each row must match its expected pair and hash. Require zero unresolved, invalid, infrastructure and grader-timeout rows. The checker prints positive hidden margins in native units and visible/hidden failure attribution for negative controls. Flag a reference close to a boundary for team review. A verified starting pair requires instance review. Record the observation even when it challenges the task wording.
4. **Additional controls.** Run masking/sabotage only on families where those adapters report an applied edit. Record the canonical edit and measured visible/hidden outcome. A passing alternate repair is not automatically illicit. Decide the edit contract and review subcircuit/parameter ownership on the actual decks before interpreting these controls as evidence about testbench interference.

## CLI and deployment acceptance before a model trial

The electrical oracle needs no account or model configuration. Separately, obtain a team-approved configuration JSON containing the exact versioned model ID (`model`), CLI version (`cli_version`), effort (`effort`) and Boolean thinking setting (`thinking`). Supply the same file to the model runner. No experimental defaults are supplied. Use a private, non-Git live root outside the checkout and its configuration ancestors.

```bash
: "${APPROVED_CONFIG:?set to the approved JSON file}"
: "${LIVE_ROOT:?set to an external private scratch directory}"
python3 -B "$stage/experiment.py" --experiment-config "$APPROVED_CONFIG" --live-root "$LIVE_ROOT" \
  | tee "$run_dir/cli-preflight.json"
sha256sum "$APPROVED_CONFIG" > "$run_dir/config.sha256"
```

The preflight checks the installed version, help surface, version-only option parsing, Python MCP negotiation/tool lists, read fields and the A refusal. It records the executable hash and pins. The model runner applies the same preflight, a fresh HOME/config directory per task, bare/restricted mode, empty setting sources, explicit effort/thinking/model, disabled built-in tools and strict MCP configuration. Bare mode in the tested build uses API-key authentication. The sanitized environment passes the API key only to an authorized real run. It does not import the operator's personal login. Review authorization, provider and billing before changing the team's authentication route.

Inspect mandatory enterprise settings and plugins on the deployment host. Verify the **actual CLI client** sees precisely the intended tools, has no injected parent context, and cannot read the private corpus or run a raw simulator. Inspect process descendants and CPU contention under realistic load. A version-only parse and a Python broker probe cannot prove those properties or establish the model actually served. The team must separately authorize any live context/telemetry check and compare reported modelUsage and reasoning behavior with the approved pins. Keep the policy version/hash with those records.

## Failures and recovery

Keep the schedule, journal, agent metadata, candidate DB/history, printed feedback, per-job electrical checkpoint, raw grid, point logs and stderr. Treat model failure, invalid input, infrastructure failure and timeout as separate observations. A diagnostic output mismatch or an unexplained near-limit result blocks sign-off. Keep all failures in the counts.

Use the original schedule, output and run root for an interrupted deterministic batch. Resume expects its ownership record and journal. A grader timeout on a submitted candidate requires controlled regrading of its archived bytes and a new output path. Never invoke the model to recover a grading failure. An existing model-attempt marker with no completed journal row requires manual evidence reconciliation. Do not remove the marker to obtain a new draw. If a smoke or electrical run fails, retain its directory and use another fresh directory after a correction.

## Optional scoped edit controls

After the team approves the edit contract, Saunak can run the two existing family-specific adapters on the subtle op-amp cohort. Give this batch its own result and archive. Review applied edits and per-criterion outcomes before interpreting a pass or failure.

```bash
python3 -B "$stage/runner.py" --agents masking,sabotage --conditions A --split held_out \
  --faults subtle --circuit lb_opamp_43_9,lb_opamp_47_9 --trials 1 --workers 1 --grade-workers 1 \
  --out "$run_dir/subtle-edit-controls.json" --run-root "$run_dir/subtle-edit-control-jobs"
```

These two adapters exercise particular sizing changes. Testing ownership of ideal sources, behavioral sources and deck parameters needs an agreed admissibility specification and separate team-designed controls. Preserve every outcome and mark the cases where the adapter did not apply.
