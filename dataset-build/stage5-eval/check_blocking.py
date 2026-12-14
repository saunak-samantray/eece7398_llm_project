#!/usr/bin/env python3
"""Exit 0 only if no model-attempt.started marker sits on a cell --resume would dispatch.

A marker on a dispatched cell makes runner.py:141 raise FatalRunError, which sets STOPPED
(runner.py:304) and locks one more row per pass. Markers on cells that are NOT dispatched
are real first-attempt records and must stay.
"""
import os, glob, sys
import adjudicate_markers as A

blocking = total = 0
for circ, cells in sorted(A.dispatched_cells().items()):
    root = '/var/tmp/trial2-rep-t2-%s-runs' % circ
    cs = set(cells)
    for m in glob.glob(os.path.join(root, '*', 'model-attempt.started')):
        total += 1
        p = os.path.basename(os.path.dirname(m)).split('__')
        if len(p) >= 3 and (p[1], p[2]) in cs:
            blocking += 1
            print('BLOCKING %s/%s/%s' % (circ, p[1], p[2]))
print('markers in trial-2 roots=%d blocking=%d' % (total, blocking))
sys.exit(1 if blocking else 0)
