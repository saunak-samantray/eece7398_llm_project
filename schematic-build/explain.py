#!/usr/bin/env python3
"""What each circuit does, written against its netlist.

Hand-written, one entry per circuit. Every device name, net name and connection stated
here was read off `reference/dut.spice`; nothing is inferred from the circuit's title.
Device sizes and matched-pair groupings are not written here at all -- they are pulled
from the netlist and the parameter file when the page is built, so they cannot drift.
"""

OPAMP_COMMON = """
All five op-amps here come from LOADBench, and they share one skeleton: a current into
`ibias` is turned into a gate voltage by a diode-connected device, that voltage biases a
tail current source, the tail feeds a differential pair, the pair drives a current-mirror
load that turns the differential signal into a single-ended one at `outFirstStage`, and a
common-source second stage drives `out`. `Capacitor2` runs from `outFirstStage` to `out`:
it is the Miller capacitor, and it is what makes the amplifier stable in feedback.

What differs between them is how much is stacked. A plain pair and a plain mirror give
moderate gain; cascoding the tail, the load, or both raises the gain and costs headroom.
That is why the gain limits in this dataset range from 38 dB to 75 dB across circuits
that look, at a glance, like the same amplifier.
"""

EXPLAIN = {}

EXPLAIN['lb_opamp_1_1'] = dict(
  oneline="Two-stage Miller-compensated op-amp with a PMOS input pair.",
  body="""
**Bias.** An external current pulled out of `ibias` flows through
`XDiodeTransistorPmos2`, a PMOS wired as a diode. The gate voltage this creates is the
circuit's bias reference, and it is shared by `XNormalTransistorPmos8` and
`XNormalTransistorPmos5` -- so one external current sets both the first-stage tail
current and the output-stage pull-up current.

**First stage.** `XNormalTransistorPmos8` sources the tail current into
`FirstStageYsourceTransconductance`. The differential pair `XNormalTransistorPmos7`
(gate `in1`) and `XNormalTransistorPmos6` (gate `in2`) sit on that node and split the
tail current according to the input difference. Their drains land on an NMOS current
mirror: `XDiodeTransistorNmos1` is the diode side, `XNormalTransistorNmos4` the output
side. The mirror folds both halves of the differential signal into one node,
`outFirstStage`.

**Second stage.** `outFirstStage` drives the gate of `XNormalTransistorNmos3`, a common
-source NMOS, with `XNormalTransistorPmos5` acting as its current-source load. The
output is `out`.

**Compensation.** `Capacitor2` bridges `outFirstStage` and `out`. It splits the two
poles apart -- pulling the first-stage pole down and pushing the output pole up -- which
is what buys the phase margin that `pm_deg` measures.

**What the specs are watching.** `gain_dB` is the product of the two stages' gains, so
it moves if anything changes the current in either. `ugf_Hz` is set by the input pair's
transconductance divided by `Capacitor2`, which is why the pair's width and the
capacitor value are the two most direct handles on it. `pm_deg` fails when the output
pole moves in without the compensation following. `swing_V` depends on the output
devices staying in saturation.
""")

EXPLAIN['lb_opamp_8_7'] = dict(
  oneline="The same two-stage amplifier built the other way up: NMOS input pair, PMOS mirror load.",
  body="""
**Bias.** `XDiodeTransistorNmos1` is the diode-connected NMOS that turns the `ibias`
current into a gate voltage, and it biases both `XNormalTransistorNmos6` (the tail) and
`XNormalTransistorNmos3` (the output pull-down).

**First stage.** `XNormalTransistorNmos6` sinks the tail current from
`FirstStageYsourceTransconductance`. The NMOS pair is `XNormalTransistorNmos5` (gate
`in1`) and `XNormalTransistorNmos4` (gate `in2`). The load is a PMOS mirror:
`XDiodeTransistorPmos2` on the diode side, `XNormalTransistorPmos8` on the output side,
meeting the signal at `outFirstStage`.

**Second stage.** `XNormalTransistorPmos7` is the common-source device this time, pulling
`out` up, with `XNormalTransistorNmos3` as the current-source load pulling down.

**Why it is here.** It is the mirror image of `lb_opamp_1_1`: same topology, opposite
polarity. An agent that has learned "the input pair is PMOS" from one circuit gets that
assumption tested by the other.
""")

