import json,re
from pathlib import Path
def bounds(n):
 m=re.fullmatch(r'CELL(\d+)_(.+)',n)
 if m:
  i=int(m[1])
  t=m[2]
  u=4.2*i
  if t=='SEC':return -17,69
  if t in ('CLAMP','SW'):return u-4.2,u+25.3
  if t in ('BAL_EN_N','TEMP'):return u-4.2,u
  if t=='PWR_N':return u-4.2,u-4.2
  return u,u
 if n in ('VPLUS_FILTERED','VBAT_STACK') or n.startswith('PASS_'):return 46,67.2
 if n=='GND_STACK':return 0,0
 return 0,5
def expr(names,side):
 return '('+' || '.join(f"{side}.NetName == '{n}'" for n in sorted(names))+')'
def rules():
 rows=json.load(open('monitor.json'))
 nets={n for r,v,p,x,y in rows for n in p if n}
 groups={}
 for n in nets:
  low,high=bounds(n)
  peers=frozenset(t for t in nets if t!=n and high-bounds(t)[0]>30.001)
  if peers:groups.setdefault(peers,[]).append(n)
 table=['(version 1)']
 for i,(peers,sources) in enumerate(sorted(groups.items(),key=lambda e:sorted(e[1]))):
  cond=expr(sources,'A')+' && '+expr(peers,'B')
  table.append(f"""(rule "External potential group {i+1}" (layer outer) (condition "{cond}") (constraint clearance (min 0.64mm)))""")
 table.append("""(rule "Link barrier" (condition "(A.NetName == 'LINK_IP' || A.NetName == 'LINK_IM') && B.NetName != 'LINK_IP' && B.NetName != 'LINK_IM' && B.NetName != 'unconnected-(TR101-NC_CT-Pad5)' && B.NetName != ''") (constraint clearance (min 3mm)))""")
 table.append("""(rule "Discharged collector capacitor" (layer outer) (condition "(A.NetName == 'CELL16_KELVIN' && (B.NetName == 'PASS_DROP_C' || B.NetName == 'PASS_COLLECTOR')) || (A.NetName == 'PASS_COLLECTOR' && B.NetName == 'PASS_DROP_B')") (constraint clearance (min 0.64mm)))""")
 table.append("""(rule "Collector pour margin" (layer outer) (condition "A.Type == 'Zone' && A.NetName == 'PASS_COLLECTOR'") (constraint clearance (min 0.8mm)))""")
 Path('monitor.kicad_dru').write_text('\n'.join(table))
if __name__=='__main__':rules()
