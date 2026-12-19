import csv,json,sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import Polygon,LineString
from shapely import union_all,make_valid,contains_xy

def axis(nodes,step):
 return np.unique(np.concatenate([np.linspace(a,b,max(2,int(np.ceil((b-a)/step))+1)) for a,b in zip(nodes,nodes[1:])]))

@lru_cache(None)
def impedance(width,gap,plane,step=.02,dk=4.4):
 a=gap/2
 b=a+width
 h=.2104 if plane else 1.5862
 x=axis([0,a,b,b+.4],step)
 x=np.r_[x,b+.4+np.geomspace(.05,6,18)]
 y=axis([-h,0,.035,.045,.3],step)
 y=np.r_[y,.3+np.geomspace(.05,6,18)]
 if not plane:y=np.r_[-h-np.geomspace(6,.05,18),y]
 X,Y=np.meshgrid(x,y)
 hot=(X>=a)&(X<=b)&(Y>=0)&(Y<=.035)
 fixed=hot|(X==0)|((Y==-h)&plane)
 idx=np.arange(X.size).reshape(X.shape)
 dx,dy=np.diff(x),np.diff(y)
 def cap(air):
  ym=(y[1:]+y[:-1])/2
  er=np.ones_like(ym)
  if not air:
   er[(ym<0)&(ym>-h)]=dk
   er[(ym>0)&(ym<.045)]=3.5
  def half(v):return (np.r_[0,v]+np.r_[v,0])/2
  gx=half(dy*er)[:,None]/dx
  gy=(er/dy)[:,None]*half(dx)
  i=np.r_[idx[:,:-1].ravel(),idx[:-1].ravel()]
  j=np.r_[idx[:,1:].ravel(),idx[1:].ravel()]
  g=np.r_[gx.ravel(),gy.ravel()]
  A=coo_matrix((np.r_[g,g,-g,-g],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(X.size,X.size)).tocsr()
  m=~fixed.ravel()
  u=hot.ravel().astype(float)
  u[m]=spsolve(A[m][:,m],-(A@u)[m])
  return u@(A@u)*8.8541878128e-12
 c,c0=cap(False),cap(True)
 return 2/(299792458*np.sqrt(c*c0)),np.sqrt(c/c0)/.299792458

def analyze(work,name):
 d=json.loads((work/(name+'.json')).read_text())
 layers={i:union_all([make_valid(Polygon(p[0],p[1:])) for p in d['copper'][i]]) for i in (1,2)}
 pairs=[('ISOSPI_A_P','ISOSPI_A_N',100)]
 pairs+= [('CAN_H','CAN_L',120),('J3_IP','J3_IM',100)] if name=='master' else [('LINK_IP','LINK_IM',100),('ISOSPI_B_P','ISOSPI_B_N',100)]
 for p,n,target in pairs:
  for first,second in ((p,n),(n,p)):
   def lines(net):return [(LineString([a,b]),w,l) for k,l,a,b,w in d['tracks'] if k==net and l!=-1]
   other=lines(second)
   for line,w,l in lines(first):
    count=int(np.ceil(line.length/.5))
    for i in range(count):
     pt=line.interpolate((i+.5)/count,normalized=True)
     near,v,k=min(other,key=lambda t:pt.distance(t[0]))
     q=near.interpolate(near.project(pt))
     ref=layers[1 if l==0 else 2]
     plane=bool(contains_xy(ref,pt.x,pt.y) and contains_xy(ref,q.x,q.y))
     spacing=pt.distance(q)
     same=k==l
     gap=spacing-(w+v)/2 if same else np.hypot(spacing,1.5862)-(w+v)/2
     parallel=abs(np.dot(np.diff(line.coords,axis=0)[0],np.diff(near.coords,axis=0)[0])/(line.length*near.length))
     valid=same and parallel>.98 and abs(np.dot(np.diff(line.coords,axis=0)[0],[pt.x-q.x,pt.y-q.y]))<.05*line.length
     modelgap=max(.1,min(6,round(gap*10)/10))
     z,delay=impedance(round((w+v)/2,4),modelgap,plane)
     original,_=impedance(.15,max(.1,min(6,round((gap+(w+v)/2-.15)*10)/10)),plane)
     yield [name,first,target,round(pt.x,3),round(pt.y,3),l,w,v,round(gap,4),modelgap,int(plane),int(valid),round(line.length/count,6),round(original,2),round(z,2),round(delay,3)]

if __name__=='__main__':
 rows=[]
 for name in ('master','monitor'):
  rows.extend(analyze(Path(sys.argv[1]),name))
 with open('sections.csv','w',newline='') as f:
  out=csv.writer(f)
  out.writerow('board net target_ohm x_mm y_mm layer width_mm peer_mm gap_mm model_gap_mm reference parallel length_mm baseline_ohm revised_ohm ps_mm'.split())
  out.writerows(rows)
 with open('convergence.csv','w',newline='') as f:
  out=csv.writer(f)
  out.writerow(['width','gap','plane','mesh','ohm','ps_mm'])
  for w,g,ref in [(.15,.3,True),(.375,1,True),(.28,2,True),(.375,1,False)]:
   for step in [.04,.02,.01]:
    out.writerow([w,g,ref,step,*impedance(w,g,ref,step)])


