# Routed copper and steady board temperatures

**Engineering screen only.** Neither current ratings nor junction temperature limits have been validated. Verify supply loading, package temperature, clamp waveforms, airflow and stack voltage before release.

For donor position 1 without the added thermal bridge, at 25 °C ambient with 8 W/(m² K) convection per face, the master peaks at 63.12 °C and the monitor reaches 94.96 °C near Q101. The modeled route losses alone raise board temperature by less than 0.7 K. Package dissipation dominates.

| Board | Current assumptions | Heat applied at footprint origins |
|---|---|---|
| Master | 0.6 A shared feed, three 0.2 A low-side returns | U1 0.18 W, U2 0.09 W, U3 and U4 0.08 W each, U5 0.60 W, D1 0.24 W |
| Monitor | 1 A on cell 1 positive and negative leads, 1.6 A RMS switched primary, 0.25 A RMS secondary lead | U1 0.35 W, T1 0.20 W, D1 0.08 W, R31 0.792 W, U17 0.15 W, Q101 1.10 W and R102–105 0.266 W each |

The simultaneous stress case combines a clamp loss corner with estimated component losses independently of the twin's assumed conversion efficiency. External coils, shunt and precharge resistor heat are excluded.

![Master temperatures](master.png)

![Monitor temperatures](monitor.png)

## Continuous balancing and single-contact faults

**Use h ≥ 8 W/(m² K) per PCB face and as the reference for the outer cover at 25 °C ambient.** All individually detached contact cases remain below the 85 °C board screen in this simulation, including weak cooling at h = 5. The hottest single fault reaches 81.20 °C on the refined grid. Loss of both paths on one component can still overheat the board.

| Reference h in W/(m² K) | No posts °C | All intact °C | One open °C | Stress intact °C | Stress plus one open °C | Stress plus both paths open on one package °C |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 113.77 | 76.58 | 76.76 | 77.32 | 79.33 | 95.87 |
| 6 | 108.08 | 73.34 | 73.47 | 73.83 | 76.15 | 91.27 |
| 7 | 103.51 | 70.78 | 70.88 | 71.12 | 73.90 | 88.05 |
| 8 | 99.73 | 68.70 | 68.77 | 68.94 | 72.06 | 85.62 |
| 15 | 83.81 | 60.24 | 60.26 | 60.28 | 64.42 | 75.17 |

Each value is the worst over all 16 continuously active single-donor positions and applicable faults on a 0.5 mm PCB grid with 1 mm lid cells. Package loads and currents remain fixed. Combined stress doubles pad, contact and lid bond resistance and adds 3 W of uniform lid heating. An open path has 10¹² K/W series resistance. This models loss of thermal conduction without a detached part moving into another component.

### Refined weak-cooling case

At h = 5, the 0.25 mm board and 0.5 mm lid meshes give 76.88 °C nominal, 77.06 °C with one path lost, 77.59 °C under combined stress and 81.20 °C under combined stress with one path lost. The latter occurs at Q101 with path A detached and donor 15 operating continuously. The 3.80 K margin exceeds the 1.87 K difference between the two finest grids. The model does not measure uncertainty from lid pressure, ceramic tolerances, internal air heating, package geometry or airflow. A full loss of both Q101 paths reaches 98.28 °C. Mechanical retention, sensing and protective shutdown remain essential.

The original seven posts with flat cover and 0.5 mm, 4 W/(m K) pads reach 83.55 °C in refined intact stress. The original seven posts with upgraded pads alone reach 81.18 °C. Fins alone give 78.62 °C. Fins and upgraded pads together give 77.59 °C. Splitting the contacts retains that intact performance and adds a second path at each of the five packages most sensitive to detachment.

The solver translates the first converter's heat and Joule-loss template to each channel after checking actual U, R, D and T positions from KiCad. The copper spreading field uses the full board. Local electrical losses of channels 2–16 are assumed equal to channel 1. locations.csv contains 4,256 records. The seven grid and cooling combinations cover 12 individual failures, the same 12 failures under combined stress, five common-mode failures, intact cases and historical controls. The additional 25 mA and duty sensitivity columns are alternatives. All reported maxima above retain full supply dissipation and full donor duty. The maps show position 1.

## Heat paths to the finite lid

![Donor 1 before and after at h = 5](bridge.png)

The monitor retains 3.736 W of package heating and 0.02137 W of selected conductor losses. Two separate finite-volume sheets model the board and the 220 × 160 × 3 mm aluminum cover base. Aluminum conductivity is 160 W/(m K). The board sees 25 °C internal air on both faces. The lid underside and outer edges reject no heat apart from contact transfers. Cell heating, airflow around fasteners, fouling and enclosed air recirculation require independent evaluation.

