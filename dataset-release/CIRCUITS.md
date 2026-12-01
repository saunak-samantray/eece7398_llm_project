# The circuits

Ten analog circuits across four families. Each passed every specification at all nine supply/temperature points before any fault was injected.

| circuit | family | split | devices | faults | what it is |
|---|---|---|---|---|---|
| [`bias_B1_beta_multiplier`](circuits/bias_B1_beta_multiplier/) | bias reference | held_out | 10 | 8 | A self-biased beta-multiplier current reference. |
| [`fan_smc`](circuits/fan_smc/) | multi stage opamp | held_out | 26 | 7 | A multi-stage amplifier with split-capacitor Miller compensation. |
| [`filter_F1_sallen_key_lp4`](circuits/filter_F1_sallen_key_lp4/) | active filter | development | 12 | 7 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`filter_F2_tow_thomas`](circuits/filter_F2_tow_thomas/) | active filter | held_out | 14 | 10 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`lb_opamp_1_1`](circuits/lb_opamp_1_1/) | two stage opamp | development | 9 | 9 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_33_7`](circuits/lb_opamp_33_7/) | two stage opamp | development | 17 | 7 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_43_9`](circuits/lb_opamp_43_9/) | two stage opamp | held_out | 20 | 11 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_47_9`](circuits/lb_opamp_47_9/) | two stage opamp | held_out | 24 | 11 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_8_7`](circuits/lb_opamp_8_7/) | two stage opamp | development | 9 | 9 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`ref_R1_bandgap`](circuits/ref_R1_bandgap/) | voltage reference | held_out | 39 | 5 | A bandgap voltage reference: a PTAT current summed against a base-emitter voltage to cancel temperature drift and hold an output voltage steady. |

## Why the split is drawn where it is

**4 designs (32 faults) development, 6 designs (52 faults) held out.** Results are reported on the held-out side; the development side is what prompts, budgets and tolerance bands were tuned against. Keeping the reported side the larger one is why it is split this way round.

The hard tier is split 9 development / 10 held out. That is deliberate: a feedback condition can only show its worth on a task that is not trivially solvable, so the harder instances belong on the side that gets measured.

Circuits that share a netlist cannot sit on opposite sides of the line, or the held-out set would not be held out:

- `filter_F1` embeds two copies of `lb_opamp_1_1`; all are **development**.
- `filter_F2` embeds three copies of `lb_opamp_43_9`; all are **held-out**.
- `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are exact complementary duals, checked by device census; both are **development**.

No group straddles the split. The split was redrawn on 30 November 2026, before any held-out run; `dataset-build/stage4-faults/circuits.py` records what moved and why.
