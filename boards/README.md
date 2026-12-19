# Revision B board review

**Engineering files only. Hold ordering and energization.** The routed projects pass the configured KiCad checks. They still need a component, insulation, power and fabrication review. The firmware defaults to inhibited outputs.

| Board | Sheets | Footprints | Numbered pads | Fitted | Surface placements | Reports |
|---|---:|---:|---:|---:|---:|---|
| [Monitor](monitor.pdf) | 27 | 325 | 1,032 | 297 | 273 | [ERC](monitor.erc) · [DRC](monitor.rpt) · [Review](monitor-review.md) |
| [Master](master.pdf) | 10 | 89 | 278 | 76 | 67 | [ERC](master.erc) · [DRC](master.rpt) · [Review](master.md) |

![Monitor in KiCad](monitor.png)

## Electrical scope

The projects use function sheets with shared global net labels, including rails. Labels on repeated converters encode the cell number. Global labels carry most interconnects. Many symbol pins use passive types, limiting ERC drive checks. The separate pin check compares the design tables with the copper and XML. It cannot validate the input tables against the silicon.

The [stackup drawing](stackup.pdf) records the nominal [four-layer process](https://jlcpcb.com/features/4-layer-pcb). Outer routing uses a 0.15 mm design floor. Inner copper includes return and power zones and some routing. The monitor rule generator assigns potential intervals to named nets and checks 0.64 mm on outer copper above a modeled 30 V difference. The monitor cable barrier uses 3 mm. The master cable and shunt rules use 3 and 5 mm. The master geometry script estimates 6.08 and 8.05 mm respectively against adjacent regions. These checks omit connector surfaces, insulation material group, contamination, creepage around bodies, harness faults and transient qualification. No IPC compliance or isolation rating is claimed.

The [route report](master_lengths.csv) records CAN H/L at 22.735 and 20.234 mm and isoSPI A positive/negative at 21.10 and 19.262 mm, excluding via barrels. The [impedance sweep](master_impedance.csv) is an analytic estimate for uniform microstrip. A 0.25 mm trace with a 0.15 mm gap on 0.2104 mm dielectric at Dk 4.4 gives 91.8 ohms differential. Spacing and reference planes vary along the actual routes. The earlier cable-side routing was replaced. See the [3D field analysis](../em/README.md) for the two via-free differential pairs. Check the CAN transitions and supplier impedance tolerances separately. Review Kelvin separation, primary loop area and every constriction against load current. See [routed copper simulations](../thermal/README.md). The DC and finite-volume analyses do not constitute an IPC-2152 rating.

## Export controls

KiCad 10.0.9 reports zero ERC and DRC violations, unconnected items and schematic parity differences. See the JSON files in [fab](../fab) for the ignored categories, including absent courtyards, tuning profiles, via centering and two footprint metadata checks. Review custom FE16, LWE64 and transformer lands, orientation, paste and filled capped via requirements before ordering. Confirm actual ENIG costs. The quote images are earlier dimensional estimates.

Each ZIP contains 11 Gerbers and two drill files. BOMs include the through-hole connectors. Position files use KiCad board coordinates in mm, top side, negative Y below the origin. The master outline is offset from the origin. Check the placement origin and rotation with the assembler. The exporter filters placements by fitted reference and reserves J references for through-hole insertion. The cost tables in this folder include mechanical references. The monitor Total row already sums individual prices.

## Reproduction

Use a scratch copy. Load the two KiCad projects with the supplied symbol and footprint tables. Set KICAD_CLI to the KiCad executable and run python release.py from this directory for a fresh check. The --export option requires an absent sibling fab directory and checks both projects before generating artwork. Run verify.py at the repository root to check the archived hashes, BOMs, placement sets, simulation results and tests.

To rebuild the geometry use KiCad 10 Python with pcbnew, standard library variables and a C++17 compiler. Compile master_route.cpp and monitor_route.cpp to router.exe in separate scratch folders. Set MASTER_WORK to the master folder and MASTER_ROUTER to its executable. Run master.py. Run monitor.py with the footprint directory argument, copy monitor.kicad_pcb into the monitor scratch folder as base.kicad_pcb and pass that folder to route.py. Run sheets.py under KiCad Python, then rules.py and spacing.py. Export both KiCad XML netlists and run parity.py and master_check.py under KiCad Python. Run the release checks again. The PDF construction drawing uses ReportLab. The geometry rebuild above recovers an early layout. The routed projects stored here are authoritative. The later change scripts require their original inputs. See [the change record](../validation.md).

## Bench limits

Keep the battery, coil supply, contactors and flyback harnesses disconnected. Before a low-voltage test, independently review the pinout, power budget, fault protection and supply limits. Check continuity and shorts with power off. Use isolated signal emulators and separately current-limited logic rails with hardware outputs inhibited. Check reset, supplies, communications and forced fault states before considering any powered stage. Stop on unexpected current or output enable. A separately approved high-voltage test plan is required.

## Current copper

The [thermal and link revision](../validation.md) changes the cable connector positions and pin orientation, MSTR supply strap, D4, supply routing and lid assembly. Keep the paired STEP, placement, BOM, drill and copper outputs together. The latest changes to the earlier routed snapshot are captured in launch.py and feed.py. The scripts for the original layout by themselves do not reproduce this revision.
