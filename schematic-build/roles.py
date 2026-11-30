#!/usr/bin/env python3
"""What each device does in its circuit, and what the circuit loses when it stops.

Three hand-written tables, all of them general statements rather than per-instance ones:

  ROLES  -- the job a device holds in its circuit, written against the netlist
  LOSS   -- what the circuit loses when a device of that role stops working at all
  SHIFT  -- what moves when a device of that role is still working but mis-sized

A fault page is then composed from the role of the device the diff found, the kind of
edit the diff found, and the numbers measured for that instance. Nothing in the
composed paragraph is written per instance, so nothing in it can be invented for one.

`controls` lists the specs that role most directly moves. It is never printed: it
exists so check_roles.py can test these claims against which specs actually failed.

Every device a fault touches must appear here. If a new fault touches a device with no
role, the build fails rather than printing a page with the explanation missing.
"""

# ---------------------------------------------------------------- what a role loses
LOSS = {
 'bias_diode':
   "nothing converts the reference current into a gate voltage any more, so every branch "
   "that was biased from it loses its operating point. This is the failure that travels "
   "furthest from its cause: the symptom appears in the gain or the bandwidth, several "
   "stages away from the device that actually broke.",
 'bias_mirror':
   "the branch it fed loses its current. Whatever that branch was biasing -- a cascode gate, "
   "a load, a second stage -- is left sitting at whatever voltage leakage decides.",
 'tail':
   "no current reaches the differential pair. With no tail current the pair has no "
   "transconductance, so the first stage has no gain to give and everything downstream is "
   "amplifying nothing.",
 'input':
   "one half of the differential pair stops responding. The pair is no longer a pair: the "
   "stage still passes a signal through the other half, but it has lost the balance that "
   "makes it reject common-mode input and hold its offset.",
 'mirror_diode':
   "the active load has no reference side. The mirror cannot copy a current it is not being "
   "shown, so the first stage's load collapses and with it the stage gain.",
 'mirror_out':
   "the active load stops delivering current to the stage output node. The differential "
   "signal is no longer folded into a single-ended one, which costs roughly half the "
   "first-stage gain even when the rest of the stage is intact.",
 'cascode':
   "the stacked device no longer stands between the signal node and the one below it. The "
   "output resistance it was adding is gone, and so is the gain that resistance was buying.",
 'load_cascode':
   "the load stack loses its upper device, so the load's output resistance drops to whatever "
   "the single remaining device provides. In a circuit whose gain comes from stacking, that "
   "is most of the gain.",
 'load_top':
   "the top of the load stack is gone, so the devices below it have nothing holding them in "
   "saturation and the stack stops acting as a high-resistance load at all.",
 'sink':
   "the node it was pulling down floats up. In a folded stage that node carries the signal "
   "current from the input pair, so losing the sink does not merely shift a bias point -- it "
   "removes the path the signal was taking.",
 'stage2_drive':
   "the second stage has no device driving the output. The first stage still works and its "
   "output node still moves, but nothing is turning that movement into output current.",
 'stage2_load':
   "the second stage loses the current source it works against. The driving device is left "
   "pulling against nothing, so the output sits at a rail instead of amplifying.",
 'miller_cap':
   "the compensation is gone. The amplifier usually keeps most of its gain -- that is what "
   "makes this fault deceptive -- but the poles are no longer split, so the phase margin "
   "collapses and the unity-gain frequency jumps to wherever the uncompensated poles put it.",
 'signal_res':
   "a branch of the RC network is open. The transfer function is set directly by these "
   "components, so removing one does not degrade the response -- it replaces it with a "
   "different circuit's response.",
 'signal_cap':
   "the capacitor that set part of the response is no longer there. The filter order or the "
   "section's Q changes outright, which moves the corner and the stopband together.",
 'ratio_device':
   "the ratio the reference is built on is gone. A beta multiplier settles where two unequal "
   "devices carrying equal current disagree by exactly the drop across the resistor; with one "
   "of those devices missing there is no such point, and the loop has nothing to settle to.",
 'core_mirror':
   "the two core branches are no longer forced to carry matched currents. Everything in a "
   "bandgap depends on that match -- the temperature-proportional difference it generates is "
   "only correct while the two sides agree.",
 'match_mirror':
   "nothing forces the two branches of the reference to carry the same current any more. The "
   "whole balance the circuit settles on assumes they match; with that gone there is no "
   "defined operating point for the loop to find.",
 'output_mirror':
   "that output copy of the reference current stops being delivered. The reference itself may "
   "still be running perfectly; what fails is the thing that was supposed to use it.",
 'ladder_res':
   "the ladder is broken, so the output node is no longer tied to the bipolar below it "
   "through a defined resistance. The reference voltage is not merely shifted -- the path "
   "that sets it is open.",
 'startup':
   "the circuit loses its way out of the zero-current state. A self-biased reference has two "
   "solutions, and the second one is 'everything off'. This device carries almost no current "
   "in normal operation, which is exactly why a fault on it is easy to miss while reading a "
   "netlist and unmistakable the moment the circuit is simulated.",
}

