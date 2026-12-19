import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path('../boards').resolve()))
from fields import impedance
with open('process.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['etch_per_edge_mm','width_mm','gap_mm','dk','grid_mm','ohms','ps_mm'])
 for etch in (-.015,0,.015):
  for dk in (4.1,4.4,4.7):
   for grid in ([.03,.015,.01] if (etch,dk)==(0,4.4) else [.015]):
    width=round(1.41-2*etch,3)
    gap=round(1.8-width,3)
    z,d=impedance(width,gap,False,grid,dk)
    w.writerow([etch,width,gap,dk,grid,z,d])
    assert 90<z<110
