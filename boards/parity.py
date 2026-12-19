import json
import xml.etree.ElementTree as et
from pathlib import Path
import pcbnew

def clean(n):
    return '' if not n or n.startswith('unconnected-') else n

for name in ('monitor','master'):
    rows=json.loads(Path(name+'.json').read_text())
    expected={(r,str(i)):clean(n) for r,v,p,x,y in rows for i,n in enumerate(p,1)}
    xml=et.parse(name+'.xml')
    schematic={(a.get('ref'),a.get('pin')):clean(net.get('name')) for net in xml.findall('./nets/net') for a in net.findall('node')}
    board=pcbnew.LoadBoard(name+'.kicad_pcb')
    assert {r for r,*_ in rows}=={f.GetReference() for f in board.GetFootprints()}
    seen=set()
    for f in board.GetFootprints():
        for p in f.Pads():
            if not p.GetNumber():
                continue
            key=(f.GetReference(),p.GetNumber())
            seen.add(key)
            assert expected[key]==clean(p.GetNetname())==schematic.get(key,''),(key,expected[key],p.GetNetname(),schematic.get(key))
    assert seen==set(expected) and set(schematic)<=seen,(set(expected)-seen,set(schematic)-seen)
    print(name,len(rows),'footprints',len(seen),'pad numbers',sum(bool(v) for v in expected.values()),'assigned')

