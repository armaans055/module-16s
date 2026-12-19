from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as PlotPolygon
from check import domain
import csv,json,subprocess,sys

out=Path(__file__).resolve().parent
boards=dict(json.loads(line) for line in subprocess.check_output([sys.argv[1],str(out/'extract.py')],text=True).splitlines())
cases=[('monitor','cable','module','Monitor isoSPI'),('master','cable','logic','Master isoSPI'),('master','logic','shunt','Master shunt')]
with (out/'barriers.csv').open() as f:
    rows=list(csv.DictReader(f))
fig,axes=plt.subplots(1,3,figsize=(12,4.75),layout='constrained')
for ax,(name,a,b,title) in zip(axes,cases):
    row=next(r for r in rows if r['Board']==name and r['Layer']=='F.Cu' and r['Subset']=='copper' and r['First']==a and r['Second']==b)
    x,y,X,Y=[float(row[k+'_mm']) for k in ('X1','Y1','X2','Y2')]
    u,v=(x+X)/2,(y+Y)/2
    colors={a:'#007766',b:'#355e89'}
    for layer,net,label,contours in boards[name]['items']:
        if layer!='F.Cu':continue
        ring=contours[0]
        if abs(ring[0][0]-u)>50 or abs(ring[0][1]-v)>50:continue
        ax.add_patch(PlotPolygon(ring,closed=True,fc=colors.get(domain(name,net),'#888888'),ec='none'))
    ax.plot([x,X],[y,Y],c='#c73522',lw=2,marker='o',ms=4,zorder=4)
    ax.text(u,v-1.25,f"{float(row['Gap_mm']):.3f} mm",color='#aa240e',weight='bold',ha='center',bbox=dict(facecolor='white',edgecolor='none',alpha=.95,pad=1.5))
    ax.set_xlim(u-10,u+10)
    ax.set_ylim(v+10,v-10)
    ax.set_aspect('equal')
    ax.set_title(title,loc='left',weight='bold',pad=12)
    ax.set_xlabel('X (mm)')
    ax.tick_params(labelsize=8)
    ax.set_axisbelow(True)
    ax.grid(alpha=.2)
    for i,k in enumerate([a,b]):
        ax.text(.01+.51*i,-.22,k.capitalize(),color=colors[k],transform=ax.transAxes,weight='bold')
axes[0].set_ylabel('Y (mm)')
fig.suptitle('Minimum front copper separation',fontsize=15,weight='bold')
fig.savefig(out/'barriers.png',dpi=180,bbox_inches="tight",pad_inches=0.18)
