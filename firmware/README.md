# STM32G474RE bench firmware

**Simulation and isolated signal emulators only.** No binary was flashed and no physical IO was exercised. The default build forces PC0–2 low and writes zero discharge masks, even when the state machine requests an output. The range build keeps the same interlocks. Only the isolated HIL profile exercises commands against disconnected logic-level emulators. Never connect any profile to a battery, converter, contactor or vehicle.

## Verification

From PowerShell in this directory run `./build.ps1` with Python 3.12, GCC and internet access. The script checks the SHA-256 hashes of external headers, installs Zig 0.13.0 in a temporary build directory and runs test.c and mock.c natively. It links the target and range ARM Thumb images and checks the vector table, entry address and stack pointer. The optional `-IncludeHil` switch also cross-compiles the ISOLATED_HIL test profile. verification.txt records all three builds with that switch. The tests cover the portable logic, frame decoder, measurement gating and mocked pulse IO. They do not execute peripheral registers or verify CAN, analog timing, isoSPI or the boot sequence on silicon.

## Signal map

| Interface | Assignment | Assumption |
|---|---|---|
| SPI1 | PA4 CS, PA5 clock, PA6 input, PA7 output | LTC6820 mode 0, 500 kHz default, 1 MHz range test at exactly 16 MHz |
| FDCAN1 | PA11 RX, PA12 TX, AF9 | PCLK1 16 MHz, 500 kbit/s nominal, 2 Mbit/s data |
| ADC1 | PA0 positive, PA1 negative | 1 mΩ shunt, gain 8.2, sequential 12-bit conversion, 3.3 V reference |
| ADC1 | PA2 DC link, PA3 pack | isolated 0–3 V for 0–75 V |
| Outputs | PC0 negative, PC1 precharge, PC2 positive | active high |
| Inputs | PC3 HVIL, PB10–12 feedback in output order | high indicates continuous loop or closed contact |

The board pin map and polarities were independently checked against the design data. Inspect the ULN2003 drive margin, shared coil fuse, missing independent shutdown, wiring continuity, auxiliary contact plausibility and analog front end before any future hardware work.

## Measurements

The polling loop wakes a single monitor and verifies discharge masks by readback. It reads ADAX groups A–D with PEC15. GPIO1–4 are board sensors and GPIO5–8 external sensors. Each 10 kΩ B3380 thermistor uses a 10 kΩ pull-up to measured VREF2. Ratios are compared in ten-thousandths of reference. The divider equation gives 7383.8 at 0 °C, 3674.8 at 40 °C and 2937.9 at 50 °C. Require 2938–7383 for operation and at least 3675 for a pulse. VREF2 must be 2.90–3.10 V and GPIO9 must measure 2.25–2.75 V from VREG/2. Missing thermistors inhibit operation.

Three normal ADOW conversions in each direction run at boot and every 100 scans. Differences below −400 mV indicate an internal open. The top pin check uses cell 16 in place of 18 as a heuristic because the upper inputs are tied together. Validate that adaptation and filter settling by physical fault injection. ADCV reads all six groups. Only channels 1–16 contribute to pack voltage. Channels 17 and 18 must each remain within 50 mV of zero. A failed scan invalidates telemetry values. Communication status takes precedence over those values.

## CAN and commands

All words are little-endian. Standard identifier 0x310 accepts exactly eight bytes, FD with rate switching. Word zero has upper half 0x5342, bits 15–8 an incrementing modulo-256 sequence and low byte 0 for neutral, 1 for enable or 2 for a single donor request. Word one is its bitwise complement. This is an integrity check without authentication. Invalid frames or stale commands after 200 ms latch a fault. No command at boot leaves outputs off. The controller must observe neutral before enable. Main closure requires negative feedback and at least 95% link voltage within one second of the precharge request. Auxiliary tracking permits 100 ms. Lost interlock, current beyond ±10 A, cells outside 3.0–4.2 V, implausible pack voltage, sensor and timing faults inhibit outputs.

Standard 0x311 sends 48 bytes every fifth iteration. Word zero packs requested phase, latched fault, immediate diagnostic in successive bytes and build inhibition at bit 31. Enumerations follow controller.h starting at zero. Next are signed mA, link mV, pack mV and 16 unsigned 16-bit cell codes at 100 µV per count. Commanded state does not prove contact closure.

A fresh neutral followed by a pulse request consumes one authorization. Require idle, all contacts open, link at most 10%, current magnitude below 100 mA, valid interlock, cool sensors, command age below 100 ms and all cells strictly between 3.2 and 4.1 V. The highest voltage cell is selected if spread reaches 20 mV. This exercises one channel only and is separate from the twin's EKF. The test dwell is 20 intervals of 100 µs with feedback and HVIL polling. Serial transfer time adds to the actual interval. Clearance is attempted after a failed write. A stalled CPU or failed serial link can leave an output asserted. No independent timeout or hardware safety case is demonstrated.

## Primary references

- [ADI LTC6813-1](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6813-1.pdf), open-wire section and command and register tables.
- [ADI LTC6820](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6820.pdf), SPI mode and wake behavior.
- [ST device definitions](https://github.com/STMicroelectronics/cmsis-device-g4/blob/master/Include/stm32g474xx.h), [ST FDCAN memory layout](https://github.com/STMicroelectronics/stm32g4xx-hal-driver/blob/master/Src/stm32g4xx_hal_fdcan.c) and [clock selection](https://github.com/STMicroelectronics/stm32g4xx-hal-driver/blob/master/Inc/stm32g4xx_hal_rcc_ex.h).

## Cable timing

| Image | SPI1 divider | Nominal clock | Purpose |
|---|---:|---:|---|
| target.elf | 32 | 500 kHz | Default, outputs inhibited |
| range.elf | 16 | 1 MHz | RANGE_TEST, outputs inhibited |
| hil.elf | 32 | 500 kHz | ISOLATED_HIL, disconnected emulator only |

The range profile assumes a 16 MHz SPI source and the [specified 10 m assembly](../link/README.md). Select it only for a controlled timing test. It cannot be combined with ISOLATED_HIL. The 1 µs minimum period leaves no allowance for a clock faster than nominal. The firmware does not calibrate the reset oscillator. Verify the shortest period including tolerance and jitter. Use the default profile when clock or harness limits are unknown.

The code waits another 32 cycle-counter ticks after SPI busy clears before releasing CS and at least 80 ticks after every CS change. These correspond to 2 µs and 5 µs at 16 MHz. A 12-byte transfer requires at least 96 µs on the wire at 1 MHz, with additional software and CS delays. Clock rate is distinct from sustained payload throughput.

After building with -IncludeHil, run `python timing.py <build-directory>` from this folder with Unicorn 2.1.4 and pyelftools 0.32 installed. The test compares every byte in the executable .text section against a build with symbols, runs the startup code until the SPI1 control write and decodes the actual baud divider and mode bits. It then executes the compiled transfer routine against synthetic SPI flags, GPIO and cycle counter registers. The mock withholds receive-ready for eight divider periods per byte. The synthetic counter advances once per register read. This verifies ordering and programmed delays without claiming cycle-accurate CPU timing.

The [54 cases](timing.txt) span three profiles, three busy intervals and two counter origins including wraparound. Each combination sends a write, a valid read and a read with an intentionally corrupted PEC. The emulator checks every transmitted byte, received payload, chip-select order, minimum waits and rejection of bad reply checksums. Tests use a synthetic peer and do not establish actual wire behavior.
