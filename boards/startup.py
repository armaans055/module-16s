from pathlib import Path
import pcbnew as p
file=Path('monitor.kicad_pcb').resolve()
b=p.LoadBoard(str(file))
def move(t,a,c):
 t.SetStart(p.VECTOR2I_MM(*a))
 t.SetEnd(p.VECTOR2I_MM(*c))
def line(t,a,c,layer):
 u=p.PCB_TRACK(b)
 u.SetNet(t.GetNet())
 u.SetWidth(p.FromMM(.15))
 u.SetLayer(layer)
 move(u,a,c)
 b.Add(u)
for t in list(b.GetTracks()):
 n=t.GetNetname()
 a,c=p.ToMM(t.GetStart()),p.ToMM(t.GetEnd())
 if n=='CELL16_KELVIN':
  if a==(109.25,135.25):
   if isinstance(t,p.PCB_VIA):t.SetPosition(p.VECTOR2I_MM(118,136))
   else:
    move(t,(118,136),(116.25,137.75))
    line(t,(116.25,137.75),c,p.B_Cu)
  elif a==(124.,123.):
   move(t,a,(118,129))
   line(t,(118,129),(118,136),p.F_Cu)
  elif 111<a[0]<116:b.Remove(t)
 if n=='PASS_COLLECTOR':
  if a==(104.125,128.):move(t,(103.625,128),c)
  if a==(107.75,131.625):move(t,(107.75,132.125),(103.625,128))
  if c==(107.75,131.625):move(t,a,(107.75,132.125))
 if n=='ISOSPI_A_P' and a in [(74.125,123.25),(75.25,124.375)]:t.SetWidth(p.FromMM(.18))
p.SaveBoard(str(file),b)


