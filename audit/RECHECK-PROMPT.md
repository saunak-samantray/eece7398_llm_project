# Recheck: what is left, and what did I get wrong?

Two jobs. The second one first, because a wrong finding is worse than a
missing one.

## Job 1 — audit my own audit

`audit/PROPOSAL-FIT.md` was written fast. Treat every sentence in it as a
claim to be verified, not as established fact. For each, find the evidence or
mark it unproven.

Specific things to distrust, because they were inferred rather than measured:

| claim | why it is suspect |
|---|---|
| "all 14 real Claude runs were on `lb_opamp_1_1`" | two run directories use the old naming with no circuit prefix; I assumed the circuit instead of reading it |
| "no `duplicate` operator exists" | I counted operators in *retained* instances. The generator may implement it and have it never survive the filter. Those are different statements |
| "stacks reach two, never three" | same error shape — read the generator, not the output |
| "cascode stages appear inside `lb_opamp_43_9`, `lb_opamp_47_9`, `fan_smc`" | grepped role text and matched by line number, never confirmed the circuit |
| "the audit was written against the Nov-27 status document" | phrasing resemblance, not proof. Either evidence it or soften it |
| "10/10 references pass all nine points" | quoted from the old audit, not re-measured here |
| moving `lb_opamp_47_9` + `bias_B1` is a legal re-split | needs: neither is ancestry-tied, neither was touched by a real agent run |

Rule: a claim that cannot be evidenced gets reworded or removed. Do not
defend a sentence because I wrote it. Correcting `PROPOSAL-FIT.md` in place is
the deliverable, with the corrections listed so they are visible.

Also re-check the earlier work this session touched — the per-fault
explanations, the role table, the schematics — for anything stated more
confidently than the evidence supports.

## Job 2 — the complete outstanding list

Everything still to be done before Dec 15, from every source:

- `audit/AUDIT-REPORT.md` — every PARTIAL and FAIL, all three sections
- `audit/PROPOSAL-FIT.md` — the corrected version
- the proposal's own deliverables list and work plan dates
- anything the dataset promises that is not yet true

For each item: what it is, whether it blocks the Dec 15 deliverable, and the
cheapest honest fix. Separate **must fix** (the deliverable is wrong or
missing without it) from **should fix** (it is a weakness we could instead
disclose) from **optional**.

Do not pad the list. An item that is already done does not belong on it.

## Output

`audit/WHATS-LEFT.md`, and corrections applied in place to
`audit/PROPOSAL-FIT.md`.
