from pathlib import Path
import hashlib
import json
import sys
import pcbnew as p

base = Path(__file__).resolve().parents[1]
work = Path(sys.argv[1])
work.mkdir(exist_ok=True, parents=True)
layers = [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]

for name in ["master", "monitor"]:
    file = base / "boards" / (name + ".kicad_pcb")
    board = p.LoadBoard(str(file))
    box = board.GetBoardEdgesBoundingBox()
    x, y, w, h = [round(p.ToMM(v)) for v in [box.GetX(), box.GetY(), box.GetWidth(), box.GetHeight()]]

    def point(a):
        return [round(p.ToMM(a.x) - x, 5), round(p.ToMM(a.y) - y, 5)]

    def outline(chain):
        return [point(chain.CPoint(i)) for i in range(chain.PointCount())]

    copper = []
    for layer in layers:
        polygons = p.SHAPE_POLY_SET()
        board.ConvertBrdLayerToPolygonalContours(layer, polygons)
        copper.append([[outline(polygons.COutline(i))] + [outline(polygons.CHole(i, j)) for j in range(polygons.HoleCount(i))] for i in range(polygons.OutlineCount())])
    parts = {f.GetReference(): point(f.GetPosition()) for f in board.GetFootprints()}
    pads = {}
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad.GetNumber():
                pads[f.GetReference() + "." + pad.GetNumber()] = [pad.GetNetname(), point(pad.GetPosition()), [p.ToMM(pad.GetSize().x), p.ToMM(pad.GetSize().y)]]
    tracks = []
    for t in board.GetTracks():
        via = isinstance(t, p.PCB_VIA)
        tracks.append([t.GetNetname(), -1 if via else layers.index(t.GetLayer()), point(t.GetStart()), point(t.GetEnd()), p.ToMM(t.GetDrillValue() if via else t.GetWidth())])
    routes = {}
    nets = ["+12V_IN", "FUSED12", "+12V_COIL", "NEG_LO", "PRE_LO", "POS_LO"] if name == "master" else ["CELL1_PWR_P", "CELL1_PWR_N", "CELL1_SW", "CELL1_SEC"]
    for net in nets:
        shapes, barrels = [], []
        for item in list(board.GetTracks()) + list(board.GetPads()):
            if item.GetNetname() != net:
                continue
            if isinstance(item, p.PCB_VIA):
                barrels.append([point(item.GetPosition()), p.ToMM(item.GetDrillValue())])
            if isinstance(item, p.PAD) and item.GetDrillSize().x:
                barrels.append([point(item.GetPosition()), p.ToMM(item.GetDrillSize().x)])
            for k, layer in enumerate(layers):
                if not item.IsOnLayer(layer):
                    continue
                poly = p.SHAPE_POLY_SET()
                item.TransformShapeToPolygon(poly, layer, 0, p.FromMM(.004), p.ERROR_INSIDE)
                shapes.extend([[k, outline(poly.COutline(i))] for i in range(poly.OutlineCount())])
        routes[net] = [shapes, barrels]
    result = dict(routes=routes,sha256=hashlib.sha256(file.read_bytes()).hexdigest(), size=[w,h], pads=pads, parts=parts, tracks=tracks, copper=copper)
    (work / (name + ".json")).write_text(json.dumps(result))
    print(name, len(tracks), w, h)
