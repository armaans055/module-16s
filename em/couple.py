import sys,csv,tempfile
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path('../link').resolve()))
import simulate

def load(name,source):
 d=np.loadtxt(f'launch_{name}_0.18_{source}_4.4_12.0.csv',delimiter=',',skiprows=1)
 return d[:,0],d[:,1]+1j*d[:,2],d[:,3]+1j*d[:,4]

def model(p,f):
 z=1j*2*np.pi*f*1e6*p[0]*1e-9
 x=1j*2*np.pi*f*1e6*p[1]*1e-12
 y=1j*2*np.pi*f*1e6*p[2]*1e-12
 a=1+z*y
 b=z/100
 c=100*(x+y+x*y*z)
 d=1+z*x
 return np.array([a+b-c-d,-a+b-c+d,2*np.ones(len(f)),2*np.ones(len(f))])/(a+b+c+d)

params={}
import io
with (open('equivalent.csv','w',newline='') if __name__=='__main__' else io.StringIO()) as f:
 w=csv.writer(f)
 w.writerow(['board','series_nH','connector_pF','magnetics_pF','max_complex_residual'])
 for n in ['master','monitor']:
  mhz,s11,s21=load(n,1)
  _,s22,s12=load(n,2)
  data=np.array([s11,s22,s21,s12])
  m=mhz<=250
  def residual(p):
   return (model(p,mhz[m])-data[:,m]).ravel().view(float)
  fit=least_squares(residual,[12,.4,.3],bounds=(0,np.inf))
  err=np.max(abs(model(fit.x,mhz[m])-data[:,m]))
  print(n,fit.x,err)
  assert err<.005
  params[n]=fit.x
  w.writerow([n,*fit.x,err])
original=simulate.deck
def replace(case):
 lines=original(case).splitlines()
 for key,n in zip('AB',['master','monitor']):
  start=next(i for i,s in enumerate(lines) if s.startswith('C'+key+'2a '))
  stop=next(i for i,s in enumerate(lines) if s.startswith('C'+key+'esd '))
  L,c1,c2=params[n]
  series=sum(.000985*mm/width for mm,z,ps,width in simulate.geometry[n]['secondary'])
  lines[start:stop]=[f'R{key}pair {key}sec {key}mid {series}',f'L{key}pair {key}mid {key}jack {L}n',f'C{key}cable {key}jack 0 {c1}p',f'C{key}mag {key}sec 0 {c2}p']
 return '\n'.join(lines)+'\n'
def alternate(case):
 import cable
 return '\n'.join(cable.broadband(replace(case).splitlines(),case['cable_z'],case['cable_m']))+'\n'

wide_mode=len(sys.argv)>2 and sys.argv[2]=='broadband'
simulate.deck=alternate if wide_mode else replace
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as folder,open('coupled_wide.csv' if wide_mode else 'coupled.csv','w',newline='') as f:
  w=csv.writer(f)
  w.writerow('cable_m case direction impedance width_ns limiting peak_V delay_ns first_ns second_ns inversion_ns tail_V settle_ns verdict drive'.split())
  for length in [2,10]:
   for direction in ['forward','reverse']:
    for width in ([40,120] if direction=='forward' else [40]):
     for kind,off in [('weak',0),('typical',10),('strong',20)]:
      for z in (95,100,105):
       for limit in (False,True):
        case=simulate.model(kind,direction,width+off*(3 if width==120 else 1),kind,length,z)
        case['limited']=limit
        res,trace=simulate.run(case,Path(folder))
        w.writerow([length,kind,direction,z,case['width'],limit,res[0],*res[3:]])
        if length==10 and case['width']==40 and direction=='reverse' and limit and z==95:Path('coupled_wide.cir' if wide_mode else 'coupled.cir').write_text(simulate.deck(case))
  
