# The circuits

Ten analog circuits across four families. Each passed every specification at all nine supply/temperature points before any fault was injected.

| circuit | family | split | devices | faults | what it is |
|---|---|---|---|---|---|
| [`bias_B1_beta_multiplier`](circuits/bias_B1_beta_multiplier/) | bias reference | development | 10 | 8 | A self-biased beta-multiplier current reference. |
| [`fan_smc`](circuits/fan_smc/) | multi stage opamp | held_out | 26 | 7 | A multi-stage amplifier with split-capacitor Miller compensation. |
| [`filter_F1_sallen_key_lp4`](circuits/filter_F1_sallen_key_lp4/) | active filter | development | 12 | 7 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`filter_F2_tow_thomas`](circuits/filter_F2_tow_thomas/) | active filter | held_out | 14 | 10 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`lb_opamp_1_1`](circuits/lb_opamp_1_1/) | two stage opamp | development | 9 | 9 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_33_7`](circuits/lb_opamp_33_7/) | two stage opamp | development | 17 | 7 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_43_9`](circuits/lb_opamp_43_9/) | two stage opamp | held_out | 20 | 11 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_47_9`](circuits/lb_opamp_47_9/) | two stage opamp | development | 24 | 11 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_8_7`](circuits/lb_opamp_8_7/) | two stage opamp | development | 9 | 9 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`ref_R1_bandgap`](circuits/ref_R1_bandgap/) | voltage reference | held_out | 39 | 5 | A bandgap voltage reference: a PTAT current summed against a base-emitter voltage to cancel temperature drift and hold an output voltage steady. |

## Why the split is drawn where it is

Circuits that share a netlist cannot sit on opposite sides of the development/held-out line, or the held-out set would not be held out:

- `filter_F1` embeds two copies of `lb_opamp_1_1`; both are **development**.
- `filter_F2` embeds three copies of `lb_opamp_43_9`; both are **held-out**.
- `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are exact complementary duals, checked by device census; both are **development**.

No group straddles the split.
