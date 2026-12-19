from bridge import bridge
bridges = []
positions = []
coil_heat = []
from pathlib import Path
import sys
import json
import hashlib
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from matplotlib.path import Path as Polygon
import matplotlib.pyplot as plt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve

folder = Path(__file__).resolve().parent
work = Path(sys.argv[1])
thickness = np.array([.035, .0152, .0152, .035])
rho = 1.724e-5
loads = {
    "master": [("J1.4", "F1.1", .6), ("F1.2", "D1.2", .6), ("D1.1", "J5.1", .6),
               ("J5.2", "U5.16", .2), ("J5.3", "U5.15", .2), ("J5.4", "U5.14", .2)],
    "monitor": [("J11.2", "T1.1 T1.2", 1.), ("U1.17", "J11.1", 1.),
                ("T1.3 T1.4", "U1.13 U1.14 U1.15 U1.16", 1.6), ("T1.5", "D1.2", .25)]
}
sources = {
    "master": {"U1": .18, "U2": .09, "U3": .08, "U4": .08, "U5": .6, "D1": .24},
    "monitor": {"U1": .35, "T1": .2, "D1": .08, "R31": .792, "U17": .15, "Q101": 1.1, "R102": .266, "R103": .266, "R104": .266, "R105": .266}
}


def laplacian(a, b, g, n):
    return coo_matrix((np.r_[g,g,-g,-g], (np.r_[a,b,a,b], np.r_[a,b,b,a])), shape=(n,n)).tocsr()


def circuit(board, src, sink, amps, dx):
    pads = board["pads"]
    net = pads[src.split()[0]][0]
    shapes, barrels = board["routes"][net]
    nodes = set()
    for k, poly in shapes:
        vertices = np.array(poly) / dx
        low = np.floor(vertices.min(0)).astype(int)
        high = np.ceil(vertices.max(0)).astype(int)
        xx, yy = np.mgrid[low[0]:high[0]+1,low[1]:high[1]+1]
        grid = np.c_[xx.ravel(), yy.ravel()]
        inside = grid[Polygon(vertices).contains_points(grid + .5)]
        nodes.update((k,int(x),int(y)) for x,y in inside)
    index = {v:i for i,v in enumerate(sorted(nodes))}
    edges = []
    for (k,x,y),i in index.items():
        for other in [(k,x+1,y),(k,x,y+1)]:
            if other in index:
                edges.append((i,index[other],thickness[k]/rho))
    for (x,y), drill in barrels:
        for k, span in enumerate([.2355,1.0802,.2355]):
            a = index[k,int(x/dx),int(y/dx)]
            b = index[k+1,int(x/dx),int(y/dx)]
            edges.append((a,b,np.pi*drill*.02/(rho*span)))
    a,b,g = np.array(edges).T
    a,b = a.astype(int), b.astype(int)
    n = len(nodes)
    K = laplacian(a,b,g,n)
    _,labels = connected_components(K)
    k,x,y = np.array(list(index)).T
    x,y = (x+.5)*dx,(y+.5)*dx
    inj = np.zeros(n)
    for terminals, sign in [(src,1),(sink,-1)]:
        for pad in terminals.split():
            assert pads[pad][0] == net
            px,py = pads[pad][1]
            contact = (k == 0) & (np.hypot(x-px,y-py) < .14)
            assert contact.any(), pad
            inj[contact] += sign * amps / (contact.sum()*len(terminals.split()))
    roots = np.unique(labels[inj != 0])
    assert len(roots) == 1, (net, roots)
    live = labels == roots[0]
    live[np.flatnonzero(inj < 0)[0]] = False
    v = np.zeros(n)
    v[live] = spsolve(K[live][:,live],inj[live])
    loss = g * (v[a]-v[b])**2
    assert np.max(abs(K@v-inj)) < 1e-7
    assert abs(loss.sum() - inj@v) < 1e-8
    planar = k[a] == k[b]
    j = np.abs(g[planar]*(v[a[planar]]-v[b[planar]])) / (dx*thickness[k[a[planar]]])
    res = loss.sum()/amps**2
    record = dict(net=net, source=src, sink=sink, pitch_mm=dx, rms_A=amps, mOhm=1000*res, drop_mV=1000*amps*res, loss_mW=1000*loss.sum(), peak_axis_A_mm2=j.max(), A_at_25mV=.025/res)
    return record, ((x[a]+x[b])/2, (y[a]+y[b])/2, loss)


