import csv
from pathlib import Path
from itertools import product

root=Path(__file__).resolve().parents[1]
def read(path):
 with (root/path).open() as f:
  return list(csv.DictReader(f))

with (root/'control/return_time.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow('length_m model load_pF forward_ns reply_ns rise_ns ready_ns reserve_ns'.split())
 for length,model in product([2,10],['coupled','coupled_wide']):
  cases=[r for r in read('em/'+model+'.csv') if int(r['cable_m'])==length and int(r['width_ns'])<=60]
  forward,reply=[max(float(r['delay_ns']) for r in cases if r['direction']==d) for d in ('forward','reverse')]
  for load in read('link/miso.csv'):
   rise=float(load['Spice_ns'])
   ready=50+forward+425+reply+55+rise
   reserve=1000-25-ready
   assert reserve>0
   w.writerow([length,model,load['Load_pF'],forward,reply,rise,round(ready,4),round(reserve,4)])
