# Build spec: proper schematics for the dataset release

## Goal

Every circuit in `dataset-release/` gets a real schematic — standard device symbols,
power rails, named nets, readable left-to-right signal flow — and every one of the 84
faults gets the same schematic redrawn with the broken part marked. Each circuit also
gets a written explanation of what it does and how it works.

This replaces nothing: the connectivity graphs stay. A graph proves the netlist; a
schematic makes it legible. Both are generated from the same source file.

## The hard rule

**No connectivity is ever authored by hand.**

What a human authors is *placement only* — which column a device sits in, which stack
it belongs to, where a passive goes. Every wire, every pin, every net name is read out
of `reference/dut.spice` (or the fault's `faulty_dut.spice`) at render time.

A verifier then reads the finished drawing back and compares it to the netlist:

* every device in the netlist is drawn exactly once
* every drawn pin carries the net the netlist assigns it
* every net with two or more pins is joined, by wire or by matching labels
* no device is drawn that the netlist does not contain

A circuit whose drawing fails any of these is not shipped. This is the whole reason the
schematics can be trusted: a misdrawn wire is a build failure, not a reviewer's problem.

## Drawing conventions

Standard analog practice, so the images read the way a textbook does.

* **VDD rail across the top, ground at the bottom.** Supply nets are never drawn as
  ordinary wires.
* **PMOS above, NMOS below.** A PMOS with its source on the positive rail sits in the
  top row; an NMOS with its source on ground sits in the bottom row. Stacked devices
  (cascodes, degenerated mirrors) sit between, in netlist order, so the picture of a
  stack matches the electrical stack.
* **Signal flows left to right**: bias generation on the left, input pair in the middle,
  output stage on the right.
* **Gates face the signal they listen to** — left-hand gate stub on every MOS.
* **Symbols are real symbols.** MOSFET with separate bulk terminal and an arrow that
  says n or p; PNP with emitter arrow; resistor as a zigzag; capacitor as two plates;
  current source as a circle with an arrow; op-amp as a triangle with + and − marked.
* **Device labels carry the name and the size**: `XM1` over `8/1 ×1`.

## Wires versus labels

Drawing every connection as a wire turns a 24-transistor amplifier into a thicket.
Drawing nothing as a wire turns it into a list. The split:

* **Wires** for connections inside a column (drain to the source of the device below),
  for rails, for passives joining adjacent columns, and for the whole of the two filters.
* **Net labels** — a stub and a tag carrying the net name — for gates and for anything
  crossing columns. This is how large analog schematics are actually drawn in a layout
  tool, and it is why these drawings have no crossing wires at all.

Each net gets one colour, used on every tag that names it, so the eye can follow a net
across the sheet without tracing a line.

## Two layout modes

**`stack`** — the eight transistor-level circuits. The author supplies an ordered list of
columns, each column an ordered list of device names from the top rail down. The renderer
derives everything else.

**`placed`** — the two active filters. These are classic R/C/op-amp topologies, small
enough to wire fully, and they read wrongly as transistor stacks. The author supplies a
grid position and orientation per device, and the renderer routes orthogonal wires
between the pins the netlist says are common.

## Fault schematics

Derived by **parsing the faulty netlist and diffing it against the reference parse** —
never from the patch prose, never from the instance record. The diff classifies itself:

| what the diff shows | how it is drawn |
|---|---|
| device absent | drawn in place, grey and dashed, with a red ✗ and `REMOVED` |
| terminal on a different net | tag turns red, old net struck through beside the new one |
| two terminals exchanged | both tags red, with a `swapped with` note |
| device model changed | the symbol itself changes, drawn in red, old type noted |
| parameter changed | device body red, value label shows `old → new` |

A parameter fault that edits the shared parameter file changes no netlist line, so the
affected devices are found by scanning device cards for the parameter token, and every
device that uses it is marked.

Combined faults are a diff like any other: two devices come back marked, and the caption
names the order they were applied in.

## Net name case

SPICE is case-insensitive. `fan_smc` writes its ports lowercase (`vdda`) and its device
terminals uppercase (`VDDA`). Net identity is resolved case-insensitively everywhere, or
that circuit draws a supply rail that connects to nothing.

## What gets written

For each circuit, a **How it works** section: what the circuit is for, what each stage
does, how bias reaches it, which devices set the specs that the faults break. Written per
circuit by hand against the netlist — not generated, not templated, and never asserting
behaviour that the netlist does not show.

## Layout

```
dataset-release/circuits/<id>/images/schematic.svg          reference schematic
dataset-release/circuits/<id>/faults/<n>/images/schematic.svg   with the fault marked
```

Both linked from the READMEs they belong to, above the connectivity graph.

## Acceptance

1. `check.py` passes for all ten circuits: device count, pin nets, net joins, no extras.
2. 84 fault schematics render, and each marks at least one device.
3. Every marked device appears in that instance's `targets`.
4. No file path from this machine appears in any output.
5. The release's existing `verify.py` still reports 84/84.
6. Spot-read: a reader can find the input pair, the mirror load and the output stage in
   every amplifier drawing.
