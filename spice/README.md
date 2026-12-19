# Circuit experiments

## Input filter

Run `ngspice_con -b filter.cir -o filter.log` with ngspice 38 on Windows or substitute `ngspice` on Linux. The 16 voltage sources have 3.8 V DC bias. Only cell 8 receives a unity AC perturbation. All 17 tap resistors are 100 Ω and each adjacent input pair shares 100 nF. At 27 °C the driven channel reaches −3.0103 dB at 6.892 kHz. At 100 kHz the driven channel reads −14.00 dB and cell 9 reads −16.43 dB relative to the stimulus. Shared resistors couple channels. ADC loading, harness impedance, component tolerances and actual sampling artifacts remain untested.

![Filter response](filter.png)

## Flyback experiment

Run `LTspice.exe -b transfer.cir` and `LTspice.exe -b na5743.cir` with Analog Devices LTspice 26.2.1 for Windows and its bundled LT8584.sub model. The model remains with the vendor. The logs omit local directory names. Gmin stepping recovered the DC operating points. Each transient runs 1.1 ms with a 20 ns maximum step. DIN goes low at 101 µs and high at 901 µs. Measurements average 400–850 µs and capture peak switch voltage over the full run.

The control case without an external snubber reached **50.87 V** on SW at 3.8 V input. The second deck adds a diode from SW to a 680 Ω and 100 nF parallel pair returning to VIN. The nominal peak dropped to **27.41 V**. The cost was 0.68 W in the resistor and an efficiency drop from 84.65% to 82.57%.

| Cell V | Stack V | Donor A | Return mA | Efficiency | Peak SW V | Resistor W |
|---:|---:|---:|---:|---:|---:|---:|
| 3.0 | 48.0 | 2.566 | 131.51 | 82.01% | 23.20 | 0.476 |
| 3.8 | 60.8 | 2.507 | 129.40 | 82.57% | 27.41 | 0.680 |
| 4.2 | 67.2 | 2.497 | 129.62 | 83.07% | 29.49 | 0.792 |

![Nominal switching window with RCD clamp](switching.png)

The [Coilcraft NA5743-ALD](https://www.coilcraft.com/en-us/products/transformers/power-transformers/power-converter-transformers/na5743/) equivalent uses 4 µH and 64 µH windings, 12 mΩ and 500 mΩ maximum winding resistances, and coupling derived from maximum short-circuit leakage of 116 nH. The [LT8584 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/8584fb.pdf) specifies an RCD snubber for this 1:4 transformer in Table 3. Probe SW relative to local ground, clamp relative to VIN, donor source current, and stack current. Pin 7 sees an ideal stimulus standing in for the S output. Pin 8 has 47 nF compensation and carries temperature information in simple mode.

These are independent test decks. Ideal sources stand in for the donor and the entire receiving stack. The shared reference simplifies simulation and cannot validate isolation. A stiff stack suppresses ripple and masks disconnected-output stress. The generic diode models, linear magnetics, single temperature and omitted PCB parasitics limit predictive accuracy. Check pulse rating, resistor thermal derating, magnetic saturation, rectifier recovery, winding insulation and open-output protection before hardware release. The three equal-cell voltage cases do not cover arbitrary imbalance.

Run `python plot.py` with NumPy and Matplotlib from this folder to regenerate both figures. The script extracts the nominal 500–530 µs interval from a fresh uncompressed na5743.raw when present. Otherwise it uses the archived switching.csv.
