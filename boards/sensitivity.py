from fields import impedance
import csv
with open('etch.csv','w',newline='') as f:
 out=csv.writer(f)
 out.writerow(['width_nominal','center_spacing','etch_per_edge_mm','dielectric_constant','ohms','ps_per_mm'])
 for w,s in [(.15,2.5),(.31,2.5),(.28,1.27)]:
  for e in [-.015,0,.015]:
   for dk in [4.1,4.4,4.7]:
    width=w-2*e
    out.writerow([w,s,e,dk,*impedance(width,s-width,True,.015,dk)])
