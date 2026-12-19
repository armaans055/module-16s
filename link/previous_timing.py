import csv,math
from pathlib import Path
root=Path(__file__).resolve().parent
with (root/'previous_results.csv').open() as f:
    rows=list(csv.DictReader(f))
with (root/'previous_timing.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['Cable_m','Clock_kHz','Period_ns','Cable_roundtrip_ns','Modeled_roundtrip_ns','ADI_cable_margin_ns','Path_screen_margin_ns','Return_budget_margin_ns','MISO_halfcycle_margin_ns','Screen'])
    for length in (2,10):
        delay=sum(max(float(r['crossing_delay_ns']) for r in rows if r['label'] in ('weak_2m','stress') and r['width']=='40' and r['direction']==d and int(r['cable_m'])==length) for d in ('forward','reverse'))
        cable=2*length*5.376
        rise=-math.log(1-.7)*4700*1.01*.025
        for khz in [500,1000]:
            period=1e6/khz
            margins=[period-max(1000,900+cable),period-max(1000,900+delay),period-50-delay-425-55-rise-25,period/2-55-rise-25]
            writer.writerow([length,khz,period,round(cable,4),round(delay,4),*[round(m,4) for m in margins],'within' if min(margins)>=0 else 'derate'])
