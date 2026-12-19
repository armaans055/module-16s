import json,re,sys
from pathlib import Path
p=Path('master.kicad_pcb')
limits={}
for e in json.load(open(sys.argv[1]))['violations']:
 for item in e['items']:
  if item['description'].startswith('Track [+12V_COIL]'):
   m=re.search('clearance ([0-9.]+) mm; actual ([0-9.]+) mm',e['description'])
   w=max(.32,round(1.1-2*(float(m[1])-float(m[2])+.025),3)) if m else .32
   key=item['uuid']
   limits[key]=min(limits.get(key,1.1),w)
def resize(m):
 s=m[0]
 k=re.search(r'\(uuid "(.*?)"',s)[1]
 return s.replace('(width 1.1)',f'(width {limits[k]})') if k in limits else s
p.write_text(re.sub(r'\(segment\n.*?\n\t\)',resize,p.read_text(),flags=re.S))
print(limits)
