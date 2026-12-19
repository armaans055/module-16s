import pcbnew as p
import math,sys,subprocess,os,re
from pathlib import Path
work=Path(sys.argv[1]).resolve()
pt=p.VECTOR2I_MM
b=p.LoadBoard(str(work/'base.kicad_pcb'))
nets={n.GetNetname():n for n in b.GetNetsByNetcode().values() if n.GetNetname()}
ids={v:i+1 for i,v in enumerate(sorted(nets))}
names={v:k for k,v in ids.items()}
from spacing import bounds
with (work/'potential.txt').open('w') as d:
 for n,i in ids.items():print(i,*bounds(n),file=d)
with (work/'monitor_pads.txt').open('w') as f:
 for fp in sorted(b.GetFootprints(),key=lambda a:(a.GetReference()!='U17',a.GetReference())):
  for pad in fp.Pads():
   box=pad.GetBoundingBox()
   x,y=pad.GetPosition()
   a,c=box.GetWidth(),box.GetHeight()
   name=pad.GetNetname()
   ref=fp.GetReference()
   hole=int(pad.GetDrillSize().x>0)
   skip=bool(re.match('CELL[0-9]+_(PWR|SW|TEMP|CLAMP|SEC)',name)) or (name.endswith('_BAL_EN_N') and ref.startswith('TP')) or (name in ('VBAT_STACK','GND_STACK') and re.fullmatch(r'(T\d+|D([1-9]|1[0-6])|C(4[1-9]|5[0-6]|3[01]\d))',ref))
   print(ids.get(name,-1),name or 'NC',p.ToMM(x),p.ToMM(y),p.ToMM(a)/2,p.ToMM(c)/2,hole,ref,-1 if hole else 0,0,int(not skip),file=f)
 for t in b.GetTracks():
  via=isinstance(t,p.PCB_VIA)
  a,c=t.GetStart(),t.GetEnd()
  count=max(1,math.ceil(math.hypot(a.x-c.x,a.y-c.y)/100000))
  for i in range(count+1):
   x,y=[p.ToMM(v+(w-v)*i/count) for v,w in zip(a,c)]
   n=t.GetNetname()
   print(ids[n],n,x,y,0,0,int(via),'wire',-1 if via else int(t.GetLayer()==p.B_Cu),p.ToMM(t.GetWidth(p.F_Cu) if via else t.GetWidth())/2,0,file=f)
subprocess.run([str(work/'router.exe'),sys.argv[2] if len(sys.argv)>2 else '4'],cwd=work,check=True)
for row in (work/'monitor_paths.txt').read_text().splitlines():
 n,l,x,y,u,v,width=map(float,row.split())
 if l==-1:
  t=p.PCB_VIA(b)
  t.SetPosition(pt(x/8,y/8))
  t.SetLayerPair(p.F_Cu,p.B_Cu)
  t.SetDrill(p.FromMM(.3))
  t.SetWidth(p.FromMM(.6))
 else:
  t=p.PCB_TRACK(b)
  t.SetStart(pt(x/8,y/8))
  t.SetEnd(pt(u/8,v/8))
  t.SetWidth(p.FromMM(width))
  t.SetLayer([p.F_Cu,p.B_Cu,p.In2_Cu][int(l)])
 t.SetNet(nets[names[int(n)]])
 b.Add(t)
p.SaveBoard(str(Path('monitor.kicad_pcb').resolve()),b)



