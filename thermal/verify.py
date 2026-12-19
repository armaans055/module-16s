from pathlib import Path
import hashlib
import pandas as pd
import numpy as np

folder = Path(__file__).resolve().parent
for line in (folder / "boards.sha256").read_text().splitlines():
    board, expected = line.split()
    assert hashlib.sha256((folder.parent / "boards" / (board + ".kicad_pcb")).read_bytes()).hexdigest() == expected
routes = pd.read_csv(folder / "routes.csv")
assert len(routes) == 30
assert np.allclose(routes.rms_A**2*routes.mOhm, routes.loss_mW, rtol=1e-5)
table = routes.pivot(index="net",columns="pitch_mm",values="mOhm")
print("max electrical refinement difference (%)", round(100*(table[.05]/table[.04]-1).abs().max(),3))
temp = pd.read_csv(folder / "temperatures.csv")
for board in ["master","monitor"]:
    samples = temp[temp.board == board]
    fine = samples[samples.pitch_mm == .5].sort_values("h_W_m2K")
    assert fine.peak_C.is_monotonic_decreasing
    assert np.allclose(samples.route_W, routes[(routes.pitch_mm==.04) & (routes.net.str.startswith("CELL") == (board=="monitor"))].loss_mW.sum()/1000,rtol=.0001)
    print(board, "mesh difference K", round(samples[samples.h_W_m2K==8].peak_C.diff().iloc[-1],3))
d = pd.read_csv(folder / "derating.csv")
assert len(d)==861
assert (d.below_65C == (d.peak_C<65)).all()
assert (d.below_85C == (d.peak_C<85)).all()
for (h,duty), sample in d[d.pitch_mm==.5].groupby(["h_W_m2K","duty"]):
    print(h, duty, "highest current mA below 65 and 85 degrees", sample[sample.below_65C].mA.max(),sample[sample.below_85C].mA.max())
bridge = pd.read_csv(folder / "bridge.csv")
assert len(bridge)==280
fine = bridge[bridge.board_mesh_mm == .5]
assert (fine[fine.scenario.isin(["nominal","degraded","warm lid","combined"])].board_C < 85).all()
assert (fine[fine.scenario == "nominal"].lid_C < fine[fine.scenario == "nominal"].board_C).all()
assert (fine[(fine.h==5)&fine.scenario.str.startswith("lost")].board_C < 85).all()
print("pass coupled lid sweep and contact-loss checks")
coil = pd.read_csv(folder/"coil.csv")
assert len(coil)==15 and (coil.mV<25).all()
assert np.allclose(coil.mV,.6*coil.mOhm)
print("max coil drop across grids and temperatures mV",coil.mV.max())
sweep = pd.read_csv(folder/"locations.csv")
assert len(sweep)==4256
selected = sweep[sweep.scenario.isin(["nominal","combined"])]
fine = selected[selected.mesh_mm==.5]
assert (selected.peak_C < 85).all()
lost = sweep[sweep.scenario.str.startswith("lost")]
assert (lost[(lost.mesh_mm==.5)&(lost.h==8)].peak_C<85).all()
assert (lost.peak_C<85).all()
for prefix in ["lost ","stress lost "]:
    trials = sweep[sweep.scenario.str.startswith(prefix)]
    assert len(trials)==12*16*7
    assert (trials.groupby(["mesh_mm","h","scenario"]).channel.nunique()==16).all()
    assert trials.peak_C.max()<85
    print(prefix,"worst over twelve paths, sixteen donor positions and seven grids",trials.peak_C.max())
common = sweep[sweep.scenario.str.startswith("pair lost ")]
assert len(common)==5*16*7 and common.peak_C.max()>85
print("paired loss maximum K above screen",common.peak_C.max()-85)
assert (sweep[(sweep.mesh_mm==.25)&(sweep.scenario=="combined")].channel.nunique()==16)
print("h=5 stress maxima",selected[selected.h==5].groupby(["mesh_mm","scenario"]).peak_C.max())
assert len(fine)==160
assert (fine[fine.h>=7].peak_C<85).all()
assert (fine[fine.h>=7].reduced_full_C<85).all()
assert (fine[fine.h==5].reduced_half_C<85).all()
for h in [5,6,7,8,15]:
    group = fine[fine.h==h]
    print(h,"maximum over donor positions without posts, nominal, combined",group.without_posts_C.max(),group[group.scenario=="nominal"].peak_C.max(),group[group.scenario=="combined"].peak_C.max())
    assert group.peak_C.max()<85
coupled = pd.read_csv(folder/"coil_heat.csv")
assert len(coupled)==6 and (coupled.corrected_mV<25).all()
print("largest corrected coil feed drop mV",coupled.corrected_mV.max())
refined = sweep[(sweep.mesh_mm==.25)&(sweep.h==5)].groupby("scenario").peak_C.max()
assert refined["combined"] < min(refined["fins only"],refined["pad only"],refined["flat combined"])
conductance = bridge[bridge.scenario=="combined"].lid_UA_W_K
assert (conductance > bridge[bridge.scenario=="combined"].h*.0352).all()
assert np.allclose(bridge[bridge.scenario=="flat combined"].lid_UA_W_K,bridge[bridge.scenario=="flat combined"].h*.0352)
print("refined peak reduction from seven-post flat control K",round(refined["flat combined"]-refined["combined"],3))