The 14 integral 200 × 2 × 15 mm ribs provide 0.084 m² of additional long side area. Fin ends are omitted. The ribbed 200 × 152 mm region receives 75% of reference h over its projected area, including fin tips in place of roots. Unobstructed margins retain full h. Side area receives 50% of reference h to represent channel restriction. These multipliers are assumptions, not measured airflow data. The solver applies side losses locally at the rib roots. A straight rectangular fin with an adiabatic tip gives efficiency tanh(mL)/(mL), where m² = 2 h_side /(k t), t is 2 mm and L is 15 mm. The resulting total lid conductance at h = 5 is 0.348 W/K versus 0.176 W/K flat. This calculation assumes aluminum continuity and no bolted fin interface.

The solver computes unit-power influence fields for seven 4 × 4 mm board source patches, twelve distinct lid bond patches and the uniform lid load. The two branches on each paired component share its 25 K/W package allowance. Each branch has a separate pad, ceramic tip, shaft and lid bond. A and B are mechanically separate but the shared package temperature and overlapping heat fields couple them thermally. The solver includes these mutual terms and checks transfer resistance, PCB loss balance and lid rejection. The package allowance is an assumption. The common temperature approximation does not resolve local hot spots within a package or the spreading penalty of partial contact.

| Per-path geometry | Q101 A or B | R31–R34 A or B | R102 or R104 |
|---|---:|---:|---:|
| Pad and tip section | 3 × 2.6 mm | 2.5 × 2.5 mm | 4 × 1.8 mm |
| Tip length | 4.5 mm | 13 mm | 4.5 mm |
| Shaft section | 8 × 5.5 mm | 5.5 × 8 mm | 6 × 6 mm |
| Shaft length | 43.9 mm | 36.5 mm | 45.0 mm |

