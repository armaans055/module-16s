from pathlib import Path
import numpy as np
import pandas as pd
import pybamm as pb
import liionpack as lp
import matplotlib.pyplot as plt

root = Path(__file__).parent
rng = np.random.default_rng(42)
n = 16
dt = 5
q = rng.uniform(4.35, 4.65, n)
r = rng.uniform(.014, .022, n)
z0 = rng.permutation(np.linspace(.72, .90, n))
pd.DataFrame(dict(Ah=q, ohm=r, soc=z0)).to_csv(root / "cells.csv", index=False)
model = pb.equivalent_circuit.Thevenin()
params = model.default_parameter_values
params.update({"Initial SoC": .98, "Cell capacity [A.h]": 4.5,
               "Current function [A]": 1., "R0 [Ohm]": .018,
               "R1 [Ohm]": .01, "C1 [F]": 3000.,
               "Lower voltage cut-off [V]": 2.0, "Entropic change [V/K]": 0.})
t = np.arange(0, 15801, dt)
sol = pb.Simulation(model, parameter_values=params).solve([0, 15800])
grid = sol["SoC"](t)[::-1]
curve = sol["Open-circuit voltage [V]"](t)[::-1]
a = np.exp(-dt / 30)
error = max(abs(sol["Battery voltage [V]"](t) - curve[::-1] + .018 + .01 * (1 - np.exp(-t / 30))))
print("pulse error V", error)
assert error < .001
net = lp.setup_circuit(Np=1, Ns=n, Rc=.0002, Rt=.0001)
vi = net.desc.str.startswith("V")
net.loc[net.desc.str.startswith("Ri"), "value"] = r
ii = net.desc == "I0"
net.to_csv(root / "topology.csv", index=False)


def ocv(z):
    return np.interp(z, grid, curve)


def trial(mode, hours=6, mismatch=0, sigma=.002, target=False):
    name = mode + ("_target" if target else "_stress" if mismatch else "_noise" if sigma > .002 else "")
    calibration = np.random.default_rng(48)
    qhat = q * (1 + calibration.uniform(-mismatch, mismatch, n))
    rhat = r * (1 + calibration.uniform(-5*mismatch, 5*mismatch, n))
    deadline = hours * 3600
    noise = np.random.default_rng(85)
    z = z0.copy()
    p = np.zeros(n)
    x = np.column_stack((z + noise.normal(0, .02, n), p))
    cov = np.tile(np.diag([.02**2, .004**2]), (n, 1, 1))
    f = np.diag([1, a])
    loss = ah = wh = squared = 0.
    convergence = None
    count = 0
    trace = []
    for s in range(0, deadline + 14400, dt):
        balancing = s < deadline
        load = 0 if balancing else 2
        donor = np.zeros(n)
        if balancing and mode != "off":
            j = x[:, 0].argmax()
            if x[j, 0] - x[:, 0].min() > .004:
                donor[j] = 1 if mode == "active" else .1
        source = ocv(z) - p - donor * r
        eta = .8 if mode == "active" else 0
        back = 0.
        for _ in range(5):
            v = source - (load - back) * r
            back = eta * (v @ donor) / v.sum()
        if name == mode or s % 3600 == 0:
            net.loc[vi, "value"] = source
            net.loc[ii, "value"] = load - back
            _, amps, _, terminal, _ = lp.solve_circuit(net)
            assert abs(terminal.item() - source.sum() + (load - back) * (r.sum() + .0034)) < 1e-6
        else:
            amps = np.full(n, back - load)
            terminal = source.sum() - (load - back) * (r.sum() + .0034)
        i = donor - amps
        v = ocv(z) - p - i * r
        assert abs(back * v.sum() - eta * (v @ donor)) < 1e-7
        assert max(abs(amps + load - back)) < 1e-7
        if v.min() <= 3.1 or z.min() <= .05:
            break
        measurement = v + noise.normal(0, sigma, n)
        h = np.column_stack(((ocv(x[:, 0] + .001) - ocv(x[:, 0] - .001)) / .002, -np.ones(n)))
        ph = (cov @ h[:, :, None])[:, :, 0]
        k = ph / ((ph * h).sum(axis=1) + sigma**2)[:, None]
        x += k * (measurement - ocv(x[:, 0]) + x[:, 1] + i * rhat)[:, None]
        cov -= k[:, :, None] * ph[:, None, :]
        squared += np.mean((x[:, 0] - z)**2)
        spread = np.ptp(z)
        count = count + 1 if spread <= .01 and balancing else 0
        if count == 60 and convergence is None:
            convergence = (s - 59 * dt) / 60
            if target:
                deadline = s + dt
        trace.append([s, spread * 100, loss, ah, terminal.item(), back, donor.sum(), *z, *x[:, 0]])
        loss += (1 - eta) * (v @ donor) * dt / 3600
        ah += load * dt / 3600
        wh += terminal.item() * load * dt / 3600
        z -= i * dt / (q * 3600)
        p = a * p + (1 - a) * .01 * i
        x[:, 0] -= i * dt / (qhat * 3600)
        x[:, 1] = a * x[:, 1] + (1 - a) * .01 * i
        cov = f @ cov @ f.T + np.diag([1e-10, 1e-9])
    else:
        raise RuntimeError("no discharge limit reached")
    table = pd.DataFrame(trace, columns=["s", "spread_pp", "loss_Wh", "Ah", "V", "return_A", "donor_A"] + [f"{key}{j+1}" for key in ["soc", "ekf"] for j in range(n)])
    table.iloc[::12].to_csv(root / (name + ".csv"), index=False, float_format="%.7g")
    plt.plot(table.s / 3600, table.spread_pp, label=mode)
    return [name, ah, wh, loss, convergence, 100 * np.sqrt(squared / len(trace))]


results = pd.DataFrame([trial(m) for m in ("off", "passive", "active")], columns=["mode", "Ah", "Wh", "balancer_loss_Wh", "convergence_min", "soc_rmse_pp"])
results["gain_Ah"] = results.Ah - results.Ah.iloc[0]
results.to_csv(root / "results.csv", index=False, float_format="%.6g")
print(results.to_string(index=False))
plt.axvline(6, linestyle=":", color="gray", label="2 A discharge begins")
plt.xlabel("Elapsed time (hours)")
plt.ylabel("Cell SOC range (percentage points)")
plt.legend()
plt.tight_layout()
plt.savefig(root / "range.svg")

extra = pd.DataFrame([trial("passive", hours=85, target=True), trial("active", hours=12, target=True), trial("active", sigma=.008), trial("active", mismatch=.03, sigma=.008)], columns=results.columns[:-1])
extra.to_csv(root / "sensitivity.csv", index=False, float_format="%.6g")
print(extra.to_string(index=False))
