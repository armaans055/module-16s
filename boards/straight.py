import pcbnew as p
from pathlib import Path
path=Path('monitor.kicad_pcb').resolve()
b=p.LoadBoard(str(path))
for t in list(b.GetTracks()):
 if t.GetNetname() not in ('ISOSPI_A_N','ISOSPI_A_P') or t.GetLength()<p.FromMM(40):continue
 x,y=p.ToMM(t.GetStart())
 end=p.ToMM(t.GetEnd().x)
 t.SetEnd(p.VECTOR2I_MM(36,y))
 for a,c,w in [(36,67,.31),(67,end,.245)]:
  u=p.PCB_TRACK(b)
  u.SetLayer(p.F_Cu)
  u.SetNet(t.GetNet())
  u.SetStart(p.VECTOR2I_MM(a,y))
  u.SetEnd(p.VECTOR2I_MM(c,y))
  u.SetWidth(p.FromMM(w))
  b.Add(u)
p.SaveBoard(str(path),b)

