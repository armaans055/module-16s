import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

frequency, driven, adjacent = np.loadtxt("response.txt", skiprows=1).T
fig, ax = plt.subplots(figsize=(8, 4.4), layout="constrained")
ax.semilogx(frequency, driven, label="Cell 8 · driven", color="#006958", lw=2.4)
ax.semilogx(frequency, adjacent, label="Cell 9 · adjacent", color="#b55413", lw=2.4)
ax.axvline(6891.738, color="#536379", ls="--")
ax.text(7900, -48, "6.89 kHz corner", color="#34445a")
ax.set(xlabel="Frequency (Hz)", ylabel="Response to cell 8 excitation (dB)", xlim=(10, 1e7), ylim=(-70, 4))
ax.set_title("16-cell differential filter response", loc="left", weight="bold", pad=14)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(alpha=0.22)
ax.legend(frameon=False, loc="lower center", ncol=2)
fig.savefig("filter.png", dpi=180)

from pathlib import Path

if Path("na5743.raw").exists():
    header, data = Path("na5743.raw").read_bytes().split("Binary:\n".encode("utf-16-le"), 1)
    columns = [line.split()[1] for line in header.decode("utf-16-le").split("Variables:\n")[-1].splitlines() if line.strip()]
    samples = np.frombuffer(data, dtype=[("time", "<f8"), ("values", "<f4", len(columns)-1)])
    t = np.abs(samples["time"]) * 1e6
    selected = (np.cumsum(np.diff(t, prepend=0) < 0) == 1) & (t >= 500) & (t <= 530)
    traces = [samples["values"][selected, columns.index(k)-1] for k in ["V(sw)", "I(Lp)", "I(Vpack)"]]
    np.savetxt("switching.csv", np.column_stack([t[selected], *traces]), delimiter=",", header="time_us,switch_V,primary_A,return_A", comments="")
window, *traces = np.loadtxt("switching.csv", delimiter=",", skiprows=1).T
fig, axes = plt.subplots(3, 1, sharex=True, figsize=(8, 5.6), layout="constrained")
for ax, trace, label, color in zip(axes, traces, ["Switch (V)", "Primary (A)", "Return (A)"], ["#34445a", "#006958", "#b55413"]):
    ax.plot(window, trace, color=color, lw=1.4)
    ax.set_ylabel(label)
    ax.set_xlim(500,530)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=.2)
axes[0].set_title("LT8584  ·  3.8 V cell to 60.8 V stack", loc="left", weight="bold", pad=14)
axes[-1].set_xlabel("Time (µs)")
fig.savefig("switching.png", dpi=180)
