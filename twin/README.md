# 16S1P closed-loop experiment

Run from this directory in PowerShell with Python 3.12 on Windows. The lock file captures the tested environment. The script replaces local result files.

```powershell
py -3.12 -m venv ..\..\env
..\..\env\Scripts\python -m pip install uv
..\..\env\Scripts\uv pip install --python ..\..\env\Scripts\python.exe -r requirements.txt
$env:PYBAMM_DISABLE_TELEMETRY="true"
$env:MPLBACKEND="Agg"
..\..\env\Scripts\python pack.py
```

## Model transfer

A [PyBaMM Thevenin](https://docs.pybamm.org/en/stable/source/api/models/equivalent_circuit/thevenin.html) discharge at 1 A generates the open-circuit curve. The stock example curve is illustrative. Constant polarization resistance of 10 mΩ and capacitance of 3000 F allow exact exponential propagation over 5 s under held current. The script checks this recurrence's analytical step response against the PyBaMM terminal voltage with a 1 mV limit. Each pack cell then uses that reduced model, with independent seeded capacity and series resistance in cells.csv.

[liionpack](https://liionpack.readthedocs.io/en/latest/reference/) generates the circuit and solves its nodal equations every interval. topology.csv stores the initial network template. Each local donor current contributes its series resistance drop to the equivalent source. The common return current is solved iteratively from recovered donor power divided by summed cell terminal voltage. This idealizes return wiring. The solver includes 0.2 mΩ per contact and 0.1 mΩ per terminal in external discharge. Assertions check stack current and recovered power.

## Protocol

A two-state extended Kalman filter tracks SOC and polarization from terminal voltage with 2 mV RMS independent Gaussian noise, known currents and known cell parameters. Initial estimates have 2 percentage points standard deviation. The controller selects the highest estimated SOC every 5 s while estimated spread exceeds 0.4 percentage points. Only one donor may operate. Active mode draws 1 A and returns 80% of input power to all cells in series including the donor. Passive mode sinks a constant 100 mA. These are assumed operating points. Unequal current limits affect time and energy comparisons.

All cases start with 72–90% SOC, rest for six hours with the selected policy, then discharge at 2 A with balancing disabled until any cell reaches 3.1 V under load or 5% SOC. Convergence is the start of 60 consecutive balancing samples spanning at most one percentage point of true SOC. Blank means no qualifying interval. Logs retain one-minute samples. Capacity is quantized to 2.78 mAh. Loss covers only balancing electronics, excluding cell heat, contact losses and auxiliary loads. Delivered Wh integrates load power. The experiment isolates one initial condition with no aging, thermal feedback, switching ripple or parameter error. It cannot establish production limits or validate a specific cell.

## Recorded run

| Policy | Delivered Ah | Delivered Wh | Balancer loss Wh | Convergence min | SOC RMSE in percentage points |
|---|---:|---:|---:|---:|---:|
| Off | 2.992 | 175.129 | 0 | Never | 0.0145 |
| Passive | 2.992 | 174.875 | 2.405 | Beyond test window | 0.0145 |
| Active | 3.258 | 189.304 | 4.728 | 348.92 | 0.0143 |

The active case gained 0.267 Ah (8.91%) over the baseline. It dissipated more energy than passive over six hours because it processed about ten times the input energy. A normalized comparison at equal convergence requires a longer passive run. Maximum PyBaMM voltage discrepancy was 3.53 µV.

![SOC spread over time](range.svg)

## Equal convergence and estimator sensitivity

The target runs stop balancing immediately after the same 60 qualifying samples, then apply the 2 A discharge. This uses true SOC for an experimental stopping condition, unavailable on hardware. The passive window allows 85 hours and active allows 12 hours. Both use the same starting distribution. Quiescent draw and self-discharge are omitted, especially relevant for the long passive run.

The noise run quadruples voltage noise to 8 mV RMS and adjusts filter measurement variance accordingly. The stress run also perturbs the estimator's cell-specific capacity within ±3% and ohmic resistance within ±15%, independently sampled with seed 48. Both retain the fixed six-hour active window. Each additional run uses the exact series-circuit reduction between hourly liionpack cross-checks. The original three trials solve the full circuit every interval.

| Trial | Delivered Ah | Balancer loss Wh | Convergence min | SOC RMSE in percentage points |
|---|---:|---:|---:|---:|
| Passive to target | 2.978 | 23.118 | 3527.17 | 0.0114 |
| Active to target | 3.261 | 4.649 | 348.92 | 0.0144 |
| Active with noise | 3.261 | 4.728 | 349.33 | 0.0361 |
| Active with noise and mismatch | 3.261 | 4.728 | 349.25 | 0.2167 |

At equal convergence, active balancing reduced modeled balancing loss by 79.9%. Under combined stress the SOC error grew about fifteenfold. The nearly unchanged discharge capacity in these two runs is within one integration step of the nominal result and does not demonstrate robustness across packs.
