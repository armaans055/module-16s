import re,os,json,subprocess,tempfile
from pathlib import Path
for board in ('master','monitor'):
 path=Path(board+'.kicad_pcb')
 src=path.read_text()
 widths={}
 def change(m):
  s=m[0]
  n=re.search(r'\(net "(.*?)"',s)[1]
  if n not in ('CAN_H','CAN_L','ISOSPI_A_P','ISOSPI_A_N','ISOSPI_B_P','ISOSPI_B_N','LINK_IP','LINK_IM','J3_IP','J3_IM'):
   return s
  key=re.search(r'\(uuid "(.*?)"',s)[1]
  w=widths.setdefault(key,.28 if n.startswith('CAN') else .375)
  return re.sub(r'\(width [0-9.]+\)',f'(width {w})',s)
 with tempfile.TemporaryDirectory() as tmp:
  report=Path(tmp)/'check.json'
  try:
   for step in range(6):
    path.write_text(re.sub(r'\(segment\n.*?\n\t\)',change,src,flags=re.S),newline='\n')
    subprocess.run([os.environ['KICAD_CLI'],'pcb','drc','--refill-zones','--all-track-errors','--schematic-parity','--format','json','-o',str(report),str(path)],check=True,stdout=subprocess.DEVNULL)
    d=json.loads(report.read_text())
    errors=d['violations']+d['unconnected_items']+d['schematic_parity']
    print(board,step,len(errors),len(widths),flush=True)
    if not errors:break
    ids={item['uuid'] for e in errors for item in e['items']}
    for k in ids & widths.keys():
     widths[k]=max(.15,round(widths[k]-.065,3))
   else:raise RuntimeError(errors[0])
  except BaseException:
   path.write_text(src,newline='\n')
   raise
