import numpy as np
from scipy.sparse.linalg import spsolve
import matplotlib.pyplot as plt


def bridge(folder, laplacian, L, x, y, pitch, h, uncooled, board, results, standby, operating, sweep, reduced):
    refs = ["Q101","R31","R32","R33","R34","R104","R102"]
    positions = [board["parts"][r] for r in refs]

    def patches(xs, ys, width, offset):
        columns = []
        for j,(px,py) in enumerate(positions):
            span = 6 if offset and j>=5 else width
            area = ((abs(xs-px-offset) <= span/2) & (abs(ys-py-offset) <= span/2)).ravel()
            columns.append(area/area.sum())
        return np.column_stack(columns)

    contact = patches(x, y, 4, 0)
    response = spsolve(L, contact)
    mesh = 2*pitch
    nx, ny = int(220/mesh), int(160/mesh)
    sy, sx = (np.indices((ny,nx))+.5)*mesh
    pads = patches(sx, sy, 8, 10)
    branches = [(i,side) for i in range(7) for side in ([-1,1] if i<5 else [0])]
    mapping = np.array([i for i,side in branches])
    labels = [refs[i]+{-1:"A",1:"B",0:""}[side] for i,side in branches]
    footprints = []
    for i,side in branches:
        px,py = positions[i]
        dx,dy = (0,3.1*side) if i==0 else (3.1*side,0)
        w,d = (8,5.5) if i==0 else ((5.5,8) if i<5 else (6,6))
        wx = np.clip(np.minimum(sx+mesh/2,px+10+dx+w/2)-np.maximum(sx-mesh/2,px+10+dx-w/2),0,mesh)
        wy = np.clip(np.minimum(sy+mesh/2,py+10+dy+d/2)-np.maximum(sy-mesh/2,py+10+dy-d/2),0,mesh)
        weighted = wx*wy
        assert np.isclose(weighted.sum(),w*d)
        footprints.append(weighted.ravel()/weighted.sum())
    pads = np.column_stack([pads,*footprints])
    ids = np.arange(nx*ny).reshape(ny,nx)
    a = np.r_[ids[:-1].ravel(),ids[:,:-1].ravel()]
    b = np.r_[ids[1:].ravel(),ids[:,1:].ravel()]
    K = laplacian(a,b,np.full(len(a),160*.003),nx*ny)
    plain = np.full(nx*ny,h*(mesh/1000)**2)
    footprint = (sx>=10)&(sx<210)
    strip = np.zeros_like(sx)
    for rib in range(14):
        center = 8.5+11*rib
        strip += np.clip(np.minimum(sy+mesh/2,center+1)-np.maximum(sy-mesh/2,center-1),0,mesh)/mesh
    strip *= footprint
    assert np.isclose(strip.sum()*mesh**2,14*200*2)
    arg = .015*np.sqrt(2*.5*h/(160*.002))
    efficiency = np.tanh(arg)/arg
    panel = footprint & (sy>=4)&(sy<156)
    effective = plain*(1-.25*panel.ravel()+.5*15*efficiency*strip.ravel())
    def rejection(sink):
        M = K.copy()
        M.setdiag(M.diagonal()+sink)
        columns = spsolve(M,np.column_stack((pads,np.full(nx*ny,1/(nx*ny)))))
        assert np.allclose(sink@columns,1)
        return columns[:,:-1],columns[:,-1],sink
    flat = rejection(plain)
    ribbed = rejection(effective)
    assert np.allclose(2*h*(pitch/1000)**2*response.sum(0),1)
    area = np.array([15.,10.,10.,10.,10.,7.2,7.2])*1e-6
    section = np.array([64,64,64,64,64,36,36])*1e-6
    metal = np.array([.0438,.0364,.0364,.0364,.0364,.0449,.0449])/(120*section)+np.array([.0045,.013,.013,.013,.013,.0045,.0045])/(120*area)
    pad = .0005/(4*area)
    interfaces = .00015/area
    package = 25.
    cases = [("nominal",1,0),("degraded",2,0),("warm lid",1,3),("combined",2,3),
             ("dual nominal",1,0),("dual combined",2,3),("flat nominal",1,0),("flat combined",2,3),
             ("pad only",2,3),("fins only",2,3),("previous",2,3)]
    cases += [("lost "+label,1,0) for label in labels]
    cases += [("stress lost "+label,2,3) for label in labels]
    cases += [("pair lost "+ref,2,3) for ref in refs[:5]]
    central = contact.T@response
    fixed = np.column_stack([standby,operating,reduced])
    fixed_rhs = contact.T@fixed
    for scenario,extra,other in cases:
        original = scenario.startswith(("flat ","dual "))
        legacy = original or scenario in ("previous","pad only","fins only")
        fields_lid,uniform,sink = flat if original or scenario=="pad only" else ribbed
        idx = np.arange(7) if legacy else mapping
        lid = fields_lid[:,:7] if legacy else fields_lid[:,7:]
        patches_lid = pads[:,:7] if legacy else pads[:,7:]
        if legacy:
            upgrade = not original and scenario!="fins only"
            path = metal+.0001/(120*section) if upgrade else metal
            interface = .0004/(7*area) if upgrade else pad
            r = path + (interface+interfaces+2)*extra
        else:
            face = np.array([7.8,6.25,6.25,6.25,6.25,7.2,7.2])[idx]*1e-6
            shaft = np.where(idx<5,44,36)*1e-6
            length = np.array([43.9,36.5,36.5,36.5,36.5,45,45])[idx]*.001
            toe = np.where((idx==0)|(idx>=5),.0045,.013)
            r = length/(120*shaft)+toe/(120*face)
            r += extra*((.0004/7+.00015)/face+2*section[idx]/shaft)
        if scenario.startswith(("lost ","stress lost ")):
            r[labels.index(scenario.split()[-1])] = 1e12
        if scenario.startswith("pair lost "):
            r[idx==refs.index(scenario.split()[-1])] = 1e12
        if scenario.startswith("dual "):
            r[2:] = 1e12
        base = other*uniform
        base_at_posts = patches_lid.T@base
        shared = package*(idx[:,None]==idx[None,:])
        system = np.diag(r)+shared+central[np.ix_(idx,idx)]+patches_lid.T@lid
        branch_flux = np.linalg.solve(system,(contact.T@uncooled.ravel())[idx]-base_at_posts)
        flux = np.bincount(idx,weights=branch_flux,minlength=7)
        cooled = uncooled.ravel()-response@flux
        cover = lid@branch_flux+base
        assert np.allclose((contact.T@cooled)[idx]-patches_lid.T@cover,branch_flux*r+shared@branch_flux)
        assert abs(sink@cover-flux.sum()-other)<1e-6
        assert abs(2*h*(pitch/1000)**2*(uncooled.sum()-cooled.sum())-flux.sum())<1e-6
        eq = package+1/np.bincount(idx,weights=1/r,minlength=7)
        if scenario not in ("warm lid","degraded"):
            uncoupled = fixed
            rhs = fixed_rhs[idx].copy()
            rhs[:,[0,-1]] -= base_at_posts[:,None]
            q = np.linalg.solve(system,rhs)
            fields = uncoupled-response@(np.eye(7)[idx].T@q)
            assert np.allclose(cooled,fields[:,0]+fields[:,1])
            for n in range(1,17):
                field = fields[:,0]+fields[:,n]
                hot = field.argmax()
                maximum = np.clip(((60-fields[:,0])/np.maximum(fields[:,n],1e-12)).min(),0,1)
                sweep.append(dict(channel=n,scenario=scenario,h=h,mesh_mm=pitch,peak_C=25+field[hot],
                                  without_posts_C=25+uncoupled[:,[0,n]].sum(axis=1).max(),reduced_full_C=25+(fields[:,-1]+fields[:,n]).max(),peak_tenth_C=25+(fields[:,0]+.1*fields[:,n]).max(),reduced_half_C=25+(fields[:,-1]+.5*fields[:,n]).max(),peak_half_C=25+(fields[:,0]+.5*fields[:,n]).max(),
                                  peak_quarter_C=25+(fields[:,0]+.25*fields[:,n]).max(),
                                  x_mm=x.ravel()[hot],y_mm=y.ravel()[hot],duty_at_85=maximum))
        at = cooled.argmax()
        results.append(dict(scenario=scenario,board_mesh_mm=pitch,lid_mesh_mm=mesh,h=h,baseline_C=25+uncooled.max(),
                            board_C=25+cooled.max(),lid_C=25+cover.max(),x_mm=x.ravel()[at],y_mm=y.ravel()[at],
                            Q101_to_lid_W=flux[0],R31_to_lid_W=flux[1],Q101_K_W=eq[0],R31_K_W=eq[1],extra_lid_W=other,lid_UA_W_K=sink.sum(),
                            **{ref+"_to_lid_W":flux[i] for i,ref in enumerate(refs) if i>1},
                            **{ref+"_K_W":eq[i] for i,ref in enumerate(refs) if i>1}))
        if scenario=="nominal" and pitch==.5 and h==5:
            fig,axes = plt.subplots(1,2,figsize=(11,4.8),layout="constrained")
            for title,ax,data in zip(["Without bridge","Twelve contacts to finned lid"],axes,[uncooled,cooled.reshape(x.shape)]):
                im=ax.imshow(25+data,extent=(0,200,140,0),vmin=25,vmax=110,cmap="inferno")
                ax.set(title=title,xlabel="x (mm)",ylabel="y (mm)")
                for ref,(px,py) in zip(refs,positions):
                    ax.annotate(ref,(px,py),xytext=((-32,0) if ref=="Q101" else ((6,-7) if ref=="R104" else (6,0))),textcoords="offset points",color="white",bbox=dict(fc="black",alpha=.5,pad=2))
            fig.colorbar(im,ax=axes,label="Board temperature (°C)",shrink=.8)
            fig.suptitle("Continuous donor stress at 25 °C ambient and 5 W/(m² K)")
            fig.savefig(folder/"bridge.png",dpi=180)
