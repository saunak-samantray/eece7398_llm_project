# The circuits

Ten analog circuits across four families. Each passed every specification at all nine supply/temperature points before any fault was injected.

| circuit | family | devices | faults | what it is |
|---|---|---|---|---|
| [`bias_B1_beta_multiplier`](circuits/bias_B1_beta_multiplier/) | bias reference | 10 | 55 | A self-biased beta-multiplier current reference. |
| [`fan_smc`](circuits/fan_smc/) | multi stage opamp | 26 | 95 | A multi-stage amplifier with split-capacitor Miller compensation. |
| [`filter_F1_sallen_key_lp4`](circuits/filter_F1_sallen_key_lp4/) | active filter | 12 | 71 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`filter_F2_tow_thomas`](circuits/filter_F2_tow_thomas/) | active filter | 14 | 108 | An active RC filter: operational amplifiers plus a resistor/capacitor network whose values set the transfer function directly. |
| [`lb_opamp_1_1`](circuits/lb_opamp_1_1/) | two stage opamp | 9 | 66 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_33_7`](circuits/lb_opamp_33_7/) | two stage opamp | 17 | 60 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_43_9`](circuits/lb_opamp_43_9/) | two stage opamp | 20 | 92 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_47_9`](circuits/lb_opamp_47_9/) | two stage opamp | 24 | 88 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`lb_opamp_8_7`](circuits/lb_opamp_8_7/) | two stage opamp | 9 | 78 | A two-stage CMOS operational amplifier: a differential input pair drives a first gain stage, a second common-source stage drives the output, and a compensation capacitor between the two sets the dominant pole so the loop stays stable. |
| [`ref_R1_bandgap`](circuits/ref_R1_bandgap/) | voltage reference | 39 | 67 | A bandgap voltage reference: a PTAT current summed against a base-emitter voltage to cancel temperature drift and hold an output voltage steady. |

## Shared sub-circuits

Some circuits embed others, so they are not independent designs:

- `filter_F1` embeds two copies of `lb_opamp_1_1`.
- `filter_F2` embeds three copies of `lb_opamp_43_9`.
- `lb_opamp_1_1` (3 nfet / 5 pfet) and `lb_opamp_8_7` (5 nfet / 3 pfet) are exact complementary duals, checked by device census.
