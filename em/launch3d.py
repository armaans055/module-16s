from pathlib import Path
from openEMS import openEMS
from CSXCAD import ContinuousStructure
import numpy as np
import sys,json,csv
name=sys.argv[1]
root=Path.cwd()
step=float(sys.argv[2])
source=int(sys.argv[3])
dk=float(sys.argv[4])
margin=float(sys.argv[5])
count=int(sys.argv[7]) if len(sys.argv)>7 else 24000
tag=f'launch_{name}_{step}_{source}_{dk}_{margin}'
if count==48000:tag=tag.replace('launch_','long_')
out=Path(sys.argv[6]).resolve()/tag
out.mkdir(exist_ok=True,parents=True)
data=json.loads(Path(name+'.json').read_text())
master=name=='master'
y0=3.25 if master else 1.
a=1.27 if master else 1.25
h=1.5558
fd=openEMS(NrTS=count,EndCriteria=10**(-5.5) if count==48000 else 1e-5)
fd.SetGaussExcite(0,6e9)
fd.SetBoundaryCond(['PML_8']*6)
cs=ContinuousStructure()
fd.SetCSX(cs)
grid=cs.GetGrid()
grid.SetDeltaUnit(.001)
def interval(points,delta):
 return np.unique(np.round(np.concatenate([np.linspace(x,y,max(2,int(np.ceil((y-x)/delta))+1)) for x,y in zip(points,points[1:])]),7))
def pad(x):
 outer=np.cumsum(step*1.32**np.arange(1,18))
 outer=outer[outer<margin]
 outer=np.r_[outer,outer[-1]+np.arange(1,9)*(outer[-1]-outer[-2])]
 return np.r_[x[0]-outer[::-1],x,x[-1]+outer]
x=interval([0,.195,a-.5,a,1.605,2.39,2.69,3.25],step)
grid.AddLine('x',pad(np.r_[-x[:0:-1],x]))
grid.AddLine('y',pad(interval([y0-1.25,y0,9.15,10.79,11.81,12.75],step*1.35)))
grid.AddLine('z',pad(interval([-h,0,.6],step*1.3)))
board=cs.AddMaterial('fr4',epsilon=dk)
board.AddBox([-500,0 if master else -4,-h],[500,500,0],priority=1)
metal=cs.AddMetal('Cu')
from shapely import Polygon,union_all
merged=union_all([Polygon(sh['outline']) for sh in data['shapes']])
assert len(merged.geoms)==3
for piece in merged.geoms:
 assert not piece.interiors
 metal.AddPolygon(np.array(piece.exterior.coords)[:-1].T.tolist(),'z',0,priority=5)
for shape in data['shapes']:
 pts=np.array(shape['outline']).T.tolist()

 if shape['hole']:
  metal.AddPolygon(pts,'z',-h,priority=5)
  u,v=shape['center']
  metal.AddCylinder([u,v,-h],[u,v,.6],shape['hole']/2,priority=6)
for u in (-2.54,2.54):
 metal.AddBox([u-.15,11.65,0],[u+.15,11.97,.6],priority=6)
ports=[]
for i,(span,y) in enumerate([(a-.5,y0),(2.39,11.81)],1):
 ports.append(fd.AddLumpedPort(i,100,[-span,y,.6],[span,y,.6],'x',excite=int(i==source),priority=4))
fd.Run(str(out),numThreads=3,verbose=0)
freq=np.array([1,5,10,20,30,50,75,100,150,200,250,300,400,500,750,1000,1500,2000,3000,4000])*1e6
for port in ports:port.CalcPort(str(out),freq)
inc=ports[source-1].uf_inc
r=ports[source-1].uf_ref/inc
t=ports[2-source].uf_ref/inc
with open(root/(tag+'.csv'),'w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['MHz','Sii_real','Sii_imag','Sji_real','Sji_imag','return_dB','transmit_dB','phase_delay_ps','power_ratio'])
 for hz,v,q in zip(freq,r,t):
  w.writerow([hz/1e6,v.real,v.imag,q.real,q.imag,-20*np.log10(abs(v)),20*np.log10(abs(q)),-np.angle(q)/2/np.pi/hz*1e12,abs(v)**2+abs(q)**2])
print(tag,abs(r[:10]),abs(t[:10]))

for port in ['ut','it']:
 for i in [1,2]:
  trace=np.loadtxt(out/('port_'+port+'_'+str(i)),comments='%')[:,1]
  print('tail',port,i,max(abs(trace[-10:]))/max(abs(trace)))







