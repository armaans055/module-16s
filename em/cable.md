# Two-way cable tests

The specified test harness has 0.10 m of connector leads at each end and either 1.8 or 9.8 m of SAMM Cat6A S/FTP solid 23 AWG cable. These are simulations of a proposed laboratory harness. Neither the cable nor the assembly has been qualified for vehicle service.

## Request and reply

Both transceivers drive the same simulated circuit. A forward request starts at 40 ns and the reverse pulse starts 300, 400 or 500 ns later. These offsets test sensitivity to residual energy. The model assumes 40 ns pulse halves, 6 ns transitions, weak drive and an adverse receive threshold. The receiver measures each half using interpolated threshold crossings. The test also measures inversion intervals and residual voltages after 1050 ns.

| Cable equivalent | Runs | Minimum half-pulse |
|---|---:|---:|
| [Constant attenuation](turnaround.csv) | 36 | 36.216 ns |
| [Frequency-dependent attenuation](wide.csv) | 36 | 37.412 ns |

Each set covers two lengths, 95, 100 and 105 Ω, three reply offsets and maximum integration steps of 100 and 50 ps. Acceptance requires 35 ns per half, inversion within 70 ns, both idle residuals below 50 mV and a change below 0.01 ns when halving the time step. Fixed attenuation uses trapezoidal integration. Broadband cases use second-order Gear integration, so the comparison includes the integration-method change.

## Repeated transfers

[Repeated bidirectional simulations](duplex.csv) drive eight successive forward pulses with mixed polarity. A reverse pulse follows each request by half a period. Both the 500 kHz and 1 MHz runs measure every remote half and sample residuals from 250 ns after the corresponding source begins to the end of the receive window. Across the 24 tests, the largest sampled residual was below 15 mV. At 10 m and 1 MHz, the shortest halves were 36.206 ns for constant attenuation and 37.409 ns for broadband. The [1 MHz sample deck](exchange.cir) uses a 100 Ω harness with the frequency-dependent fit.

The [timing analysis](../link/timing.csv) separately checks clock limits. The 10 m case has a modeled 45.22 ns one-way cable delay including leads and transitions. With 1 ns PCB allowance each way, the extended-period expression leaves 7.56 ns at 1 MHz. The device's separate 1 µs minimum clock period leaves zero tolerance for a faster clock. The pulse tests assume a scheduled response. They do not simulate decoding, actual wake-up, interference, connector discontinuities, shielding, or transceiver recovery.

## Cable fit

The [SAMM data sheet, page 2](https://telecom.samm.com/Data/EditorFiles/Datasheets/9-copper-network-products/Category-6A-SFTP-23AWG-500MHz-LSZH-Data-Cable-Dca.pdf#page=2) specifies 75 Ω/km maximum per conductor, 430 ns/100 m maximum propagation delay and 100 ± 5 Ω at 100 MHz. The model evaluates all three impedances as constant across frequency. The main cable uses ten maximum attenuation points from 1 to 500 MHz. Each 0.10 m tail adds assumed 5.4 ns/m delay, a 1 ns transition reserve, 0.1 dB additional loss and 0.1 Ω series resistance. The constant weak-drive model uses 0.191 dB/m on the main run and includes loop resistance separately. This deliberately combines attenuation and conductor loss conservatively.

The broadband circuit represents a differential transmission line with symmetric passive attenuators. First, a nonnegative fit estimates coefficients on ten fixed poles using the real parts of parallel RL impedances. The fit removes a first-order main cable DC loss estimate before initializing the optimizer. Next, bounded nonlinear least squares accounts for reflections between the two T networks. Each uses series arms containing parallel RL branches and shunt loss in series RC branches. The cable DC resistance is apportioned across four series arms. Coefficients fit at 10 m of main cable separately for each impedance, then scale with actual main-run length. A matched AC check in ngspice compares against the target main-run attenuation plus the two transition losses and the matched-source estimate of tail resistance loss.

The [maximum absolute error](cable.csv) is below 0.0064 dB across 60 samples. The tabulated frequencies also inform the fit. This is an amplitude consistency test. Phase and group delay remain unvalidated. The passive networks introduce extra phase lag alongside the assumed line delay. The transient source includes frequencies above the characterized band.

Use the [field model instructions](README.md) to reproduce these cases. [Constant-loss example](turn.cir) and [broadband example](wide.cir) use a 10 m, 100 Ω line and 500 ns offset.
