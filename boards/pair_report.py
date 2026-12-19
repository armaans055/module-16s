import csv
from collections import defaultdict
from statistics import fmean
groups=defaultdict(list)
with open('sections.csv') as src:
 for r in csv.DictReader(src):
  groups[r['board'],r['net']].append({k:float(v) for k,v in r.items() if k not in ('board','net')})
with open('pairs.csv','w',newline='') as dst:
 w=csv.writer(dst)
 w.writerow('board net target_ohm length_mm parallel_pct ref_pct initial_abs_error_ohm revised_abs_error_ohm min_ohm max_ohm within_10_pct_length_percent'.split())
 for (board,net),rows in groups.items():
  lengths=[r['length_mm'] for r in rows]
  avg=lambda f:sum(l*f(r) for l,r in zip(lengths,rows))/sum(lengths)
  z=[r['revised_ohm'] for r in rows]
  target=rows[0]['target_ohm']
  err=lambda key:avg(lambda r:abs(r[key]-target))
  w.writerow([board,net]+[round(x,2) for x in (target,sum(lengths),100*avg(lambda r:r['parallel']),100*avg(lambda r:r['reference']),err('baseline_ohm'),err('revised_ohm'),min(z),max(z),100*avg(lambda r:abs(r['revised_ohm']-target)<=target*.1))])