# ---------------------------------------------------------------- what a role shifts
SHIFT = {
 'bias_diode':
   "every current in the amplifier is derived from the voltage this device develops, so "
   "mis-sizing it scales the whole bias plan at once rather than changing one stage.",
 'bias_mirror':
   "the current delivered to that branch is scaled, moving the operating point of whatever "
   "it biases without disturbing any connection.",
 'tail':
   "the tail current changes, and with it the input pair's transconductance. Gain and "
   "unity-gain frequency both follow it, and the compensation that was matched to the old "
   "transconductance is no longer matched to the new one.",
 'input':
   "the pair's transconductance changes. In these netlists the two input devices are sized "
   "by the same parameter, so the pair usually stays matched and what moves is gain and "
   "bandwidth rather than offset -- the circuit page lists which devices share a size.",
 'mirror_diode':
   "the load's reference device is mis-sized, so the mirror ratio is wrong and the stage "
   "carries a different current than the design intended.",
 'mirror_out':
   "the output side of the mirror no longer matches the reference side, so the load delivers "
   "the wrong current and the stage's operating point moves off centre.",
 'cascode':
   "the stacked device's drive changes, which moves both the output resistance it contributes "
   "and the headroom it consumes.",
 'load_cascode':
   "the load stack's upper device changes drive, shifting the load resistance and the voltage "
   "left for the devices underneath it.",
 'load_top':
   "the top of the load stack changes drive, moving the current the whole stack passes.",
 'sink':
   "the current pulled out of the folded node changes, so the balance between what the input "
   "pair delivers and what the sink removes is off, and the stage's quiescent point moves.",
 'stage2_drive':
   "the second stage's transconductance changes, which moves the stage gain and the output "
   "pole together -- so gain and phase margin tend to move at the same time.",
 'stage2_load':
   "the current the second stage works against changes, shifting the output operating point "
   "and the swing available before the device leaves saturation.",
 'miller_cap':
   "the compensation capacitor is the wrong value. Unity-gain frequency is set by the input "
   "pair's transconductance divided by this capacitor, so it moves in direct proportion, and "
   "the phase margin moves with it.",
 'signal_res':
   "the RC product that sets the response changes. In a filter the component values *are* the "
   "transfer function, so a wrong resistor moves a corner frequency by exactly its own ratio.",
 'signal_cap':
   "the capacitor sets part of the transfer function directly, so its value moves the corner "
   "frequency, the Q, or both, with no feedback loop to absorb the error.",
 'ratio_device':
   "the device ratio the reference balances against the resistor string is wrong, so the "
   "reference settles at a different current. The circuit still works -- it just works to the "
   "wrong number, which is why a check at one operating point can miss it.",
 'core_mirror':
   "the matched branches are no longer matched, so the currents through the one-times and "
   "eight-times bipolars differ and the temperature-proportional voltage they generate is no "
   "longer the design value.",
 'match_mirror':
   "the two branches no longer carry equal current, so the balance between the device ratio "
   "and the resistor string settles somewhere other than the design point. The reference still "
   "runs; it just runs to the wrong number.",
 'output_mirror':
   "the output copy is scaled wrongly, so the current handed to the next block is off even "
   "though the reference itself is correct.",
 'ladder_res':
   "the total ladder resistance changes, and the ladder is what weighs the rising, "
   "temperature-proportional term against the falling base-emitter voltage. Changing it moves "
   "the reference voltage and spoils the cancellation at the same time.",
 'startup':
   "the start-up leak is the wrong size. Too small and the circuit may not leave the dead "
   "state; too large and it keeps injecting current into a loop that has already started.",
}

G,U,P,S = 'gain_dB','ugf_Hz','pm_deg','swing_V'
ROLES = {}