def heat(board, name, effects, pitch, h):
    w, height = board["size"]
    scale = 20
    nx, ny = int(w/pitch), int(height/pitch)
    block = int(pitch*scale)
    conductance = np.full((ny,nx), .3*.0014858)
    for polys, t in zip(board["copper"],thickness):
        img = Image.new("L",(w*scale,height*scale))
        draw = ImageDraw.Draw(img)
        for poly in polys:
            for m, points in enumerate(poly):
                if len(points) >= 3:
                    draw.polygon((np.array(points)*scale).ravel().tolist(), fill=int(m==0))
        coverage = np.asarray(img).reshape(ny,block,nx,block).mean((1,3))
        conductance += 390*t/1000*coverage
    area = (pitch/1000)**2
    indices = np.arange(nx*ny).reshape(ny,nx)
    a = np.r_[indices[:-1].ravel(),indices[:,:-1].ravel()]
    b = np.r_[indices[1:].ravel(),indices[:,1:].ravel()]
    k = conductance.ravel()
    L = laplacian(a,b,2/(1/k[a]+1/k[b]),len(k))
    L.setdiag(L.diagonal()+2*h*area)
    y,x = (np.indices((ny,nx))+.5)*pitch
    component = np.zeros_like(x)
    donor = np.zeros_like(x)
    pass_device = np.zeros_like(x)
    ballast = np.zeros_like(x)
    for ref,power in sources[name].items():
        px,py = board["parts"][ref]
        patch = (abs(x-px)<=2) & (abs(y-py)<=2)
        component[patch] += power/patch.sum()
        if name == "monitor" and ref in ["T1", "D1", "U1", "R31"]:
            donor[patch] += power/patch.sum()
        if ref == "Q101":
            pass_device[patch] += 1/patch.sum()
        if ref.startswith("R10"):
            ballast[patch] += 1/patch.sum()
    cu = np.zeros_like(x)
    for xx,yy,loss in effects:
        np.add.at(cu,((yy/pitch).astype(int),(xx/pitch).astype(int)),loss)
    rises = spsolve(L, np.c_[component.ravel(),cu.ravel(),pass_device.ravel(),ballast.ravel(),donor.ravel()])
    assert np.allclose(rises[:,:2].sum(0)*2*h*area,[component.sum(),cu.sum()])
    total = rises[:,:2].sum(1).reshape(ny,nx)
    if name == "master":
        xx,yy,edge_loss = effects[2]
        assert loads["master"][2][0]=="D1.1"
        ix,iy = (xx/pitch).astype(int),(yy/pitch).astype(int)
        coil_loss = np.zeros_like(x)
        np.add.at(coil_loss,(iy,ix),edge_loss)
        field = spsolve(L,coil_loss.ravel()).reshape(x.shape)
        assert np.isclose(field.sum()*2*h*area,coil_loss.sum())
        resistance_scale = 1.
        for _ in range(8):
            coupled = 25+total+field*(resistance_scale-1)
            temp = np.average(coupled[iy,ix],weights=edge_loss)
            resistance_scale = 1+.00393*(temp-20)
        assert abs(25+total.max()-coupled.max())<.1
        coil_heat.append(dict(pitch_mm=pitch,h=h,weighted_C=temp,route_peak_C=coupled[iy,ix].max(),
                              coil_only_peak_rise_K=field.max()*resistance_scale,
                              corrected_mV=1000*coil_loss.sum()*resistance_scale/.6,master_peak_C=coupled.max()))
    if name == "monitor":
        template = donor + cu
        x0,y0 = board["parts"]["U1"]
        moved = []
        for channel in range(1,17):
            cx,cy = board["parts"][f"U{channel}"]
            dx,dy = cx-x0, cy-y0
            for ref, n in [("R",31),("D",1),("T",1)]:
                assert np.allclose(np.subtract(board["parts"][ref+str(n+channel-1)],board["parts"][ref+str(n)]),[dx,dy])
            moved.append(np.roll(template,(round(dy/pitch),round(dx/pitch)),axis=(0,1)).ravel())
        operating = spsolve(L,np.column_stack(moved))
        assert np.allclose(operating.sum(0)*2*h*area, template.sum())
        assert np.allclose(operating[:,0],rises[:,4]+rises[:,1])
        standby = total.ravel()-operating[:,0]
        bridge(folder,laplacian,L,x,y,pitch,h,total,board,bridges,standby,operating,positions,standby+(.025*(62.2-880*.025)-1.1)*rises[:,2]+(.025**2*220-.266)*rises[:,3])
        base = total.ravel() - 1.1*rises[:,2] - .266*rises[:,3]
        for duty in [0,.1,1]:
            baseline = base - (1-duty)*(rises[:,4]+rises[:,1])
            for ma in range(0,41):
                current = ma/1000
                q = current*(67.2-5-880*current)
                r = current**2 * 220
                peak = 25 + (baseline + q*rises[:,2] + r*rises[:,3]).max()
                derating.append(dict(duty=duty,pitch_mm=pitch,h_W_m2K=h,mA=ma,Q101_W=q,each_R_W=r,peak_C=peak,below_65C=peak<65,below_85C=peak<85))
    limits = np.sqrt(np.maximum(0,40-rises[:,0])/np.maximum(1e-20,rises[:,1]))
    i,j = np.unravel_index(total.argmax(),total.shape)
    return dict(board=name, pitch_mm=pitch, h_W_m2K=h, package_W=component.sum(), route_W=cu.sum(), peak_C=25+total.max(), x_mm=x[i,j], y_mm=y[i,j], route_only_rise_K=rises[:,1].max(), multiplier_at_65C=limits.min()), total


