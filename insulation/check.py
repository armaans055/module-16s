from pathlib import Path
import csv,json,re,sys,subprocess
from collections import Counter,defaultdict
from itertools import combinations
from shapely import LineString,Polygon,STRtree,union_all
from shapely.ops import nearest_points

out=Path(__file__).resolve().parent
def domain(name,net):
    if net in ('LINK_IP','LINK_IM','J3_IP','J3_IM') or net.startswith(('unconnected-(TR101-NC_CT','unconnected-(T1-CT2')):
        return 'cable'
    if name=='master':
        return 'shunt' if net in ('GND_ISO','+5V_ISO','SHUNT_P','SHUNT_N','IN_P','IN_N') else 'logic'
    return 'module'

def interval(net):
    if net in ('VBAT_STACK','VPLUS_FILTERED'):
        return 67.2,67.2
    if net=='GND_STACK':return 0,0
    if net.startswith('PASS_'):return 0,67.2
    match=re.fullmatch('CELL([0-9]+)_(.*)',net)
    if match:
        n=int(match[1])
        kind=match[2]
        hi=4.2*n
        lo=hi-4.2
        return {'SENSE':(hi,hi),'KELVIN':(hi,hi),'PWR_P':(hi,hi),'PWR_N':(lo,lo),
            'SEC':(-16.8,68.5),'SW':(lo,lo+29.5),'CLAMP':(hi,lo+29.5),
            'BAL_EN_N':(lo,hi),'TEMP':(lo,hi)}[kind]
    return 0,6

def differential(a,b):
    ladder={'PASS_DROP_A':1,'PASS_DROP_B':2,'PASS_DROP_C':3,'PASS_COLLECTOR':4}
    values=[]
    for drop in (0,7.7,16.8):
        def bounds(net):
            if net in ladder:
                v=67.2-drop*ladder[net]
                return v,v
            return interval(net)
        amin,amax=bounds(a)
        bmin,bmax=bounds(b)
        values.append(max(amax-bmin,bmax-amin))
    return max(values),max(values[:2])

def gaprow(board,layer,test,a,b,g,h,v,target):
    x,y=nearest_points(g,h)
    d=x.distance(y)
    return [board,layer,test,a,b,round(d,5),round(x.x,4),round(x.y,4),round(y.x,4),round(y.y,4),round(v,2),target,'review' if d<target-0.002 else ('borderline' if d<=target+0.002 else 'above')]

def audit(name,package):
    groups=defaultdict(list)
    metal=defaultdict(list)
    collector=[]
    barriers=[]
    near=[]
    for layer,net,label,rings in package['items']:
        g=Polygon(rings[0],rings[1:])
        if not g.is_valid:g=g.buffer(0)
        if g.is_empty:continue
        if layer=='F.Cu' and net=='PASS_COLLECTOR' and label=='pour':
            collector.append(g)
        dom=domain(name,net)
        for test in ['copper']+(['lands'] if label not in ('track','via','pour') and not layer.startswith('In') else []):
            groups[layer,test,dom].append(g)
            if name=='monitor' and dom=='module' and net and not net.startswith('unconnected'):
                metal[layer,test,net].append(g)
    shapes={k:union_all(v) for k,v in groups.items()}
    if name=='monitor':
        assert collector
        pour=union_all(collector)
        with (out/'collector.csv').open('w',newline='') as file:
            writer=csv.writer(file)
            writer.writerow(['Net','Pour_gap_mm','Rule_mm','Delta_mm'])
            for net in ['GND_STACK','+5V_AFE','CELL7_BAL_EN_N','CELL3_BAL_EN_N']:
                d=pour.distance(union_all(metal['F.Cu','copper',net]))
                writer.writerow([net,round(d,6),0.8,round(d-0.8,6)])
    for layer,test in sorted(set((k[0],k[1]) for k in shapes)):
        for a,b in combinations(sorted(k[2] for k in shapes if k[:2]==(layer,test)),2):
            target=0.1 if layer.startswith('In') else (0.5 if test=='lands' else 0.64)
            barriers.append(gaprow(name,layer,test,a,b,shapes[layer,test,a],shapes[layer,test,b],100,target))
    projected={dom:union_all([geom for (l,t,d),geom in shapes.items() if d==dom and t=='copper']) for dom in set(k[2] for k in shapes)}
    for a,b in combinations(sorted(projected),2):
        barriers.append(gaprow(name,'XY projection','all layers',a,b,projected[a],projected[b],100,0.64))
    for layer,test in sorted(set((k[0],k[1]) for k in metal)):
        nets=sorted(k[2] for k in metal if k[:2]==(layer,test))
        shapes=[union_all(metal[layer,test,n]) for n in nets]
        tree=STRtree(shapes)
        for i,g in enumerate(shapes):
            for j in tree.query(g,predicate='dwithin',distance=0.802):
                if j<=i:continue
                a,b=nets[i],nets[j]
                v,steady=differential(a,b)
                if v<=30+1e-6:continue
                target=(0.1 if v<=100 else 0.2) if layer.startswith('In') else (0.64 if test=='copper' else (0.4 if v<=50 else 0.5 if v<=100 else 0.8))
                near.append(gaprow(name,layer,test,a,b,g,shapes[j],v,target)+[round(steady,2)])
    surface=union_all([Polygon(r[0],r[1:]).buffer(0) for r in package['outline']])
    for row in barriers:
        segment=LineString([row[6:8],row[8:10]])
        row.append(('direct' if surface.covers(segment) else 'detour required') if row[1] in ('F.Cu','B.Cu') and row[2]=='copper' else '')
    return barriers,near

def save(name,data):
    with (out/name).open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['Board','Layer','Subset','First','Second','Gap_mm','X1_mm','Y1_mm','X2_mm','Y2_mm','Screen_V','Threshold_mm','Status']+(['Run_screen_V'] if name.startswith('monitor') else ['Surface_path']))
        writer.writerows(sorted(data,key=lambda r:(r[0],r[1],r[2],r[5],r[3],r[4])))

if __name__=='__main__':
    link=[]
    copper=[]
    hashes={}
    for line in subprocess.check_output([sys.argv[1],str(out/'extract.py')],text=True).splitlines():
        name,package=json.loads(line)
        hashes[name]=[package['sha256'],len(package['items'])]
        a,b=audit(name,package)
        link+=a
        copper+=b
    save('barriers.csv',link)
    save('monitor-pairs.csv',copper)
    (out/'inputs.json').write_text(json.dumps(hashes,indent=2)+'\n')
    print(Counter((r[1],r[2],r[12]) for r in copper))
