import FreeCAD as App
import Part
from pathlib import Path
import json
import os

doc = App.newDocument("Module")
V = App.Vector
box = lambda x,y,z,l,w,h: Part.makeBox(l,w,h,V(x,y,z))
parts = []
solids = {}
cache = Path(os.environ['MESH_CACHE'])
cache.mkdir(exist_ok=True)
def add(name,s,color,z=0):
    assert s.isValid() and s.Volume>0
    obj = doc.addObject("Part::Feature",name)
    obj.Shape = s
    for item,_,_ in parts:
        if item.Shape.BoundBox.intersect(s.BoundBox):
            if item.Name not in solids:
                solids[item.Name] = [(piece.BoundBox,piece) for piece in item.Shape.Solids]
            overlap = sum(piece.common(s).Volume for bounds,piece in solids[item.Name] if bounds.intersect(s.BoundBox))
            assert overlap < 1e-6,(name,item.Name)
    parts.append((obj,color,z))
    s.exportStl(str(cache/(name+'.stl')),0.05)

points = [(x*26-39,y*26-39) for y in range(4) for x in (range(4) if y%2==0 else reversed(range(4)))]
add('Tray',box(-110,-80,0,220,160,145).cut(box(-107,-77,3,214,154,143)),'344759',-75)
cover = box(-110,-80,145,220,160,3)
for rib in range(14):
    cover = cover.fuse(box(-100,-72.5+11*rib,148,200,2,15))
cover = cover.removeSplitter()
assert len(cover.Solids)==1 and abs(cover.Volume-189600)<1e-5
add('Cover',cover,'7895a5',85)
for i,(x,y) in enumerate(points):
    add(f'Cell{i+1:02}',Part.makeCylinder(10.5,70,V(x,y,9)),'228589' if i%2==0 else '275572')
    if i<15:
        a,b = points[i+1]
        add(f'Link{i+1:02}',box(min(a,x)-5,min(b,y)-5,79 if i%2==0 else 8.5,abs(x-a)+10,abs(y-b)+10,.5),'d58243',8 if i%2==0 else -8)
for z,offset in [(9,-18),(73,0)]:
    plate = box(-54,-54,z,108,108,6)
    for x,y in points:
        plate = plate.cut(Part.makeCylinder(10.8,8,V(x,y,z-1)))
    add(f'Holder{z}',plate,'96b4bd',offset)
for name,l,w,h,dz in [('Monitor',200,140,91,25),('Master',120,90,119,55)]:
    file = Path('../boards') / (name.lower()+'.step')
    if file.exists():
        s = Part.read(str(file.resolve()))
        bounds = s.BoundBox
        s.translate(V(-bounds.Center.x,-bounds.Center.y,h-bounds.ZMin))
        add(name,s,'196d58',dz)
        if name=='Monitor':
            add('Header17',box(56.98-3.93,70-116.55-3.55,h-bounds.ZMin+1.61,7.86,7.1,10.9),'eee6cb',dz)
            for j in range(4):
                for i in range(4):
                    add(f'Transformer{j*4+i+1:02}',box(27.6+50*i-100-7.62,70-15-26*j-6.35,h-bounds.ZMin+1.61,15.24,12.7,11.43),'dbac5e',dz)
                    add(f'Header{j*4+i+1:02}',box(4.65+50*i-100-3.55,70-14.88-26*j-3.93,h-bounds.ZMin+1.61,7.1,7.86,10.9),'eee6cb',dz)
    else:
        add(name+'Envelope',box(-l/2,-w/2,h,l,w,1.6),'196d58',dz)
for ref,cx,cy,dx,dy in [] if doc.getObject('Monitor') is None else [("Q101",1,-58,3,5),("R31",-79,64,5,2),("R32",-29,64,5,2),("R33",21,64,5,2),("R34",71,64,5,2),("R104",11,-59.8,4,1.8),("R102",11,-52.5,4,1.8)]:
    shapes = [piece for piece in doc.getObject("Monitor").Shape.Solids
              if abs(piece.BoundBox.Center.x-cx)<.1 and abs(piece.BoundBox.Center.y-cy)<.1 and piece.BoundBox.ZLength>.4]
    assert len(shapes)==1,ref
    top = shapes[0].BoundBox.ZMax
    length = 4.5 if ref in ("Q101","R104","R102") else 13.0
    print("bridge",ref,top,144.9-top-.4-length,flush=True)
    paired = ref not in ("R104","R102")
    for side in ([-1,1] if paired else [0]):
        tag = ref+{-1:"A",1:"B",0:""}[side]
        if ref=="Q101":
            px,py,sx,sy = cx,cy-1.55*side,cx,cy-3.1*side
            dx,dy,w,d = 3,2.6,8,5.5
        elif paired:
            px,py,sx,sy = cx+1.45*side,cy,cx+3.1*side,cy
            dx,dy,w,d = 2.5,2.5,5.5,8
        else:
            px,py,sx,sy = cx,cy,cx,cy
            w,d = 6,6
        add("Pad"+tag,box(px-dx/2,py-dy/2,top,dx,dy,.4),"5fc0b7",25)
        tip = box(px-dx/2,py-dy/2,top+.4,dx,dy,length)
        shaft = box(sx-w/2,sy-d/2,top+.4+length,w,d,144.9-top-.4-length)
        post = shaft.fuse(tip)
        assert len(post.Solids)==1
        add("Bridge"+tag,post,"e3dfc4" if side>=0 else "ceb88f",200)
        add("Bond"+tag,box(sx-w/2,sy-d/2,144.9,w,d,.1),"5680a8",200)
doc.recompute()
doc.saveAs(str(Path('module.FCStd').resolve()))
Part.export([p for p,c,z in parts],str(Path('module.step').resolve()))
(cache/'parts.json').write_text(json.dumps([(p.Name,c,z) for p,c,z in parts]))
print(len(parts))