ROLES['lb_opamp_1_1'] = {
 'XDiodeTransistorPmos2': ('bias_diode', "the diode-connected PMOS that turns the `ibias` current into the gate voltage the tail and the output load are both biased from", [G,U,P,S]),
 'XNormalTransistorPmos8': ('tail', "the tail current source feeding the input pair", [G,U,P]),
 'XNormalTransistorPmos7': ('input', "the `in1` half of the PMOS differential pair", [G,U,P]),
 'XNormalTransistorPmos6': ('input', "the `in2` half of the PMOS differential pair", [G,U,P]),
 'XDiodeTransistorNmos1':  ('mirror_diode', "the diode side of the NMOS current mirror that loads the first stage", [G,U,P]),
 'XNormalTransistorNmos4': ('mirror_out', "the output side of the first stage's NMOS mirror load", [G,U,P]),
 'XNormalTransistorPmos5': ('stage2_load', "the current-source load of the second stage", [G,S,P]),
 'XNormalTransistorNmos3': ('stage2_drive', "the common-source NMOS that drives the output", [G,P,S]),
 'Capacitor2':             ('miller_cap', "the Miller compensation capacitor between the two stages", [P,U]),
}

ROLES['lb_opamp_8_7'] = {
 'XDiodeTransistorNmos1':  ('bias_diode', "the diode-connected NMOS that turns the `ibias` current into the gate voltage for the tail and the output load", [G,U,P,S]),
 'XNormalTransistorNmos6': ('tail', "the tail current sink under the input pair", [G,U,P]),
 'XNormalTransistorNmos5': ('input', "the `in1` half of the NMOS differential pair", [G,U,P]),
 'XNormalTransistorNmos4': ('input', "the `in2` half of the NMOS differential pair", [G,U,P]),
 'XDiodeTransistorPmos2':  ('mirror_diode', "the diode side of the PMOS mirror that loads the first stage", [G,U,P]),
 'XNormalTransistorPmos8': ('mirror_out', "the output side of the first stage's PMOS mirror load", [G,U,P]),
 'XNormalTransistorPmos7': ('stage2_drive', "the common-source PMOS that drives the output", [G,P,S]),
 'XNormalTransistorNmos3': ('stage2_load', "the current-source load of the second stage", [G,S,P]),
 'Capacitor2':             ('miller_cap', "the Miller compensation capacitor between the two stages", [P,U]),
}

ROLES['lb_opamp_33_7'] = {
 'XNormalTransistorNmos10': ('input', "the `in1` half of the NMOS differential pair", [G,U,P]),
 'XNormalTransistorNmos8':  ('input', "the `in2` half of the NMOS differential pair", [G,U,P]),
 'XNormalTransistorNmos11': ('tail', "the bottom device of the two-deep tail current sink", [G,U,P]),
 'XNormalTransistorNmos12': ('cascode', "the cascode sitting on top of the tail sink", [G,U,P]),
 'XNormalTransistorNmos7':  ('stage2_load', "the current-source load of the second stage", [G,S,P]),
 'XNormalTransistorPmos13': ('stage2_drive', "the common-source PMOS that drives the output", [G,P,S]),
 'XNormalTransistorPmos14': ('load_cascode', "the cascode device in the first stage's PMOS load stack", [G,S,P]),
 'XNormalTransistorPmos15': ('bias_mirror', "the PMOS that generates the `outVoltageBiasXXnXX1` cascode bias voltage", [G,U,S]),
 'XDiodeTransistorPmos5':   ('mirror_diode', "the diode-connected load on the `in1` side of the first stage", [G,U,P]),
 'Capacitor2':              ('miller_cap', "the Miller compensation capacitor between the two stages", [P,U]),
}

ROLES['lb_opamp_43_9'] = {
 'XDiodeTransistorNmos1':   ('bias_diode', "the diode-connected NMOS generating `inputVoltageBiasXXnXX2`, the gate voltage for the first stage's NMOS cascodes", [G,U,S]),
 'XNormalTransistorNmos11': ('sink', "the current sink under `FirstStageYsourceGCC2`, the folded node on the `in2` side", [G,U,P]),
 'XNormalTransistorNmos10': ('sink', "the current sink under `FirstStageYsourceGCC1`, the folded node on the `in1` side", [G,U,P]),
 'XNormalTransistorNmos7':  ('stage2_load', "the current-source load of the output stage", [G,S,P]),
 'XNormalTransistorPmos15': ('mirror_out', "the output side of the first stage's PMOS mirror load, delivering current into `outFirstStage`", [G,U,P]),
 'XNormalTransistorPmos16': ('bias_mirror', "the PMOS that feeds the `outInputVoltageBiasXXnXX1` bias string", [G,U,S]),
 'XNormalTransistorPmos17': ('input', "the `in1` half of the PMOS differential pair", [G,U,P]),
 'XNormalTransistorPmos18': ('input', "the `in2` half of the PMOS differential pair", [G,U,P]),
 'XNormalTransistorPmos14': ('stage2_drive', "the common-source PMOS that drives the output", [G,P,S]),
 'Capacitor2':              ('miller_cap', "the Miller compensation capacitor between the two stages", [P,U]),
}

