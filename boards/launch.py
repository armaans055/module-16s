import pcbnew as p
from pathlib import Path
import json
pt=p.VECTOR2I_MM
for name in ('monitor','master'):
 path=Path(name+'.kicad_pcb').resolve()
 b=p.LoadBoard(str(path))
 master=name=='master'
 pair=('J3_IP','J3_IM') if master else ('LINK_IP','LINK_IM')
 def place(ref,x,y,angle):
  f=b.FindFootprintByReference(ref)
  f.SetOrientationDegrees(angle)
  f.SetPosition(pt(x,y))
  print(ref,[p.ToMM(a.GetPosition()) for a in f.Pads()])
 def wire(n,w,points):
  for a,c in zip(points,points[1:]):
   t=p.PCB_TRACK(b)
   t.SetNet(b.FindNet(n))
   t.SetWidth(p.FromMM(w))
   t.SetLayer(p.F_Cu)
   t.SetStart(pt(*a))
   t.SetEnd(pt(*c))
   b.Add(t)
 def via(x,y):
  t=p.PCB_VIA(b)
  t.SetNet(b.FindNet('+3V3_MCU'))
  t.SetWidth(p.FromMM(.6))
  t.SetDrill(p.FromMM(.3))
  t.SetPosition(pt(x,y))
  b.Add(t)
 for t in list(b.GetTracks()):
  if t.GetNetname() in pair:b.Delete(t)
  elif master and t.GetNetname()=='+3V3_MCU' and p.ToMM(t.GetStart()) in [(64.625,70.75),(65.125,70.25),(68.125,70.25),(68.875,70.25),(69.,70.375)]:
   b.Delete(t)
 if master:
  place('J3',53.73,53.25,90)
  place('D4',55,57.25,0)
  boardfile=Path('master.json')
  rows=json.loads(boardfile.read_text())
  next(r for r in rows if r[0]=='U3')[2][11]='+5V_MCU'
  boardfile.write_text(json.dumps(rows,indent=2))
  b.FindFootprintByReference('U3').FindPadByNumber('12').SetNet(b.FindNet('+5V_MCU'))
  wire('+5V_MCU',.15,[(68.125,70.25),(69,70.25),(69.375,70.625),(69.375,71.75)])

  via(59.25,74.5)
  wire('+3V3_MCU',.15,[(71.5,70.375),(72.5,70.375)])
  via(71.5,70.375)
 else:
  place('J101',5,123.25,90)
  place('D101',10,122,90)
 for i,n in enumerate(pair):
  sign=2*i-1
  def xy(x,y):return (55+x*sign,50+y) if master else (4+y,122-x*sign)
  y0=3.25 if master else 1
  x0=1.27 if master else 1.25
  wire(n,1.41,[xy(x0,y0),xy(.9,y0+.37),xy(.9,9.15)])
  wire(n,.7,[xy(.9,9.15),xy(2.54,10.79),xy(2.54,11.81)])
 p.SaveBoard(str(path),b)


