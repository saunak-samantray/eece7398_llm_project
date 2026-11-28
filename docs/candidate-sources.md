# Initial source screening — 2026-11-22

The workspace initially contained no project files. The proposal was recovered from the project chat attachment. The upstream SGAnalog repository was inspected at commit `ebd7e694b79cbe8475c42bd41cf4620c5d537a0f`; its metadata was downloaded to a temporary directory and is not a project dependency yet.

SGAnalog describes a demo of 55 circuit/testbench pairs verified in its pinned container, using ngspice 45.2 and SKY130. Completion in that environment does not establish that a circuit passes our specifications or works with this laptop's ngspice 42. Its repository states Apache-2.0 for the benchmark code and dataset, with source attribution; verify the exact candidate and retain notices before redistribution.

Potential starting points from `docs/simulation-demo-set.md`:

- `opamp_1` / `opamp_1_tb`, 11 listed devices, source `devinatkin/tt07-dual-oscillator` at `35abb6b5af9393ab9527176da1945c9087cebb9d`. Also lists `filter22M` / `filter22M_TB` from the same source. Source documentation is marked as having specs, but we have not yet inspected their content or checked suitability.
- `ota_n` / `tb_ota_n_loopgain`, 25 listed devices, source `mattvenn/ttsky25b-minimosbius` at `6c675e9e56f4051ed68f9085a7c940431976f78c`; specifications are not marked as available in the demo table.
- `mirror_n` / `tb_mirror_n`, 23 listed devices, same source revision; specifications are not marked as available in the demo table.

All are candidates only. Inspect topology and testbench, confirm license and port contract, reproduce the original environment and measurements, and determine if they fit the proposal's families before selection. Device counts and categories are upstream metadata, not independently verified.

Sources: https://github.com/Li-Yueting/SGAnalog and https://github.com/Li-Yueting/SGAnalog/blob/ebd7e694b79cbe8475c42bd41cf4620c5d537a0f/docs/simulation-demo-set.md
