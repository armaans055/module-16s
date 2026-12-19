import csv
import json
import math
from pathlib import Path
import pcbnew as p

board=p.LoadBoard("master.kicad_pcb")
pads=json.loads(Path("master.json").read_text())
nets={r:n for r,v,n,x,y in pads}
assert len(board.GetFootprints())==len(pads)
for fp in board.GetFootprints():
    ref=fp.GetReference()
    for pad in fp.Pads():
        if nets[ref] and pad.GetNumber():
            expected=nets[ref][int(pad.GetNumber())-1]
            assert pad.GetNetname()==expected or not expected and pad.GetNetname().startswith("unconnected-"),(ref,pad.GetNumber(),expected,pad.GetNetname())
items=[]
def bounds(item):
    box=item.GetBoundingBox()
    return [p.ToMM(i) for i in (box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom())]
def domain(net):
    if net in ("+5V_ISO","GND_ISO") or net.startswith(("SHUNT","IN_")):
        return "shunt"
    if net.startswith("J3_"):
        return "cable"
    return "logic"
for fp in board.GetFootprints():
    for pad in fp.Pads():
        name=pad.GetNetname()
        if name or fp.GetReference()=="T1":
            d="cable" if fp.GetReference()=="T1" and pad.GetNumber()=="5" else domain(name)
            items.append((d,name,bounds(pad)))
lengths={}
for t in board.GetTracks():
    name=t.GetNetname()
    items.append((domain(name),name,bounds(t)))
    record=lengths.setdefault(name,{"F.Cu":0,"B.Cu":0,"In2.Cu":0,"vias":0})
    if isinstance(t,p.PCB_VIA):
        record["vias"]+=1
    else:
        record[t.GetLayerName()]+=p.ToMM(t.GetLength())
for x,y,u,v in [(1,20,119,39),(24,1,119,20),(29,39,119,89)]:
    items.append(("logic","GND zone",[40+x,50+y,40+u,50+v]))
def distance(a,b):
    return math.hypot(max(0,a[0]-b[2],b[0]-a[2]),max(0,a[1]-b[3],b[1]-a[3]))
for side in ("cable","shunt"):
    print(side,min((distance(box,other),name,net) for d,name,box in items if d==side for k,net,other in items if k!=side))
with Path("master_lengths.csv").open("w",newline="") as f:
    rows=csv.writer(f)
    rows.writerow(["Net","F.Cu mm","B.Cu mm","In2.Cu mm","Via count"])
    for name,values in sorted(lengths.items()):
        rows.writerow([name,*[round(v,3) for v in values.values()]])
with Path("master_impedance.csv").open("w",newline="") as f:
    rows=csv.writer(f)
    rows.writerow(["width_mm","edge_gap_mm","height_mm","Dk","copper_mm","single_ohm","differential_ohm"])
    for w in [.15,.2,.25,.3,.35]:
        for gap in [.15,.25,.4]:
            for h in [.19,.2104,.23]:
                for dk in [4.1,4.4,4.7]:
                    z=87/math.sqrt(dk+1.41)*math.log(5.98*h/(.8*w+.035))
                    diff=2*z*(1-.48*math.exp(-.96*gap/h))
                    rows.writerow([w,gap,h,dk,.035,round(z,2),round(diff,2)])