Each path uses a 0.4 mm installed pad modeled at 7 W/(m K) using [Henkel's TGP 7000ULM rating](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-gap-pad-tgp-7000ulm/114384IB.html), contact resistivity of 0.00015 m² K/W divided by pad area and aluminum nitride at 120 W/(m K). The assumed lid bond contribution is 2 K/W at the prior 64 mm² paired-package footprint, scaled inversely with bond area to 2.91 K/W per 44 mm² branch. Unsplit R102 and R104 retain a 2 K/W allowance. The equivalent path resistance columns in bridge.csv include the common package term and the parallel branches, excluding spatial lid spreading. Fluxes there are signed sums per package. Negative values indicate local lid heating of the board. Verify independent contact pressure, insulation and retention on the [mechanical model](../mechanical/README.md).

## Layout revision comparison

The earlier PCB hashes began with 85671a98f82b for master and 24fb255d9b07 for monitor. The updated hashes are in boards.sha256. Both simulations use identical load assumptions, 40 µm electrical pitch, 0.5 mm thermal pitch, 25 °C ambient and 8 W/(m² K) per face.

| Metric | Earlier routing | With Q101 spreader and wider coil feed |
|---|---:|---:|
| Monitor peak | 99.19 °C | 94.96 °C |
| Master peak | 63.16 °C | 63.12 °C |
| +12V_COIL resistance | 121.06 mΩ | 22.21 mΩ |
| +12V_COIL drop at 0.6 A | 72.64 mV | 13.33 mV |
| Selected master route losses | 57.63 mW | 22.05 mW |
| Monitor supply below 65 °C at 10% duty | 15 mA | 16 mA |
| Monitor supply below 85 °C at continuous duty | 25 mA | 28 mA |

The spreader with 0.8 mm pour clearance reduces the predicted monitor peak by 4.23 K. The wider feed cuts the modeled voltage drop by 81.7%. The pass stage still exceeds the 85 °C screen at the headline dissipation, and the coil feed meets the chosen 25 mV budget.

## Supply sensitivity without posts

The sweep uses a 67.2 V stack and 5 V output. Q101 loss equals I × (62.2 − 880 I) and each series resistor dissipates 220 I² with I in amperes. U17 remains at 0.15 W to isolate supply heating. Zero current is a mathematical intercept. Duty scales the active converter, local route and clamp losses together, approximating rapid cycling relative to thermal time constants. No pulse-duration capability is established.

Highest sampled supply current in mA below each chosen board threshold follows. The sweep uses 1 mA steps from 0 to 40 mA with 0.5 mm thermal pitch. A dash means even zero supply dissipation exceeds the screen. Neither threshold represents a component rating.

| Convection per face W/(m² K) | 10% duty, 65 °C | 10% duty, 85 °C | Continuous, 65 °C | Continuous, 85 °C |
|---:|---:|---:|---:|---:|
| 5 | 14 | 23 | — | — |
| 8 | 16 | 28 | — | 28 |
| 15 | 21 | 38 | — | 38 |

Reducing pass-stage current alone cannot achieve the 65 °C screen under continuous clamp dissipation. The master reaches 68.62 °C at the weaker 5 W/(m² K) boundary. See derating.csv for 861 cases including idle and coarse-grid comparisons.

## Current paths

KiCad supplies the selected nets' track, via and pad contours. SciPy solves a four-layer resistive grid at 100, 50 and 40 µm pitch. Resistivity is 17.24 nΩ m, outer copper 35 µm and inner copper 15.2 µm. Neighboring squares connect with conductance equal to thickness divided by resistivity. Through barrels use drill circumference, 20 µm assumed plating and layer-center separations. Terminal injection uses 0.14 mm radius patches centered on front-side pads. Multiple terminals share current equally. Holes are idealized as filled contacts. Plane returns and unlisted nets are excluded from electrical losses. High-frequency effects, temperature dependence, contact resistance and detailed barrel crowding are omitted.

At 40 µm pitch, the 25 mV single-route budget implies approximately 1.13 A on +12V_COIL. CELL1_PWR_P drops about 12 mV at 1 A. A_at_25mV is a voltage budget only. Peak axis current density is mesh dependent near injection sites. The largest resistance change between the two finest grids is 8.2%. Refine terminal contacts and narrow traces before relying on absolute values.

### Hot coil-feed resistance

The D1.1 to J5.1 path alone meets the 25 mV budget at 0.6 A across all 15 mesh and temperature combinations. coil.csv scales copper resistance uniformly with an assumed temperature coefficient of 0.00393/K relative to 20 °C. The 40 µm grid predicts 13.33 mV at 20 °C, 16.73 mV at 85 °C and 17.78 mV at 105 °C. The largest result on any grid is 18.27 mV. This sensitivity check prescribes the conductor temperature independently of the steady board solve. It excludes diode, fuse, connector, upstream and return drops. No whole-circuit voltage budget is implied.

A separate first-order feedback calculation in coil_heat.csv uses the solver's local temperature weighted by the feed's original edge losses. Eight iterations update a single resistance multiplier and its contribution to board heating. The remaining loads stay fixed. At h = 8 the weighted temperature is 34.49 °C and the highest sampled feed temperature is 44.14 °C. Feed loss alone adds at most 0.16 K, yielding 14.08 mV corrected drop. At h = 5 the corresponding values are 39.69 °C, 49.90 °C, 0.20 K and 14.36 mV. This approximation retains the original current distribution. It cannot resolve individual barrel temperatures or contact heating.

## Thermal model

KiCad converts the four copper layers including filled zones to polygons. Masks sampled at 50 µm produce local area fractions. A projected finite-volume sheet combines copper at 390 W/(m K) with 1.4858 mm dielectric at 0.3 W/(m K). Faces between adjacent cells use harmonic mean conductance. Board edges are insulated. Both faces reject heat by convection. Heat enters at electrical edge midpoints and nominal 4 × 4 mm patches centered on each footprint. The projection may overstate lateral spreading. It omits package geometry, through-thickness gradients, drilled voids, thermal interface resistance, radiation and enclosure conduction.

The sparse solver checks terminal connectivity, Kirchhoff residuals, injected power against Joule loss and applied heat against convection. Refining thermal pitch from 1 to 0.5 mm changes peak temperature by 0.40 K for master and 2.38 K for monitor. The multiplier_at_65C column scales route currents together while holding package dissipation constant. Zero means the fixed sources alone exceed the screen. The multiplier cannot establish real current capacity because component dissipation also changes with load.

## Reproduce

From this directory, set the interpreter variables to KiCad 10 Python with pcbnew and a separate Python 3.12 environment using ../twin/requirements.txt. Keep assertions enabled.

```powershell
$cache = Join-Path $env:TEMP "module16-thermal"
& $kicadPython extract.py $cache
$env:MPLBACKEND = "Agg"
& $numericPython solve.py $cache
& $numericPython verify.py
```

boards.sha256 records the exact PCB bytes including line endings. Regenerate after board changes. checks.txt records refinement and threshold checks. Both maps plot numerical solver fields.



