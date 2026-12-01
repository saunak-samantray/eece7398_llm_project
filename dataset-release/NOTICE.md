# Third-party notices

This dataset contains material from the sources below. Redistributing it
means carrying these notices with it.

| circuit | source | licence |
|---|---|---|
| `bias_B1_beta_multiplier` | project-authored | see below |
| `fan_smc` | Open-Source Analog Circuit Sizing Benchmark Suite | BSD-3-Clause |
| `filter_F1_sallen_key_lp4` | project-authored | see below |
| `filter_F2_tow_thomas` | project-authored | see below |
| `lb_opamp_1_1` | LOADBench | CC-BY-4.0 |
| `lb_opamp_33_7` | LOADBench | CC-BY-4.0 |
| `lb_opamp_43_9` | LOADBench | CC-BY-4.0 |
| `lb_opamp_47_9` | LOADBench | CC-BY-4.0 |
| `lb_opamp_8_7` | LOADBench | CC-BY-4.0 |
| `ref_R1_bandgap` | project-authored | see below |

## LOADBench — CC BY 4.0

5 circuits (`lb_opamp_1_1`, `lb_opamp_33_7`, `lb_opamp_43_9`, `lb_opamp_47_9`, `lb_opamp_8_7`) are taken from LOADBench.

- DOI: 10.5281/zenodo.21759759
- Licence: Creative Commons Attribution 4.0 International
  <https://creativecommons.org/licenses/by/4.0/>

**Changes were made.** Every one of these circuits has been modified by this
project: reversible faults were injected into copies of the netlists, and the
unmodified reference is kept alongside each fault so the change is visible.
`filter_F1_sallen_key_lp4` and `filter_F2_tow_thomas` are project-authored
networks that *instantiate* LOADBench op-amps as a block, and are therefore
also derivative works of LOADBench material.

CC BY 4.0 requires that this attribution, the licence link and this statement
of changes accompany any further distribution.

## AnalogGym / Open-Source Analog Circuit Sizing Benchmark Suite — BSD 3-Clause

`fan_smc` is derived from the Open-Source Analog Circuit Sizing Benchmark
Suite, upstream `CODA-Team/AnalogGym`, revision
`e8308aa273c1a6737a5dee89178c4d48270ff87e`. `ref_R1_bandgap` is a
project-authored circuit corrected from that suite's `sky130_bgr` topology.

BSD 3-Clause requires the copyright notice, the conditions and the disclaimer
to be retained in redistributions. They are reproduced here in full:

```
BSD 3-Clause License

Copyright (c) 2024, CODA-Team

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
   contributors may be used to endorse or promote products derived from
   this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## SKY130 PDK — Apache 2.0

The circuits are written against SkyWater SKY130 device models, which are
licensed under Apache 2.0 by SkyWater Technology and Google.

**No model files are redistributed in this dataset.** Each testbench refers to
them through the `{PDK_LIB}` placeholder, which you point at your own copy.
See README.md for which models each circuit expects.

## ngspice

Simulated with ngspice 45.2 (<https://ngspice.sourceforge.io/>), which is not
redistributed here. ngspice is licensed under the BSD 3-Clause licence, with
some parts under the GNU LGPL.

## Project-authored circuits

`bias_B1_beta_multiplier`, `ref_R1_bandgap`, `filter_F1_sallen_key_lp4` and
`filter_F2_tow_thomas` were implemented by the project from textbook
topologies and design equations, with provenance recorded in each circuit's
README. They fall under the CC BY 4.0 licence in LICENSE, subject to the
LOADBench and AnalogGym notices above where they build on that material.
