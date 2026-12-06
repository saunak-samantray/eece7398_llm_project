"""The one definition of how hard a fault is.

It lived inside freeze.py, which does its work at import time, so nothing else could
import it. release-build/build.py therefore read inst['difficulty'] and trusted that
freeze.py had already run - and 608 of 692 retained instances carry no such field
until it does. Running the release build first crashed on the first expanded instance.

Two inputs, both optional, because the cohorts do not share one schema:
  failing_specs   - every cohort has this
  metrics_nominal - only the cohorts that record a grid (subtle and combined3 do not,
                    they keep margins_nominal instead), so the dead-amplifier shortcut
                    simply does not fire for them. That is correct: a subtle fault is
                    by construction not a grossly dead circuit.
"""

def difficulty(i):
    f = i.get('failing_specs') or []
    m = i.get('metrics_nominal') or {}
    g = m.get('gain_dB')
    if g is not None and g < 0: return 'easy'      # amplifier is grossly dead
    n_spec = len(f)
    if n_spec <= 1: return 'hard'                  # one failing number is the least to go on
    return 'easy' if n_spec >= 4 else 'medium'
