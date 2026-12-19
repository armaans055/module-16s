from pathlib import Path
import pcbnew as p
for name in ['master','monitor']:
 path=Path(name+'.kicad_pcb').resolve()
 b=p.LoadBoard(str(path))
 if name=='monitor':
  assert not any(z.GetNetname()=='PASS_COLLECTOR' for z in b.Zones())
  z=p.ZONE(b)
  z.SetLayer(p.F_Cu)
  z.SetNet(b.FindNet('PASS_COLLECTOR'))
  z.SetLocalClearance(p.FromMM(.85))
  z.SetPadConnection(p.ZONE_CONNECTION_FULL)
  chain=p.SHAPE_LINE_CHAIN()
  for x,y in [(101.6,123.5),(107,123.5),(107,136.7),(99,136.7),(99,130),(101.6,127.4)]:
   chain.Append(p.VECTOR2I_MM(x,y))
  chain.SetClosed(True)
  z.AddPolygon(chain)
  b.Add(z)
 else:
  for t in b.GetTracks():
   if t.GetNetname()=='+12V_COIL' and not isinstance(t,p.PCB_VIA):
    t.SetWidth(p.FromMM(1.1))
 p.SaveBoard(str(path),b)