EXPLAIN['lb_opamp_33_7'] = dict(
  oneline="Two-stage op-amp with an NMOS pair, a cascoded tail and a cascoded load.",
  body="""
**Bias.** `XDiodeTransistorNmos1` takes the `ibias` current. Three separate bias strings
hang off it, each a PMOS over an NMOS: `XDiodeTransistorPmos3` over
`XNormalTransistorNmos6` makes `inputVoltageBiasXXpXX1`; `XDiodeTransistorPmos4` over
`XNormalTransistorNmos9` makes `outVoltageBiasXXpXX0`; and `XNormalTransistorPmos15`
over `XDiodeTransistorNmos2` makes `outVoltageBiasXXnXX1`. Those three voltages are what
bias the cascodes.

**Tail.** The tail is two devices deep: `XNormalTransistorNmos12` sits on top of
`XNormalTransistorNmos11`, meeting at `FirstStageYinnerStageBias`. Stacking the tail
raises its output resistance, which is one of the things that raises the stage gain.

**First stage.** The NMOS pair is `XNormalTransistorNmos10` (gate `in1`) and
`XNormalTransistorNmos8` (gate `in2`). The load on the `in1` side is the diode
`XDiodeTransistorPmos5`; on the `in2` side it is a PMOS cascode,
`XNormalTransistorPmos16` over `XNormalTransistorPmos14`, meeting at
`FirstStageYinnerTransistorStack2Load1`. The single-ended output is `outFirstStage`.

**Second stage.** `XNormalTransistorPmos13` drives `out` against
`XNormalTransistorNmos7`.

**What the stacking costs.** Every device in a stack needs its own saturation voltage,
so the headroom left for `swing_V` is smaller here than in the plain two-stage designs.
""")

EXPLAIN['lb_opamp_43_9'] = dict(
  oneline="Two-stage op-amp whose first stage is a folded cascode; the highest-gain circuit here.",
  body="""
**Bias.** `XDiodeTransistorPmos5` receives `ibias`. Two bias branches follow:
`XNormalTransistorPmos16` over `XDiodeTransistorNmos2` over `XNormalTransistorNmos12`
generates `outInputVoltageBiasXXnXX1`, and `XNormalTransistorPmos13` over
`XDiodeTransistorNmos1` over `XDiodeTransistorNmos4` generates `inputVoltageBiasXXnXX2`
and `outSourceVoltageBiasXXnXX2`.

**First stage.** `XNormalTransistorPmos19` is the tail. The PMOS pair
`XNormalTransistorPmos17` (`in1`) and `XNormalTransistorPmos18` (`in2`) drops its drain
current into `FirstStageYsourceGCC1` and `FirstStageYsourceGCC2`. Those two nodes are
not the stage output: each one is also the drain of a current sink
(`XNormalTransistorNmos10`, `XNormalTransistorNmos11`) and the source of an NMOS cascode
(`XNormalTransistorNmos9`, `XNormalTransistorNmos8`). The signal current is folded up
through those cascodes into `FirstStageYout1` and `outFirstStage`, where
`XDiodeTransistorPmos6` and `XNormalTransistorPmos15` act as the mirror load.

**Second stage.** `XNormalTransistorPmos14` drives `out`, loaded by
`XNormalTransistorNmos7` stacked on `XDiodeTransistorNmos3`.

**Why the gain is 75 dB.** Folding puts a cascode in series with the signal path without
spending the input pair's headroom, so the first-stage output resistance -- and with it
the gain -- is much higher than in a plain mirror-loaded stage.
""")

EXPLAIN['lb_opamp_47_9'] = dict(
  oneline="Folded-cascode first stage with a cascoded PMOS load as well; the deepest stack here.",
  body="""
**Bias.** `XDiodeTransistorPmos5` takes `ibias`. Three bias strings follow it:
`XNormalTransistorPmos15`/`XDiodeTransistorNmos2`/`XNormalTransistorNmos13` for
`inputVoltageBiasXXnXX1`, `XNormalTransistorPmos14`/`XDiodeTransistorNmos1`/
`XDiodeTransistorNmos4` for `inputVoltageBiasXXnXX2`, and `XDiodeTransistorPmos6` over
`XNormalTransistorNmos7` for `inputVoltageBiasXXpXX1`.

**First stage.** As in `lb_opamp_43_9`, the PMOS pair `XNormalTransistorPmos21` (`in1`)
and `XNormalTransistorPmos22` (`in2`) is folded into the cascodes
`XNormalTransistorNmos10` and `XNormalTransistorNmos9`, sitting over the sinks
`XNormalTransistorNmos11` and `XNormalTransistorNmos12`. The difference is the load:
instead of a simple diode and mirror, each side carries a PMOS cascode --
`XNormalTransistorPmos19` over `XNormalTransistorPmos18`, and `XNormalTransistorPmos20`
over `XNormalTransistorPmos17`.

**Second stage.** `XNormalTransistorPmos16` drives `out` against
`XNormalTransistorNmos8` over `XDiodeTransistorNmos3`.

**The trade.** This is the widest schematic of the five and the one with the highest
`ugf_Hz` limit. Almost every device sits in a stack, so almost every connectivity fault
has somewhere to break a bias chain rather than a signal path -- which makes the symptom
further from the cause.
""")

