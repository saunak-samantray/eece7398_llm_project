# The example circuit, explained

`bias_B1_beta_multiplier` — a self-biased beta-multiplier current reference.

Everything measured here comes from `dataset-build/stage3-bias-filter/bias-bm-results.json`,
which is the nine-corner verification run on the healthy circuit, done before a
single fault was generated.

---

## 1. What problem it solves

Almost every analog block on a chip needs a **bias current**. An amplifier's
gain, its bandwidth, and how much noise it makes all follow from the current
its transistors are run at. So somewhere on the chip, something has to make a
current and hand copies of it out.

The obvious way is a resistor from the supply. That fails for a simple
reason: the current then **follows the supply**. The current through a
resistor from `vdd` down through a diode-connected transistor is roughly
`(vdd − Vgs) / R`. Drop the supply by ten percent and the numerator falls by
much more than ten percent, because `Vgs` barely moves. Every block biased
from it changes behaviour the moment the battery sags.

A beta multiplier solves that by **never looking at the supply at all**. It
does not copy a current from anywhere. It finds its own, by balancing two
things that are both internal to the chip: a ratio between two transistors,
and a resistor.

The measured consequence, from the nine-corner run:

| | supply swings ±10% (1.62 → 1.98 V) | temperature swings −40 → +125 °C |
|---|---|---|
| output current moves | **+5.3% to +7.6%** | **+43% to +46%** |

That is the honest summary of this circuit. It is **supply**-independent, and
it is **not** temperature-independent — the resistor's temperature coefficient
and the carriers' mobility both move with heat, and nothing in the circuit
cancels them. When a design needs a current that holds across temperature too,
you reach for a bandgap reference instead, which is why this project also
carries `ref_R1_bandgap`.

---

## 2. The idea, in one paragraph

Force two branches to carry **the same current**. Make the two branches
**deliberately unequal** — one transistor is four times the size of the other.
Two transistors carrying equal current at different sizes need different
gate-to-source voltages. Put a resistor underneath the bigger one, and that
voltage difference has to appear across it. There is exactly one current at
which all of that is true at once, and the circuit settles there. Because the
balance is struck between a device ratio and a resistance, and the supply
appears nowhere in it, the answer barely moves when the supply does.

The name comes from that ratio. In the transistor's square-law equation the
factor `β = μ·Cox·(W/L)` sets how much current a given gate voltage produces.
This circuit multiplies β by four between the two branches — hence
"beta multiplier."

---

## 3. The components, one at a time

The whole netlist is ten lines. Here is each one and what it is for.

### The PMOS mirror — `XM3` and `XM4`

```
XM3 vbp vbp vdd vdd pfet_01v8 w=16 l=1 m=1     diode-connected: gate tied to drain
XM4 vbn vbp vdd vdd pfet_01v8 w=16 l=1 m=1     same size, same gate voltage
```

These two hang from the supply and are the thing that **forces both branches
to carry the same current**. `XM3` is *diode-connected* — its gate is wired to
its own drain, so whatever current flows through it generates exactly the gate
voltage needed to sustain that current. `XM4` has the same width, the same
length, and shares that gate voltage, so it is obliged to carry the same
current. That is a current mirror: one device sets the voltage, the other
copies the current.

### The diode branch — `XM1`

```
XM1 vbn vbn 0 0 nfet_01v8 w=8 l=1 m=1          diode-connected, straight to ground
```

A plain `8/1` NMOS, diode-connected, source on ground. This is the **reference
the whole loop is built on**. Its gate-to-source voltage is the full node
voltage `vbn`, with nothing in between. Delete it, and there is nothing left
defining `vbn` — which is why the structural fault that removes it breaks the
output current at all nine corners.

### The degenerated branch — `XM2` and the resistor string

```
XM2 vbp vbn sR 0  nfet_01v8 w=8 l=1 m=4        four of the same device in parallel
XR0 sR  r1  0     res_high_po_1p41 w=1.41 l=7.8
XR1 r1  r2  0     res_high_po_1p41 w=1.41 l=7.8
XR2 r2  0   0     res_high_po_1p41 w=1.41 l=7.8
```

`XM2` is the **same `8/1` device as `XM1`, but four of them in parallel**
(`m=4`). Four in parallel rather than one device four times as wide, because
identical copies match each other far better in silicon than one device
matches a differently-shaped one — this is ordinary layout practice.

Its gate sits on `vbn`, the same node as `XM1`'s gate. But its source does
**not** sit on ground: it sits on `sR`, the top of a string of three
resistors. So the two transistors share a gate voltage and carry the same
current, while `XM2` is four times the size and has its source lifted off
ground. The resistor string is what absorbs the difference.

