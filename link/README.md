# isoSPI link and harness validation

**The specified 10 m harness clears the 1 MHz cable-delay criterion by 7.56 ns at exactly 1 MHz.** The independent 1 µs device period limit leaves zero tolerance for a fast clock. A conservative full-path timing proxy misses by 14.40 ns. Keep 500 kHz as the operating default and reserve the output-inhibited 1 MHz build for characterization.

The [harness specification](harness.md) uses a 9.8 m SAMM trunk and two 0.10 m stranded transitions. The [earlier cable](previous_timing.csv) missed the cable-delay criterion by 7.52 ns at 10 m. Verify the actual installed assembly and the controller clock independently.

![ngspice source and receiver pulses](pulses.png)

## Physical change and noise tradeoff

Both boards keep their 100 Ω differential terminations. R2 and R107 are [1.50 kΩ](https://www.digikey.com/en/products/detail/yageo/RC0603FR-071K5L/729811) from IBIAS to ICMP. R3 and R108 are [634 Ω](https://www.digikey.com/en/products/detail/yageo/RC0603FR-07634RL/727341) from ICMP to local ground. Matched 1% initial tolerances give 2112.66–2155.34 Ω total. At 1.9–2.1 V bias this yields 0.882–0.994 mA. Opposing tolerances give ICMP of 0.557–0.633 V. These are within the published 2–20 kΩ, 0.1–1.0 mA and 0.2–1.5 V limits. Check resistor drift, ICMP leakage, temperature and driver headroom during qualification.

The nominal 20× driver sources 18.74 mA and the nominal comparator trips at 297 mV. The weak case combines 1.9 V bias, 18× current gain and +1% total resistance for 15.87 mA. The independent receiver uses gain 0.6, 2.1 V bias and opposing resistor tolerances for a 380 mV threshold. Strong cases reverse those choices with gain 22 and comparator gain 0.4. See [LTC6813-1 Rev B, pp. 7–8 and 48](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6813-1.pdf) and [LTC6820 Rev C, pp. 3–5](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6820.pdf).

Reducing the threshold lets the rounded waveform cross earlier and remain above threshold longer. The [48-run comparison](divider.csv) holds cable, magnetics and clamp models fixed for each before-and-after pair. The earlier 1.21 kΩ / 787 Ω divider missed the weak 35 ns requirement in all six 10 m data cases. The new divider still clears 35.77 ns with an additional 20 mV adverse threshold offset. The lowest difference between threshold and post-pulse residual at 10 m was only 79.9 mV in the strong-drive ideal-source extrapolation. Noise, ground shifts and common-mode conversion could consume that margin.

## Pulse envelope

[ngspice 38 results](results.csv) cover 121 cases including transmitter limiting, PCB impedance, bias, cable, ESD, magnetics and inversion-gap sensitivity. All 121 met the selected width and tail screens. The [weak-data sweep](envelope.csv) uses 40 ns halves without an extra inversion gap. Each length combines two directions and three cable impedances. The table takes the worst of both pulse halves and all six cases.

| Cable | Width minimum | Maximum crossing delay | Maximum recovery |
|---|---:|---:|---:|
| 0.5 m | 37.88 ns | 15.42 ns | 22.07 ns |
| 2 m | 37.49 ns | 22.00 ns | 4.25 ns |
| 5 m | 37.11 ns | 35.18 ns | 21.87 ns |
| 7 m | 36.77 ns | 43.98 ns | 37.89 ns |
| 8 m | 36.54 ns | 48.38 ns | 51.00 ns |
| 9 m | 36.41 ns | 52.79 ns | 48.42 ns |
| 10 m | 36.23 ns | 57.20 ns | 56.63 ns |

The six runs at each length use both directions and 95, 100 and 105 Ω. Delay runs from the start of the source edge to the first received threshold crossing. Recovery runs from the end of the second excursion to the last sample outside ±50 mV. The largest 10 m weak-data residual after 30 ns was 50.3 mV. Reflections make recovery nonmonotonic. A 10 ns inversion gap yielded 37.82 ns for the first forward half at 10 m and 95 Ω.

Nominal 2 m forward pulses produced 49.93 and 50.06 ns for 50 ns data halves and 149.88 and 150.09 ns for 150 ns chip-select halves. Reverse nominal ideal current drive reached 1.672 V, beyond the 1.6 V specified gain region. Diverting excess current through an assumed 2 Ω shunt above ±1.6 V changed the reverse second width from 50.06 to 50.05 ns. Four main-sweep rows extrapolate driver gain. The limiter is only a sensitivity check.

## Clock and turnaround

The [timing budget](timing.csv) separates pulse shape from clock rate. [LTC6813-1 Rev B, p. 8](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6813-1.pdf#page=8) imposes a 1 µs minimum clock period. The [cable derating explanation, pp. 79–80](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6813-1.pdf#page=79) gives 900 ns plus twice the cable delay. Apply both limits. A faster cable never authorizes a faster clock than the device period permits.

| Criterion at 10 m | 500 kHz reserve | 1 MHz reserve |
|---|---:|---:|
| Minimum SCK period | 1000 ns | 0 ns |
| Cable and PCB flight time | 1007.56 ns | 7.56 ns |
| Return-path estimate, 50 pF load | 1044.84 ns | 44.84 ns |
| MISO low-phase estimate, 45% duty | 534.24 ns | 84.24 ns |
| Separate threshold-crossing proxy | 985.60 ns | −14.40 ns |

The cable term includes 45.22 ns one way plus 1 ns combined for both boards. The section geometry accounts for about 0.58 ns, leaving extra routing reserve. A separate [threshold proxy](path_proxy.csv) substitutes 114.40 ns round trip from the worst directional threshold crossings, including windings, edge, cable and launch effects. This pessimistic substitution includes analog delay beyond the cable term and calls for at least 1014.40 ns. Do not sum the two calculations. The earlier [5.376 ns/m cable](https://catalog.belden.com/techdata/EN/1583A_techdata.pdf) gave −7.52 ns by the cable-only formula and −31.22 ns by the proxy. Its [previous sweep](previous_results.csv) retains 85–115 Ω and the earlier timing budget used a 25 pF load.

[STM32G474 Table 43](https://www.st.com/resource/en/datasheet/stm32g474re.pdf#page=120) permits HSI16 up to 16.08 MHz at the 30 °C reference point. Dividing by 16 gives 1005 kHz and 995.02 ns, violating the minimum even before drift. [Clock sensitivity](clock_guard.csv) tests early edges. A qualified 990 kHz target with +0.5% error and 2 ns early jitter retains 3.08 ns period margin. A 950 kHz target with the same bounds clears the proxy too. These are hypothetical clock requirements. Measure minimum period at the transceiver over operating conditions.

The return budget subtracts 50 ns transmit latency, both simulated crossing delays, 425 ns monitor turnaround, 55 ns master output delay, RC rise and 25 ns setup reserve. The [MISO transient](miso.csv) releases a 4.7 kΩ +1% pull-up from 0 V toward 3.3 V and measures 70% crossing. Loads of 10, 25 and 50 pF yielded 57.15, 142.88 and 285.76 ns. [STM32G474 SPI timing](https://www.st.com/resource/en/datasheet/stm32g474re.pdf#page=172) specifies 4 ns input setup and hold. Verify capacitance, phase, hold and rise with a probe.

The [firmware](../firmware/target.c) waits 2 µs after SPI busy clears before releasing CS and 5 µs after each selection change. Both exceed the cable timing expression. The [Thumb routine checks](../firmware/timing.txt) passed 18 cases each in target, HIL and range profiles with mocked SPI, GPIO and cycle counter. Verify wake after idle and actual timing on silicon.

## Electrical model

The [pad audit](frontends.csv) verifies winding polarity, termination, bias, mode straps and signal names. Wire J3.1 to J101.1 and J3.2 to J101.2. U3 pin 12 is now on 5 V. The minimum configuration high is 0.7 × VDD, so the previous 3.3 V strap was inadequate. VDDS remains at 3.3 V. EN is low, allowing idle. Reverse data sends negative-first pulses only.

The [KiCad trace lengths](lengths.csv) define the [section model](geometry.json). Master and monitor cable-side routes are 9.393 and 11.629 mm per leg. The 1.41 mm broad sections use 100.17 Ω and 5.38 ps/mm. The 0.70 mm fanouts use an effective 235 Ω and 5.05 ps/mm. Each launch adds 1.9 nH. Sweeping broad-section impedance from 85 to 200 Ω changed first-half time by about 0.01 ns at 10 m. Electrically short PCB sections use π networks with L = Z × delay, C = delay / Z and an estimated 35 µm copper loop resistance. Primary paths reduce the total centerline runs to about 20.18 and 55.58 mm with simplified termination branches. The [field-derived regressions](../em/README.md) replace the cable-side sections and launch inductors with fitted networks.

Each [SM91502ALA-E](https://bourns.com/docs/product-datasheets/sm91502ala.pdf) uses 150/300/450 µH primary inductance, 0.5 µH leakage in weak cases or 0.25 µH otherwise. Coupling is the square root of one minus leakage divided by primary inductance. The model perturbs 1:1 turns ratios by about 2%. Winding resistances are 0.45 and 0.85 Ω. This differential equivalent assumes a virtual null at the local 10 nF center tap. The shared SPICE reference does not imply a DC connection between board returns. The input model assumes 70 kΩ differential resistance, 5–10 pF port, 5–12 pF winding/stray capacitance and 2/4/6 ns source edges.

D4 and D101 use [Bourns CDSOD323-T05LC](https://www.bourns.com/data/global/pdfs/CDSOD323-TxxLC.pdf) at 1 pF typical and 2 pF assumed stress. The previous [Nexperia PESD5V0S1BA](https://assets.nexperia.com/documents/data-sheet/PESD5V0S1BA.pdf) at 45 pF lowered the 95 Ω, 10 m forward first half from 36.23 to 35.39 ns with the revised divider. The [SAMM C6A-SFTP-SLD-BU-DCA-500M data sheet](https://telecom.samm.com/Data/EditorFiles/Datasheets/9-copper-network-products/Category-6A-SFTP-23AWG-500MHz-LSZH-Data-Cable-Dca.pdf) specifies 4.30 ns/m maximum delay and 42 pF/m nominal capacitance. The ideal line uses impedance and delay directly. Its nominal capacitance is already represented by 4.2 ns/m divided by 100 Ω. Stress corners at 4.3 ns/m imply 40.95–45.26 pF/m. Matched attenuators share a total loss of 0.056 dB/m typical at 10 MHz or 0.191 dB/m maximum at 100 MHz plus 0.20 dB total transition allowance. The full 0.15 Ω/m loop DCR plus 0.20 Ω for tails and contacts is added conservatively because cable loss already includes conductor loss. A single delayed line includes tail and adapter delay allocations. It omits separate impedance steps, dispersion, mode conversion and loss variation above 100 MHz. Use TDR and measured insertion loss on the assembled cable.

## Reproduce and interpret

Run the pad audit using KiCad 10 Python. Use host Python with NumPy and Matplotlib for the remaining scripts. Provide actual paths to the executables.

```powershell
& "C:\path\to\KiCad\bin\python.exe" inspect_pcb.py
python simulate.py "C:\path\to\ngspice_con.exe"
python divider.py "C:\path\to\ngspice_con.exe"
python timing.py "C:\path\to\ngspice_con.exe"
python previous_timing.py
python can.py "C:\path\to\ngspice_con.exe"
```

The solver uses a 0.1 ns maximum step. Four standalone isoSPI decks write wave.txt. Corresponding trace CSVs retain every fifth sample. Width calculations interpolate all threshold crossings. In results.csv impedance zero selects geometry.json, drive uses amperes, threshold volts, time ns, magnetic parameters µH, capacitances pF, loss dB/m and assembled propagation ns. Legacy means the superseded D4. The independent [CAN screen](can.csv) uses its own 2 m fixture.

The pulse screen requires contiguous excursions of at least 35 ns for data or 110 ns for chip select on both polarities. Opposite crossings must occur within 70 or 220 ns. Residuals from 30 ns after the second excursion must remain below threshold. These are receiver-inspired screening criteria applied symmetrically. The 50 mV recovery metric is diagnostic. Neither single pulses nor bursts exercise a digital receiver state machine, packet integrity, actual wake, full-duplex arbitration, core saturation, ESD or common-mode immunity. Qualify the actual harness, transceivers and environment before release.