electric, thermal, manifest, derating = [], [], [], []
for name in loads:
    board = json.loads((work/(name+".json")).read_text())
    file = folder.parent/"boards"/(name+".kicad_pcb")
    assert hashlib.sha256(file.read_bytes()).hexdigest() == board["sha256"]
    manifest.append(name + " " + board["sha256"])
    for dx in [.1,.05,.04]:
        effects = []
        for src,sink,amps in loads[name]:
            row, energy = circuit(board,src,sink,amps,dx)
            electric.append(row)
            effects.append(energy)
            print(name, row["net"], round(row["mOhm"],3), flush=True)
    for pitch,h in [(1.,8),(.5,5),(.5,6),(.5,7),(.5,8),(.5,15)]+([(.25,5)] if name=="monitor" else []):
        row,z = heat(board,name,effects,pitch,h)
        thermal.append(row)
        print(row, flush=True)
        if pitch == .5 and h == 8:
            w,height = board["size"]
            fig,ax = plt.subplots(figsize=(9,6))
            im = ax.imshow(z+25,extent=(0,w,height,0),cmap="inferno")
            fig.colorbar(im,ax=ax,label="Board temperature (°C)",shrink=.8)
            for ref in sources[name]:
                ax.annotate(ref,board["parts"][ref],xytext=(3,-10),textcoords="offset points",color="white",bbox=dict(fc="black",alpha=.55,pad=1))
            ax.set(title=f"{name.title()}   /   25 °C ambient, h = 8 W/m²K per face",xlabel="x (mm)",ylabel="y (mm)")
            fig.tight_layout()
            fig.savefig(folder/(name+".png"),dpi=160)
pd.DataFrame(electric).to_csv(folder/"routes.csv",index=False,float_format="%.6g")
pd.DataFrame(thermal).to_csv(folder/"temperatures.csv",index=False,float_format="%.6g")
(folder/"boards.sha256").write_text("\n".join(manifest)+"\n")

pd.DataFrame(derating).to_csv(folder/"derating.csv",index=False,float_format="%.6g")

pd.DataFrame(bridges).to_csv(folder/'bridge.csv',index=False,float_format='%.7g')
coil = pd.DataFrame(electric)
coil = coil[coil.net=="+12V_COIL"]
sweep = []
for _, row in coil.iterrows():
    for temperature in [20,40,60,85,105]:
        resistance = row.mOhm*(1+.00393*(temperature-20))
        sweep.append(dict(pitch_mm=row.pitch_mm,copper_C=temperature,mOhm=resistance,
                          mV=.6*resistance,mW=.36*resistance,A_at_25mV=25/resistance))
pd.DataFrame(sweep).to_csv(folder/"coil.csv",index=False,float_format="%.7g")

pd.DataFrame(positions).to_csv(folder/"locations.csv",index=False,float_format="%.7g")

pd.DataFrame(coil_heat).to_csv(folder/"coil_heat.csv",index=False,float_format="%.7g")