Three resistors in series rather than one long one is again layout practice.
For this project it has a side effect: three separate netlist lines means
three separate places a fault can land. Each is `1.41 µm` wide and `7.8 µm`
long, so about 5.5 squares each and roughly 16.6 squares in series. (The
actual ohms depend on the PDK's sheet resistance for `res_high_po`, which is
not on this machine, so no resistance value is quoted here.)

### The start-up resistor — `Rkick`

```
Rkick vdd vbn 3Meg
```

Here is the catch with a circuit that finds its own operating point: the
balance has **two** solutions. One is the useful one. The other is *everything
off* — no current anywhere, every gate at zero, and nothing to turn anything
on. That state is perfectly self-consistent, and a circuit that powers up into
it stays there forever.

`Rkick` is 3 megohms from the supply to `vbn`. It leaks a trickle into the
NMOS gates, which is enough to break the dead state and let the loop climb to
the real solution. Once the circuit is running it carries a fraction of a
microamp, small next to the ten microamps the circuit makes — and that is
exactly why deleting it moves the DC operating point so little that **no
visible specification notices**. The nine-corner run records a start-up time
of 0.70 to 1.00 microseconds; that measurement belongs to the **hidden** test
suite, not the visible one.

### The outputs — `XMo1` and `XMo2`

```
XMo1 o1 vbp vdd vdd pfet_01v8 w=16 l=1 m=1     one copy
XMo2 o2 vbp vdd vdd pfet_01v8 w=16 l=1 m=2     two copies in parallel
```

Both share `vbp`, the mirror's gate voltage, so both copy the branch current
out to the rest of the chip. `XMo2` is two devices in parallel, so it should
deliver exactly twice what `XMo1` does. That is the second specification —
`mirror_ratio` — and it checks that the copying actually worked.

---

## 4. The equation, if anyone asks

Both NMOS carry the same current `I`. `XM1` sees the whole of `vbn` across its
gate and source. `XM2` sees `vbn` minus the drop across the resistors, `I·R`.
Writing the square law for each and subtracting:

```
I·R  =  Vov1 − Vov2  =  Vov1 · (1 − 1/√K)        where K = 4, the size ratio
```

which solves to

```
I  =  (2 / (β·R²)) · (1 − 1/√K)²       and with K = 4:   I = 1 / (2·β·R²)
```

**`vdd` does not appear.** That is the whole trick, in one line.

Two honest caveats. The square law is an approximation — these are
short-channel devices, and `XM2` has its bulk on ground while its source sits
at `I·R`, so it also picks up body effect, which raises its threshold. The
formula gives you the mechanism and the scaling, not the measured 9.868 µA.

---

## 5. What the healthy circuit actually measures

The full nine-corner grid, which is what "verified healthy first" means:

| supply | −40 °C | 27 °C | 125 °C |
|---|---|---|---|
| 1.62 V | 8.016 µA | 9.550 µA | 11.720 µA |
| 1.80 V | 8.336 µA | 9.868 µA | 12.043 µA |
| 1.98 V | 8.629 µA | 10.160 µA | 12.341 µA |

Specification band: 5 to 20 µA. The worst corner sits comfortably inside it.

**The mirror ratio reads 2.0000 at every one of the nine corners.** Not
approximately — exactly, to five digits. That is worth pausing on in the talk,
because it says something real: the ratio is set by *geometry alone*, two
devices against one, and geometry does not care about supply or temperature.
Which is also why breaking it is such a loud signal — the `XMo1` fault drags
it to 0.913, and nothing but a wiring error could do that.

---

## 6. Where the circuit is fragile — and why that shapes the faults

The current is set by a **ratio** and a **resistance**. So:

- **The resistor string and the `m=4` on `XM2` are the two things the circuit
  cannot survive losing.** Take away the degeneration and the two branches are
  identical, the equation collapses, and the balance point disappears.
- **`XM1` is the reference everything else is measured against.** Remove it
  and `vbn` is undefined.
- **`XM2`'s bulk is tied to ground, not to its own source.** That is normal
  here — the source sits at `I·R` above ground and there is no separate well
  for it. But it means the usual "bulk follows source" rule does *not* hold on
  this device, which is exactly the trap the connectivity fault springs: move
  that bulk to `vdd` and the bulk-to-source junction is forward-biased, which
  is a real failure, not a cosmetic one.
- **Everything downstream of `vbp` is just copying.** Faults on `XMo1` and
  `XMo2` do not disturb the core at all — they corrupt the copy. That is why
  they show up in the mirror ratio rather than in the current.

This is also the reason the same edit can be a fault on one device and not on
another. Tying `XM4`'s gate to its own drain leaves the loop intact, because
`XM3` is still the diode setting `vbp` and `XM4` was only ever following it.
Tying `XMo1`'s gate to its own drain takes that output off the mirror
entirely, so it stops copying and the ratio collapses. Same operator. One of
them the circuit absorbs; the other it cannot.
