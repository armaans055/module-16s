# Thermal and link validation · revision B

**Software validation at 25 °C ambient.** Keep the 500 kHz default for ordinary tests. Use range.elf only for controlled 1 MHz bench characterization. The new assembly and harness specifications supersede earlier snapshots. No hardware has been qualified.

| Test | Worst simulated result | Evidence |
|---|---|---|
| One contact detached under weak cooling | 77.06 °C over 192 cases | [Thermal study](thermal/README.md) |
| One detached plus doubled interfaces and 3 W on lid | 81.20 °C over 192 cases, 3.80 °C margin | [All locations](thermal/locations.csv) |
| 10 m, exact 1 MHz | 7.56 ns cable margin, zero period tolerance | [Delay and clock tests](link/README.md) |
| Repeated 10 m exchanges at 1 MHz | 36.206 ns minimum received half against 35 ns | [Two-way simulation](em/duplex.csv) |
| Coil feed copper at 0.6 A | 14.08 mV nominal, 18.27 mV worst prescribed temperature | [Copper and thermal checks](thermal/README.md) |
| KiCad 10.0.9 | Zero ERC, DRC, open or parity items on both boards | [Reports](fab/) |


## One detached contact

Five packages now have two independent thermal paths apiece. Q101 and R31 through R34 use separate tips, pads, aluminum nitride shafts and lid bonds. R102 and R104 each retain a single path. The [FreeCAD assembly](mechanical/README.md) has 106 objects and the envelope remains 220 × 160 × 163 mm. The electrical layout is unchanged.

One donor operates continuously at a time. With all contacts intact the peak is 68.69 °C at nominal cooling and 76.88 °C at weak cooling. The combined stress test sets convection to 5 W/(m² K), doubles the modeled interface resistances and adds 3 W at the lid. Removing each path in turn gives a maximum of 79.33 °C at 0.50 mm spacing and 81.20 °C at 0.25 mm. Q101A detached with donor 15 is the refined worst case. This 1.87 °C change does not bound every modeling error.

**Common failure remains possible.** Losing both Q101 contacts gives 98.28 °C under stress. A 0.20 mm shift can move a tip beyond the minimum package outline. See [mechanical fit](mechanical/contact_fit.csv). Verify independent retention, insulation, pressure, compression and actual enclosed air temperature. The model estimates PCB temperatures, not semiconductor junction or cell temperatures.

**Coil supply.** The direct route from D1.1 to J5.1 uses up to 2 mm width with shorter narrow passages and retains the U5 clamp connection. At 20 °C, the finest mesh gives 13.33 mV versus the previous 43.15 mV. The 25 mV comparison covers only this copper. It excludes the fuse, diode, contact and return losses. The 0.6 A load corresponds to three 0.2 A branches. Check actual coil pull-in current separately.

**Field convergence.** Perfectly matched layers absorb outgoing fields on all six faces. All twelve standard cases reached −50 dB. The extended master and monitor reached −55.03 dB and −55.10 dB respectively, before their 48,000-step caps. Tightening the criterion changed in-band phase delay by less than 0.44 ps. The [convergence table](em/convergence.csv) records actual iteration counts, energy decay and port tails. The [solver archive](em/solver_evidence.zip) contains the logs and port traces. The [duration comparison](em/duration.csv) compares the two decay targets and tests truncated records. These are differential two-ports with ideal conductors, simplified hole geometry and lossless FR-4. Connector bodies, common-mode conversion, radiation, immunity and the enclosure remain outside the model.

## 10 m at 1 MHz

The [harness](link/harness.md) uses 9.8 m of SAMM Cat6A and two 0.10 m stranded tails. Use the specified transitions. The two boards use different connector families. The earlier cable remains outside the timing allowance. The [link analysis](link/README.md) separates three tests.

1. The [manufacturer cable criterion](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6820.pdf#page=20) gives 900 ns plus 90.44 ns of round-trip cable and transition delay plus 2 ns allocated to the PCB paths. This leaves **7.56 ns** at 1 MHz. The separate minimum clock period is 1000 ns. Any positive frequency error or short cycle fails that limit.
2. The earlier [conservative diagnostic](link/path_proxy.csv) uses the complete threshold crossing delay in place of flight time. It misses by **14.40 ns**. This includes analog response as well as propagation. Retain this negative result separately from the cable specification.
3. A [return timing budget](control/return_time.csv) takes the slowest forward and reverse threshold crossings from each fitted network. Deduct 50 ns transmit latency, both crossings, 425 ns response time, 55 ns output delay, the ngspice pull-up rise and 25 ns setup allowance. With 50 pF the minimum reserve is **44.76 ns**. This engineering estimate needs validation at the pins.

The [field and transient study](em/README.md) covers 216 individual pulses, 48 bursts, 72 request and reply sweeps and 24 repeated two-way cases. Timing screens use both fixed and frequency-dependent loss. The tests model electrical pulses separately from the [compiled firmware transactions](firmware/README.md). They do not demonstrate a live protocol exchange on installed hardware.

**Spacing.** All 236 selected monitor gaps exceeded the nominal thresholds. The minimum nominal land margin is 0.010 mm. The shortest master cable-to-logic front path is now 6.860 mm. See the [spacing assumptions](insulation/README.md) before interpreting this as insulation performance.

## Reproduction and review

Run python verify.py in an extracted snapshot to check the archived results, fabrication hashes, fitted parts and PCB identity across the three solvers. Run python control/return_time.py to regenerate the return budget. Each solver folder gives the full rerun steps. Firmware host cases, mock I/O and all three ARM images passed. The 25 supervisor tests passed. The PyBaMM-based pack run reproduced both recorded result tables. ngspice and LTspice reproduced the circuit checks and Elmer reproduced the ideal copper link and homogeneous-board comparison.

The saved routed projects are authoritative. The current resistor values are in both boards and their component tables. To replay the earlier copper changes on the previous 056daf6 layout in a scratch checkout, use the revised master part metadata, run launch.py in boards with KiCad Python, then feed.py master.kicad_pcb master.kicad_pcb once, then sheets.py. Apply rules.py and spacing.py, refill zones, export the XML netlists, run parity.py and execute release.py with both projects present. Keep the original snapshots separate. The route patch scripts expect the previous geometry and must not be run twice.

The electrical component estimate is $457.51 including the changed D4. It excludes the enclosure, custom lid, posts, contact materials, cells, harness, power equipment, PCBs and assembly. Fabrication and energization remain on hold pending mechanical and insulation tolerances, measured cooling, transient compliance and hardware evaluation. Default firmware outputs remain inhibited.
