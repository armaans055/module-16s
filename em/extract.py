import pcbnew as p
from pathlib import Path
import json,hashlib
for name in ['master','monitor']:
 f=Path('../boards',name+'.kicad_pcb')
 b=p.LoadBoard(str(f))
 data={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'shapes':[]}
 master=name=='master'
 def xy(a):
  x,y=p.ToMM(a)
  u,v=(x-55,y-50) if master else (122-y,x-4)
  return [round(u,5),round(v,5)]
 nets=['J3_IP','J3_IM','unconnected-(T1-CT2-Pad5)'] if master else ['LINK_IP','LINK_IM','unconnected-(TR101-NC_CT-Pad5)']
 for t in list(b.GetTracks())+list(b.GetPads()):
  if t.GetNetname() not in nets:continue
  assert not isinstance(t,p.PCB_VIA)
  layer=p.F_Cu
  poly=p.SHAPE_POLY_SET()
  t.TransformShapeToPolygon(poly,layer,0,3000,p.ERROR_OUTSIDE)
  pad=isinstance(t,p.PAD)
  hole=p.ToMM(t.GetDrillSize().x) if pad else 0
  for j in range(poly.OutlineCount()):
   chain=poly.COutline(j)
   data['shapes'].append(dict(net=t.GetNetname(),part=t.GetParentFootprint().GetReference() if pad else 'track',hole=hole,center=xy(t.GetPosition()),outline=[xy(chain.CPoint(i)) for i in range(chain.PointCount())]))
 Path(name+'.json').write_text(json.dumps(data,indent=1))
 print([(a['part'],a['center'],a['hole']) for a in data['shapes']])