ROLES['lb_opamp_47_9'] = {
 'XDiodeTransistorNmos1':   ('bias_diode', "the diode-connected NMOS generating `inputVoltageBiasXXnXX2`, the cascode gate voltage for the first stage", [G,U,S]),
 'XDiodeTransistorNmos4':   ('bias_diode', "the diode-connected NMOS generating `outSourceVoltageBiasXXnXX2`, the gate voltage for the folded-node current sinks", [G,U,S]),
 'XNormalTransistorNmos11': ('sink', "the current sink under `FirstStageYsourceGCC1`, the folded node on the `in1` side", [G,U,P]),
 'XNormalTransistorNmos8':  ('stage2_load', "the current-source load of the output stage", [G,S,P]),
 'XNormalTransistorPmos15': ('bias_mirror', "the PMOS that feeds the `inputVoltageBiasXXnXX1` bias string", [G,U,S]),
 'XNormalTransistorPmos18': ('load_cascode', "the cascode in the first stage's PMOS load stack on the `in1` side", [G,S,P]),
 'XNormalTransistorPmos20': ('load_top', "the top device of the PMOS load stack on the `in2` side", [G,S,P]),
 'XNormalTransistorPmos21': ('input', "the `in1` half of the PMOS differential pair", [G,U,P]),
 'XNormalTransistorPmos22': ('input', "the `in2` half of the PMOS differential pair", [G,U,P]),
 'XNormalTransistorPmos16': ('stage2_drive', "the common-source PMOS that drives the output", [G,P,S]),
 'Capacitor2':              ('miller_cap', "the Miller compensation capacitor between the two stages", [P,U]),
}

ROLES['bias_B1_beta_multiplier'] = {
 'XM1':   ('ratio_device', "the one-times diode-connected NMOS -- the reference side of the ratio the whole loop balances", ['iout1_A','mirror_ratio']),
 'XM2':   ('ratio_device', "the four-times NMOS with the resistor string under its source -- the other side of that ratio", ['iout1_A','mirror_ratio']),
 'XM3':   ('match_mirror', "the diode-connected PMOS of the mirror that forces the two branches to carry equal current", ['iout1_A','mirror_ratio']),
 'XM4':   ('match_mirror', "the output side of the PMOS mirror that forces the two branches to match", ['iout1_A','mirror_ratio']),
 'XMo1':  ('output_mirror', "the times-one output copy of the reference current, and the device `iout1_A` is measured on", ['iout1_A','mirror_ratio']),
 'XMo2':  ('output_mirror', "the times-two output copy, whose ratio against `XMo1` is what `mirror_ratio` checks", ['mirror_ratio']),
 'Rkick': ('startup', "the start-up resistor: a 3 MOhm leak from `vdd` into `vbn`", ['iout1_A','mirror_ratio']),
 'XR0':   ('signal_res', "the first resistor of the degeneration string that sets the reference current", ['iout1_A']),
 'XR1':   ('signal_res', "the second resistor of the degeneration string", ['iout1_A']),
 'XR2':   ('signal_res', "the third resistor of the degeneration string", ['iout1_A']),
}

ROLES['ref_R1_bandgap'] = {
 'xmp1':  ('core_mirror', "the PMOS feeding the one-times bipolar branch, one third of the mirror that holds the core branches matched", ['vref_V','iq_A']),
 'xmp2':  ('core_mirror', "the diode-connected PMOS the core mirror is referenced to", ['vref_V','iq_A']),
 'xmp3':  ('core_mirror', "the PMOS that copies the core current into the output branch", ['vref_V','iq_A']),
 'xrb2':  ('ladder_res', "the third resistor of the twelve-resistor ladder between `vref` and `XQ3`", ['vref_V']),
 'xrb6':  ('ladder_res', "the seventh resistor of that ladder", ['vref_V']),
 'Xra0':  ('signal_res', "the first of the two resistors the base-emitter difference is dropped across", ['vref_V','iq_A']),
 'Xra1':  ('signal_res', "the second of those two resistors", ['vref_V','iq_A']),
}

