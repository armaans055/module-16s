import csv,sys,re,hashlib,json
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt
scratch=Path(sys.argv[1])
from convergence import examine
examine(scratch)
fig,axes=plt.subplots(1,2,figsize=(11,4.6),layout='constrained')
with open('sweep.csv','w',newline='') as f:
 writer=csv.writer(f)
 writer.writerow('board grid_mm source dk air_mm steps cells tail_fraction worst_return_dB worst_transmission_dB delay_100_ps max_power_error max_reflection_delta max_delay_delta_ps'.split())
 for board in ('master','monitor'):
  assert json.loads(Path(board+'.json').read_text())['sha256']==hashlib.sha256(Path('../boards',board+'.kicad_pcb').read_bytes()).hexdigest()
  def read(file):return np.loadtxt(file,delimiter=',',skiprows=1)
  a,b=[read(f'launch_{board}_0.18_{s}_4.4_12.0.csv') for s in (1,2)]
  sel=a[:,0]<=250
  assert abs(a[sel,3:5]-b[sel,3:5]).max()<.003
  files=sorted(Path('.').glob(f'launch_{board}_*.csv'))
  assert len(files)==6
  for file in files:
   _,n,mesh,port,dk,air=file.stem.split('_')
   log=scratch/f'{n}_{mesh}_{port}_{dk}_{int(float(air))}_{36000 if mesh=="0.135" or air=="22.0" else 24000}.txt'
   text=log.read_text()
   tail=max(float(line.split()[-1]) for line in text.splitlines() if line.startswith('tail '))
   cells=re.search(r'(\d+) FDTD cells',text)[1]
   assert 'Unused primitive' not in text
   d=read(file)
   ref=a if port=='1' else b
   rloss=d[sel,5].min()
   tx=d[sel,6].min()
   delay=d[d[:,0]==100,7][0]
   power=abs(d[sel,8]-1).max()
   dr=np.linalg.norm(d[sel,1:3]-ref[sel,1:3],axis=1).max()
   dt=abs(d[sel,7]-ref[sel,7]).max()
   writer.writerow([board,mesh,port,dk,air,int(re.search(r'Time for (\d+) iterations',text)[1]),cells,*[round(x,7) for x in [tail,rloss,tx,delay,power,dr,dt]]])
   assert rloss>20 and tx>-.1 and tail<.001 and power<.003 and dr<.025 and dt<10,(file,rloss,tx,tail,power,dr,dt)
  with open(board+'.s2p','w') as s:
   s.write('# MHz S RI R 100\n')
   for u,v in zip(a,b):s.write(' '.join(map(str,[u[0],*u[1:5],*v[3:5],*v[1:3]]))+'\n')
  for idx,d in enumerate((a,b)):
   for ax,k in zip(axes,(5,6)):
    ax.semilogx(d[:,0],d[:,k],label=board.title()+(' from jack' if not idx else ' from winding'),color='#127669' if board=='master' else '#b35218',ls='--' if idx else '-')
for ax,title in zip(axes,['Return loss (dB)','Transmission (dB)']):
 ax.set(xlabel='Frequency (MHz)',title=title,xlim=(1,1000))
 ax.grid(alpha=.2)
 ax.axvspan(250,1000,color='gray',alpha=.13)
axes[0].legend(fontsize=8)
fig.suptitle('Differential launches at 100 Ω   /   shaded region outside the 250 MHz screen')
fig.savefig('launches.png',dpi=170)

