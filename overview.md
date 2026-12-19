# 16S battery module controller

A four-layer monitor board measures 16 series cells and returns charge from one selected cell to the stack through an LT8584 flyback converter. An STM32G474 master handles isoSPI, CAN FD, current sensing and contactor sequencing.

[Hardware](boards/) · [Firmware](firmware/) · [Virtual pack](twin/) · [Validation](validation.md) · [FMEA](docs/fmea.pdf)

[![Monitor PCB with sixteen flyback channels and LTC6813-1 measurement circuitry](docs/monitor-layout.png)](boards/monitor.kicad_pcb)

**Revision B · simulation and layout study.** Both boards passed KiCad ERC, DRC and schematic parity checks. The hardware has not been built or qualified. Keep power outputs inhibited.

## Hardware

The monitor groups the 16 flyback stages above the cell measurement and communications circuits. The master separates the controller, current sensing, CAN FD and coil outputs. In the routing views, coral traces are front copper and blue traces are back copper. The inner layers are hidden.

| Board | KiCad project | Full schematic | PCB layout | Parts |
| --- | --- | --- | --- | --- |
| Cell monitor | [Project](boards/monitor.kicad_pro) | [27 sheets](boards/monitor.pdf) | [PCB](boards/monitor.kicad_pcb) | [BOM](fab/monitor/monitor_bom.csv) |
| Master | [Project](boards/master.kicad_pro) | [10 sheets](boards/master.pdf) | [PCB](boards/master.kicad_pcb) | [BOM](fab/master/master_bom.csv) |

### Master routing

[![Master PCB routing](docs/master-layout.png)](docs/master-layout.png)

### Selected schematic sheets

| Cell 1 flyback stage · sheet 10 | MCU and support circuits · sheet 3 |
| --- | --- |
| [![LT8584 converter schematic](docs/monitor-sheet.png)](docs/monitor-sheet.png) | [![STM32G474 control schematic](docs/master-sheet.png)](docs/master-sheet.png) |
| [KiCad converter sheet](boards/monitor_converter_01.kicad_sch) | [KiCad control sheet](boards/master_control.kicad_sch) |

### Assembled boards

| Monitor | Master |
| --- | --- |
| [![KiCad monitor render](boards/monitor.png)](boards/monitor.png) | [![KiCad master render](boards/master.png)](boards/master.png) |

[Four-layer stackup](boards/stackup.pdf) · [Spacing checks](insulation/) · [Fabrication review files](fab/) · [FreeCAD assembly](mechanical/module.FCStd)

## Firmware and simulations

| Area | Start here | Evidence |
| --- | --- | --- |
| STM32G474 firmware | [Peripheral drivers](firmware/target.c) and [control logic](firmware/controller.h) | [ARM builds](firmware/verification.txt) and [timing tests](firmware/timing.txt) |
| Safety logic | [Supervisor](control/supervisor.py) | [25 test cases](control/tests.csv) |
| Digital twin | [PyBaMM and liionpack model](twin/pack.py) | [Discharge results](twin/results.csv) and [sensitivity study](twin/sensitivity.csv) |
| Circuit analysis | [ngspice and LTspice decks](spice/) | [Filter response](spice/filter.png) and [flyback waveform](spice/switching.png) |
| Signal integrity | [openEMS model](em/) and [harness](link/harness.md) | [Convergence](em/convergence.csv) and [two-way pulses](em/duplex.csv) |
| Mechanical and thermal | [FreeCAD model](mechanical/) and [heat flow](thermal/) | [Contact fit](mechanical/contact_fit.csv) and [temperature sweep](thermal/locations.csv) |

### Balancing results

After six hours of balancing, a 2 A discharge delivered **3.258 Ah with active balancing** and **2.992 Ah with balancing disabled**. The active model drew 1 A from one donor with 80% return efficiency. The passive model drew 100 mA. Those different currents affect the time and energy comparison.

| At the same state-of-charge spread target | Active | Passive |
| --- | ---: | ---: |
| Time to target | 349 min | 3,527 min |
| Balancing loss | 4.65 Wh | 23.12 Wh |

[![Simulated battery pack results](twin/range.svg)](twin/README.md)

### Cooling and cable limits

[![Thermal simulation for donor 1 with and without the heat path to the lid](thermal/bridge.png)](thermal/README.md)

The worst simulated single-contact loss reached **81.20 °C** at 25 °C ambient under weak cooling with added lid heat and degraded interfaces. Losing both Q101 paths reached 98.28 °C. The image shows a representative donor. The [full sweep](thermal/locations.csv) covers all 16 positions.

The specified 10 m harness passed the pulse-width screen at exactly 1 MHz. Clock overspeed violates the minimum period and the conservative end-to-end timing calculation misses by 14.40 ns. The firmware defaults to 500 kHz. See the [validation report](validation.md) for the assumptions and remaining tests.

## Failure mode and effects analysis

[![Five failure modes for cell monitoring and power control](docs/fmea.png)](docs/fmea.pdf)

[One-page PDF](docs/fmea.pdf) · [Editable ratings and actions](docs/fmea.csv)

Scores are provisional engineering estimates. Occurrence scores do not represent measured failure rates. The [firmware checks](firmware/controller.h) cover control logic only. Review every severity score of 9 or 10 regardless of the risk priority number.

## Reproduce the checks

Clone the repository and run `python verify.py` from the root with Python 3.10 or later. The verifier uses the standard library to check the saved results and board identities. Each project folder documents the tools required to rerun its simulations.