ROLES['fan_smc'] = {
 'xm0':  ('bias_diode', "the diode-connected PMOS that turns `I0` into `net013`, the gate voltage five branches are biased from", ['gain_dB','ugf_Hz','pm_deg']),
 'xm1':  ('bias_mirror', "the PMOS feeding the `VB4` cascode-bias string", ['gain_dB','ugf_Hz','pm_deg']),
 'xm2':  ('bias_mirror', "the PMOS feeding the `DM_1` branch", ['gain_dB','ugf_Hz','pm_deg']),
 'xm3':  ('bias_mirror', "the PMOS feeding the `VB3` cascode-bias string", ['gain_dB','ugf_Hz','pm_deg']),
 'xm4':  ('tail', "the tail current source for the input pair, four times the unit device", ['gain_dB','ugf_Hz','pm_deg']),
 'xm5':  ('mirror_diode', "the diode-connected PMOS on `VOUTN`, the reference side of the first stage's load", ['gain_dB','ugf_Hz','pm_deg']),
 'xm6':  ('mirror_out', "the PMOS that mirrors `VOUTN` onto `net050`, making the first stage single-ended", ['gain_dB','ugf_Hz','pm_deg']),
 'xm7':  ('stage2_load', "the current-source load on `net049`, the node that drives the output NMOS", ['gain_dB','pm_deg']),
 'xm10': ('stage2_drive', "the PMOS that carries `net050` into the second stage at `net043`", ['gain_dB','pm_deg']),
 'xm15': ('cascode', "the NMOS cascode lifting the `in1` side of the input pair up to `VOUTN`", ['gain_dB','ugf_Hz','pm_deg']),
 'xm19': ('sink', "the current sink under `DM_2`, the folded node on the `in1` side", ['gain_dB','ugf_Hz','pm_deg']),
 'xm11': ('stage2_drive', "the output PMOS, driven straight from `net050`", ['gain_dB','pm_deg']),
 'xm23': ('stage2_drive', "the output NMOS, driven from `net049`", ['gain_dB','pm_deg']),
 'C0':   ('miller_cap', "the single Miller capacitor, from `net050` to `VOUT`", ['pm_deg','ugf_Hz']),
}

ROLES['filter_F1_sallen_key_lp4'] = {
 'R1a': ('signal_res', "the first series resistor of section one", ['f3dB_Hz','att_5M_dB','gain_10k_dB']),
 'R1b': ('signal_res', "the second series resistor of section one", ['f3dB_Hz','att_5M_dB']),
 'C1f': ('signal_cap', "the feedback capacitor of section one -- the component that makes the section second-order and sets its Q", ['f3dB_Hz','att_5M_dB','gain_10k_dB']),
 'C1g': ('signal_cap', "the grounded capacitor of section one", ['f3dB_Hz','att_5M_dB']),
 'R2a': ('signal_res', "the first series resistor of section two", ['f3dB_Hz','att_5M_dB']),
 'R2b': ('signal_res', "the second series resistor of section two", ['f3dB_Hz','att_5M_dB']),
 'C2f': ('signal_cap', "the feedback capacitor of section two", ['f3dB_Hz','att_5M_dB']),
 'C2g': ('signal_cap', "the grounded capacitor of section two", ['f3dB_Hz','att_5M_dB','gain_10k_dB']),
}

ROLES['filter_F2_tow_thomas'] = {
 'Rin': ('signal_res', "the input resistor into the first integrator's summing node -- with `Rf` it sets the passband gain", ['lp_dc_gain_dB','peak_gain_dB']),
 'Rq1': ('signal_res', "the loss resistor across the first integrator; it is the component that sets `q`", ['q','peak_gain_dB']),
 'Rf':  ('signal_res', "the resistor closing the loop from `o3` back to the summing node", ['lp_dc_gain_dB','f0_Hz','q']),
 'C1':  ('signal_cap', "the integrating capacitor of the first integrator", ['f0_Hz','peak_gain_dB','q']),
 'C2':  ('signal_cap', "the integrating capacitor of the second integrator", ['f0_Hz','peak_gain_dB','q']),
 'R2':  ('signal_res', "the resistor setting the second integrator's time constant", ['f0_Hz','peak_gain_dB']),
 'R3':  ('signal_res', "the input resistor of the unity-gain inverter that closes the loop", ['f0_Hz','q']),
 'R4':  ('signal_res', "the feedback resistor of that inverter; with `R3` it makes the inversion unity-gain", ['f0_Hz','q','lp_dc_gain_dB']),
}

# the filters embed an op-amp whose netlist IS one of the standalone circuits
BLOCK = {'SimpleTwoStageOpAmp_SimpleOpAmp1_1':'lb_opamp_1_1',
         'SimpleTwoStageOpAmp_SimpleOpAmp43_9':'lb_opamp_43_9'}

def role(cid,dev,scope='top'):
    table=ROLES.get(BLOCK.get(scope,cid),{})
    for k,v in table.items():
        if k.lower()==dev.lower(): return v
    return None