EXPLAIN['bias_B1_beta_multiplier'] = dict(
  oneline="A self-biased current reference: it makes a current that barely depends on the supply.",
  body="""
**The idea.** A beta multiplier does not copy a current from anywhere -- it finds its own.
`XM3` and `XM4` form a PMOS mirror from `vdd`, which forces the two branches to carry the
same current. The two branches are then made deliberately unequal: `XM1` is a plain
diode-connected NMOS, while `XM2` is four of the same device in parallel (`m=4`) with a
resistor string under its source.

Equal current through a 1x device and a 4x device needs different gate-source voltages.
Both gates are on `vbn`, so that difference has to appear across the resistors
`XR0`, `XR1` and `XR2` in series from `sR` to ground. The circuit settles at the one
current where that is true. Because the balance is between a device ratio and a resistor,
not between a current and the supply, the result is nearly supply-independent -- and
that is exactly what `iout1_A` checks across three supply voltages.

**Start-up.** This balance has a second solution: everything off, nothing conducting.
`Rkick`, a 3 MOhm resistor from `vdd` to `vbn`, leaks a tiny current into the NMOS gates so
the circuit always leaves the dead state. It carries almost no current once running.

**Outputs.** `XMo1` and `XMo2` copy the branch current out. `XMo2` is `m=2`, so it should
deliver twice `XMo1`; `mirror_ratio` is the spec that checks it did.

**Where it is fragile.** The current is set by a ratio and a resistance, so the resistor
string and the `m=4` on `XM2` are the two things the reference cannot survive losing.
Removing `XM1` removes the diode the whole loop is referenced to.
""")

EXPLAIN['ref_R1_bandgap'] = dict(
  oneline="A bandgap voltage reference: about 1.16 V, held steady from -40 to 125 degrees C.",
  body="""
**The idea.** Two things in silicon drift with temperature in opposite directions. The
base-emitter voltage of a bipolar transistor falls as it gets hotter. The *difference*
between two base-emitter voltages, when the two devices run the same current at different
emitter areas, rises in exact proportion to absolute temperature. Add the right amount of
the second to the first and the drift cancels.

**The ratio.** `XQ1` is one PNP. `XQ2_0` through `XQ2_7` are eight identical PNPs wired
in parallel, so that side has eight times the emitter area. The eight are drawn as the
array they are; electrically they are one 8x device.

**Forcing equal currents.** `xmp1`, `xmp2` and `xmp3` are a PMOS mirror, so the branches
carry matched currents. `xmn1` and `xmn2` hold the two branch voltages equal. With equal
currents and an 8:1 area ratio, the base-emitter difference appears across `Xra0` and
`Xra1`, so the current through them rises with temperature.

**Summing.** The mirror copies that same current into the output branch, where it flows
through the twelve-resistor ladder `Xrb0` to `Xrb11` and then into `XQ3`. The voltage at
`vref` is `XQ3`'s falling base-emitter voltage plus the rising drop down the ladder. The
ladder length is what sets the balance -- and it is why a single changed resistor in that
chain moves `vref_V` directly.

**Start-up.** `xmp4`, `xmp5`, `xmn3` and `xmn4` form a detector that pushes current into
the core through `xmp6` when everything is off, then stops mattering.

**The zero-volt sources.** `vid1` to `vid5` are 0 V sources. They add nothing
electrically; they exist so the testbench can measure the current flowing through that
point. They are drawn because they are in the netlist and an agent has to recognise them
for what they are.
""")

