# Supervisor simulation

Run `py -3.12 -B verify.py` here with assertions enabled. The standard library test harness writes tests.csv and startup.csv. Use `py -3.12 index.py` to refresh structure.txt or `py -3.12 index.py tick` to query the Python AST for references. Entries show source line spans and ordered sets of syntactic calls within definitions, including nested definitions. Dynamic targets are unresolved.

## Test fixture

A 10 ms scheduler receives an already decoded status sample. A startup request must first be observed low. The ideal auxiliary contacts reproduce coil commands one tick later. The link charges exponentially toward a fixed 60.8 V through 100 Ω into 1 mF. These values are test assumptions. Negative closes first at 10 ms. Precharge begins at 20 ms, main positive is requested at 320 ms after reaching 95%, and precharge opens at 330 ms after positive feedback. The request clears at 900 ms and all contacts report open at 910 ms. The link remains charged in this model. A new start above 10% link voltage latches a fault.

## Fault logic

The 25 executable cases cover the nominal sequence, stale sensor or CAN data, open HVIL, packet integrity, failed pickup and release, unexpected closure, failed precharge, loss of feedback, link collapse, invalid SOC, cell excursions, current, temperature and donor gating. Tests.csv records elapsed simulation time from startup. Most run-state faults are injected at 600 ms and require all commands off and a persistent fault. The model has no software reset from fault. Feedback tracking allows 100 ms, with a separate 1 s precharge limit.

Synthetic limits are 3.0–4.2 V per cell, 0–50 °C, ±10 A, sensor age below 100 ms and command age below 200 ms. Rest balancing requires an explicit request, all contacts open, low link voltage, less than 0.1 A absolute current, all cells strictly between 3.2 and 4.1 V, temperature below 40 °C, and estimated SOC spread above 0.4 percentage points. The output is a one-based donor number. The separate twin evaluates this selection rule without the supervisory interlocks.

This is a discrete software model. It does not implement CAN encoding, physical interlocks, redundant shutdown paths, watchdogs, coil electronics, emergency interruption dynamics, insulation checks, contact bounce, a discharge circuit or a hardware safety case. Deasserted commands cannot establish that welded contacts are open. Thresholds are unvalidated and unsuitable for vehicle use.
