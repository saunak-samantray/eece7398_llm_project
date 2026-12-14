#!/usr/bin/env python3
"""Banked (non-compromised) rows per circuit -- the number that must move."""
import glob, os, json, sys
import runner
tot = dis = 0
for j in sorted(glob.glob('trial2-rep-*.json.jsonl')):
    circ = os.path.basename(j)[len('trial2-rep-'):-len('.json.jsonl')]
    last = {}
    for ln in open(j):
        ln = ln.strip()
        if ln:
            r = json.loads(ln); last[(r.get('instance'), r.get('condition'))] = r
    d = sum(1 for v in last.values() if runner._compromised(v))
    b = len(last) - d
    tot += b; dis += d
    print('%-32s banked=%-3d still_retryable=%d' % (circ, b, d))
print('TOTAL banked=%d of 228   still_retryable=%d' % (tot, dis))