EXPLAIN['fan_smc'] = dict(
  oneline="A three-stage operational transconductance amplifier with a single Miller capacitor.",
  body="""
**Bias fan-out.** `I0` pushes the reference current into `xm0`, a diode-connected PMOS.
The gate voltage it makes, `net013`, is shared by `xm4` (the tail), `xm7`, `xm3`, `xm2`
and `xm1` -- one current setting five branches. `VB3` and `VB4`, the cascode gate
voltages, come from the strings `xm3`/`xm14`, `xm1`/`xm12`/`xm17` and `xm2`/`xm13`/`xm18`.

**First stage.** `xm4` sources the tail into `net31`. The PMOS input pair is `xm8`
(`VINN`) and `xm9` (`VINP`). Their drains, `DM_2` and `net063`, are each also the drain
of a current sink (`xm19`, `xm20`) and the source of an NMOS cascode (`xm15`, `xm16`) --
the folded-cascode arrangement. `xm15` lands on `VOUTN`, which `xm5` diode-loads and `xm6`
mirrors onto `net050`, so the differential signal arrives single-ended at `net050`.

**Second and third stages.** `net050` drives the output PMOS `xm11` directly. It also
goes the long way round to the output NMOS: through `xm10` into `net043`, which `xm21`
diode-loads, then through `xm22` into `net049`, which `xm7` loads as a current source, and
finally into the gate of `xm23`. The output `VOUT` sits between `xm11` and `xm23`.

**Compensation.** `C0`, from `net050` to `VOUT`, is the single Miller capacitor that gives
the topology its name. With three stages and one capacitor, `pm_deg` is the spec that
notices first when anything in the chain moves.

**A detail worth knowing.** This netlist writes its ports in lower case (`vdda`, `gnda`,
`vout`) and its device terminals in upper case (`VDDA`, `GNDA`, `VOUT`). SPICE does not
care; both spellings are the same net. Any tool that reads this file and treats names as
case-sensitive will draw a supply rail that connects to nothing.
""")

EXPLAIN['filter_F1_sallen_key_lp4'] = dict(
  oneline="A fourth-order Sallen-Key low-pass filter with a 1 MHz corner, built from two identical sections.",
  body="""
**Shape.** Two second-order Sallen-Key sections in series make a fourth-order filter.
Each section is two resistors in the signal path, one capacitor to ground, one capacitor
wrapped around the amplifier, and an op-amp wired as a unity-gain buffer.

**Section one.** The signal enters at `in` through `R1a` to `s1a`, then through `R1b` to
`s1b`. `C1g` holds `s1b` to ground. `s1b` drives the amplifier's non-inverting input, and
`XA1`'s output `o1` is tied straight back to its own inverting input -- a buffer with a
gain of exactly one. `C1f` is the part that makes it second-order: it feeds the output
back to `s1a`, the junction between the two resistors. At low frequency that feedback does
nothing; near the corner it lifts the response and sets the section's Q.

**Section two.** `R2a`, `R2b`, `C2g`, `C2f` and `XA2` repeat the arrangement, starting
from `o1` and ending at `o2`. The two sections carry different capacitor values -- that is
what gives the pair of sections two different Qs and so a flat fourth-order response
rather than a lumpy one.

**Bias.** `Ib_A1` and `Ib_A2` supply the `ibias` current each op-amp block needs.

**What the specs are watching.** `gain_10k_dB` checks the passband is flat and unity at
10 kHz; `f3dB_Hz` checks the corner is where the design equations put it; `att_5M_dB`
checks the stopband falls at the fourth-order rate. Because the response is set directly
by resistor and capacitor values, a single wrong passive moves a spec immediately -- there
is no feedback loop to hide it.

**The amplifier inside.** `XA1` and `XA2` are two instances of the same op-amp block,
which is the netlist of `lb_opamp_1_1`. A fault injected inside that block is present in
both instances at once.
""")

EXPLAIN['filter_F2_tow_thomas'] = dict(
  oneline="A Tow-Thomas biquad: a resonant second-order section built from three op-amps.",
  body="""
**Shape.** The Tow-Thomas biquad is a loop of three amplifiers: a lossy integrator, a
clean integrator, and an inverter that closes the loop with the right sign.

**The loop.** `XA1` is the lossy integrator. Its inverting input `n1` is the summing
node: `Rin` brings the input in, `C1` is the integrating capacitor around it, and `Rq1`
sits in parallel with `C1` -- that resistor is the loss, and its value is what sets `q`.
`XA1`'s output `o1` feeds `R2` into `XA2`, a plain inverting integrator with `C2` around
it, whose output `o2` is the second state of the system. `XA3` with `R3` and `R4` is a
unity-gain inverter, and its output `o3` returns through `Rf` to `n1`, closing the loop.

**The reference.** All three non-inverting inputs sit on `vcm`. With a single supply the
signal has to swing about some mid-rail voltage, and `vcm` is it.

**Bias.** `Ib_A1`, `Ib_A2` and `Ib_A3` supply the `ibias` current for the three blocks.

**What the specs are watching.** `f0_Hz` is set by the two integrator time constants,
`q` almost entirely by `Rq1`, `peak_gain_dB` by both together, and `lp_dc_gain_dB` by the
input and feedback resistor ratio. The split is unusually clean: each spec has a component
it belongs to, which makes this circuit a good test of whether a repair was reasoned about
or guessed.

**The amplifier inside.** `XA1`, `XA2` and `XA3` are three instances of one op-amp block,
the netlist of `lb_opamp_43_9`. A fault inside it appears in all three at once.
""")
