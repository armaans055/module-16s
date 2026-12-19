# 16S battery module controller

Two four-layer boards monitor a 16-cell series stack and move energy from one selected cell back to the stack. The monitor uses an LTC6813-1 and sixteen LT8584 flyback converters. An STM32G474 master handles isoSPI, CAN FD, current sensing and contactor control.

**Revision B is a simulation and layout study.** The hardware has not been built or qualified. Keep power outputs inhibited.

[Project files](module-16s.zip) · [Master schematic](master.pdf) · [Monitor schematic](monitor.pdf) · [Stackup](stackup.pdf)

## Validation

| Test | Result |
| --- | --- |
| KiCad 10 | Both boards passed ERC, DRC and schematic parity checks across 37 sheets |
| Thermal fault | 81.20 °C peak with one contact detached, weak cooling, degraded interfaces and 3 W of added lid heat at 25 °C ambient |
| 10 m isoSPI | 36.21 ns minimum received half-pulse in repeated two-way simulations at exactly 1 MHz |
| Firmware | 54 emulated transfers across three ARM builds, including corrupted replies |
| Virtual pack | 3.258 Ah with active balancing and 2.992 Ah with balancing disabled after six hours of balancing followed by a 2 A discharge |

The thermal result assumes one continuously active donor. Losing both contacts on Q101 raised the peak to 98.28 °C. The default SPI clock is 500 kHz. The 1 MHz bench profile has no tolerance for a fast clock, and the conservative end-to-end timing check misses by 14.40 ns.

## Reproducing the checks

Download and extract **module-16s.zip**. It contains the KiCad projects, FreeCAD assembly, embedded firmware, battery model, solver inputs, raw results and fabrication review files. Open `validation.md` for the test conditions and limitations.

Run `python verify.py` from the extracted directory with Python 3.10 or later. The verifier checks the archived results using the standard library. The individual folders describe how to rerun the simulations.
