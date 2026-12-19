from pathlib import Path
import json,hashlib,pcbnew as p,sys

def ring(line):
    return [(v.x/1e6,v.y/1e6) for v in (line.CPoint(i) for i in range(line.PointCount()))]

def polygons(poly):
    return [[ring(poly.COutline(k))]+[ring(poly.CHole(k,h)) for h in range(poly.HoleCount(k))] for k in range(poly.OutlineCount())]

def collect(path):
    board=p.LoadBoard(str(path))
    entries=[]
    for layer in board.GetEnabledLayers().CuStack():
        plane=board.GetLayerName(layer)
        for part in list(board.GetPads())+list(board.GetTracks()):
            if not part.IsOnLayer(layer):
                continue
            if isinstance(part,p.PAD):
                label=part.GetParentFootprint().GetReference()+'.'+part.GetNumber()
                if part.GetAttribute()==p.PAD_ATTRIB_NPTH:
                    continue
            else:
                label='via' if isinstance(part,p.PCB_VIA) else 'track'
            poly=p.SHAPE_POLY_SET()
            part.TransformShapeToPolygon(poly,layer,0,1000,p.ERROR_OUTSIDE)
            for contours in polygons(poly):
                entries.append([plane,part.GetNetname(),label,contours])
        for zone in board.Zones():
            if zone.IsOnLayer(layer) and not zone.GetIsRuleArea():
                assert zone.IsFilled()
                for contours in polygons(zone.GetFilledPolysList(layer)):
                    entries.append([plane,zone.GetNetname(),'pour',contours])
    outline=p.SHAPE_POLY_SET()
    assert board.GetBoardPolygonOutlines(outline,False,None,False,True)
    return {'outline':polygons(outline),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'items':entries}

root=Path(__file__).resolve().parent.parent/'boards'
for name in ['monitor','master']:
    print(json.dumps([name,collect(root/(name+'.kicad_pcb'))],separators=(',',':')))
