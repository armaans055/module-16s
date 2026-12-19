from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
from simulate import model,run,longest

root=Path(__file__).resolve().parent
with TemporaryDirectory() as tmp,(root/'divider.csv').open('w',newline='') as file:
    out=csv.writer(file)
    out.writerow(['Top_ohm','Bottom_ohm','Harness_m','Z_ohm','Direction','Corner','Threshold_V','TX_mA','Width_min_ns','Width_min_plus20mV_ns','Residual_margin_mV','Drive_range'])
    for pair,m,z,direction,corner in product([(1210,787),(1500,634)],[2,10],[95,100,105],['forward','reverse'],['weak','strong']):
        c=model('bias',direction,40 if corner=='weak' else 60,corner,m,z,bias=pair)
        result,data=run(c,Path(tmp))
        t,tx,rx=data.T
        margin=(c['threshold']-result[7])*1000
        width=min(longest(t,polarity*rx,c['threshold']+.02)[1] for polarity in [-1,1])
        out.writerow([*pair,m,z,direction,corner,round(c['threshold'],5),round(c['drive']*1000,5),min(result[4:6]),round(width,4),round(margin,3),result[-1]])
