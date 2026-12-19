# Differential cable interfaces

Both paths were rerouted on the top layer. J3 and J101 changed position and orientation. Each protective diode now sits across the two conductors directly on the route. Each leg is 9.393 mm on the master and 11.629 mm on the monitor. The CAD centerline lengths balance to within 0.001 mm on each board. There are no via transitions. Use the new assembly exports.

![PCB launch simulations](launches.png)

## Interpreting the evidence

1. The [2D solver](cross_section.py) checks the constant-width coplanar sections without a reference plane. At 1.41 mm per trace, 0.39 mm gap, 35 µm copper and Dk 4.4, the estimate is 100.18 Ω on the 15 µm mesh and 100.32 Ω on the 10 µm mesh. The [process sweep](process.csv) spans 95.06–105.51 Ω with ±15 µm edge movement and Dk 4.1–4.7. These are engineering assumptions. Connector pads and 0.70 mm fanouts have different impedances.
2. The 3D model uses the KiCad trace and pad polygons, including the center tap land, on the connector side of each transformer. It represents the transition as a network between two floating differential ports. [Touchstone master](master.s2p) and [Touchstone monitor](monitor.s2p) each have two 100 Ω ports. Port 1 is at the header and port 2 at the winding. Both were driven separately. S11 and S22 describe reflections. S21 and S12 describe forward and reverse transmission.
3. A [fitted circuit](equivalent.csv) uses a series inductance and two shunt capacitances per differential path. The fit minimizes complex residuals of all four scattering parameters from 1 to 250 MHz. Maximum complex residual is below 0.00023. This replaces the approximate cable-side sections and extra launch inductor of the [circuit model](../link/README.md). The fit retains a copper resistance estimate. TVS and magnetics remain separate lumped devices. This is a cross-check of the reduced model using the same layout.
4. The [constant-loss](coupled.csv) and [frequency-dependent](coupled_wide.csv) cable models each cover 108 ngspice cases at 2 and 10 m, 95, 100 and 105 Ω, three drive corners and two source-limit assumptions. All 216 meet the electrical width screen with the 1.50 kΩ / 634 Ω divider. The [fixed-loss bursts](patterns.csv) and [broadband bursts](patterns_wide.csv) each test 24 eight-pulse sequences at 500 kHz and 1 MHz.
5. The [two-way study](cable.md) includes 72 request/reply sweeps and [24 repeated bidirectional exchanges](duplex.csv). At 10 m and 1 MHz, the shortest simulated received half-pulse was 36.206 ns against a 35 ns minimum. The [harness sweep](../link/envelope.csv) reports length dependence.

## Numerical checks and scope

The [openEMS](https://github.com/thliebig/openEMS-Project/releases/tag/v0.0.36) FDTD runs use lossless FR-4 and perfect conductor sheets on the exterior surfaces, solid conducting hole approximations and short vertical feeds. The board thickness between copper surfaces is modeled as 1.5558 mm. Metallic planes stop outside the immediate cable region and are omitted. The simulation excludes the rest of the board, connector bodies, housing, solder mask and cable itself. The distributed local discontinuities are included. The 2D cross section separately uses a simplified mask model.

The 1–250 MHz comparison band covers the 0.35 / rise-time estimate for the fastest assumed 2 ns edges with margin. Higher points are exploratory. The [12-run sweep](sweep.csv) checks two boards with both ports driven at nominal settings, one finer mesh, a larger absorbing-boundary box, and Dk bounds. Project screens require return loss above 20 dB, transmission above −0.1 dB and less than 0.3% departure from unity total power in the lossless approximation. Worst results were 27.24 dB, −0.00825 dB or better and under 0.021%. These limits are internal checks. They do not represent manufacturer guarantees. Local lossless transmission excludes cable attenuation.

The original Mur boundaries left a residual field even after port voltages decayed. The revised simulations use eight perfectly matched layer cells on every face. Each layer starts outside the graded air region and repeats its final cell spacing. The dielectric slab continues through the absorber wherever the model represents a continuous board. The physical board edge near the connector remains in the model. The nominal 12 and 22 mm expansion settings correspond to 11.18 and 20.03 mm of graded mesh at 0.18 mm resolution. The fine mesh uses 11.25 mm.

[Convergence evidence](convergence.csv) records actual iteration counts, solver-reported energy decay and SHA-256 digests of each CSV normalized to LF line endings. The acceptance test rejects runs reaching the step cap or reporting an unused primitive. It requires at least 50 dB global energy decay on the sweep and 55 dB on both extended runs. Log energy values are estimates printed at wall-clock intervals. Runtime and final iteration counts can vary between hosts. The solver logs and all four time traces per case are in the [evidence archive](solver_evidence.zip).

The [duration test](duration.csv) independently transforms the time samples and requires agreement with openEMS to 1e-8 in complex scattering parameters. It compares nominal and extended forward runs and separately truncates each extended record to half its samples. Both comparisons require changes below 0.001 in complex reflection and transmission and below 1 ps in phase delay. All 14 runs reached the energy criterion before the iteration limit. The extended runs stopped at 30,560 and 33,920 steps. The largest phase-delay change was 0.431 ps. The maximum complex reflection and transmission differences were below 0.000043 and 0.000173 respectively. Numerical convergence alone cannot establish emissions, immunity or common-mode performance.

The [timing budget](../link/timing.csv) places 10 m at 1 MHz on the 1 µs minimum-period boundary with 7.56 ns of separate extended-period margin. The 500 kHz setting leaves 1 µs of period margin. These are clock and waveform screens. Strong-drive and some nominal reverse runs extrapolate the current model beyond its specified gain range. Qualify actual limits, noise, turnaround, harness, wake and component temperatures before release.

## Reproduce

Use KiCad 10 Python for extract.py from this folder. The two JSON inputs include board SHA-256 values. Check that the copper is filled. Run the remaining scripts from this folder with 64-bit Python 3.10, openEMS 0.0.36, CSXCAD 0.6.3, NumPy 1.26.4, SciPy 1.13.1, Shapely 2.1.2, Matplotlib 3.10.9 and ngspice 38. Set OPENEMS_INSTALL_PATH to the directory containing openEMS.exe and add it to PATH. Supply an empty writable scratch folder and the absolute ngspice executable path.

```powershell
python cross_section.py
python run.py $scratch
python report.py $scratch
python check_tail.py $scratch
python archive.py $scratch
python cable.py $ngspice
python couple.py $ngspice
python couple.py $ngspice broadband
python patterns.py $ngspice
python patterns.py $ngspice broadband
python turnaround.py $ngspice
python turnaround.py $ngspice broadband
python duplex.py $ngspice
python validate.py
```

To audit the existing results, unpack solver_evidence.zip into an empty scratch folder and start at report.py. The final validation independently reconstructs complex scattering parameters from all 56 archived voltage and current traces and checks the transient and cable results. The full frequency tables and a standalone [weak reverse deck](coupled.cir) accompany the summary. The earlier 2D nearest-track approximation in boards/sections.csv can assign a plated pin as reference copper or replace a bend with a straight line. Use the network analysis here for the cable interfaces.
