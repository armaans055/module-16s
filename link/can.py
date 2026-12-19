import csv,subprocess,tempfile,sys,itertools
from pathlib import Path
import numpy as np
bits='010110001010'
def simulate(directory,period,z,edge,source,current):
 duration=period*len(bits)
 waves=[]
 for k,bit in enumerate(bits):
  level=int(bit)*current
  waves.extend([f'{k*period+edge}n {level}m',f'{(k+1)*period}n {level}m'])
 lines=['CAN bench differential model',f'Ibus {source}l {source}h PWL(0 0 '+' '.join(waves)+')','Rend remoteh remotel 120','Rboard termh terml 120','Vmid mid 0 2.5']
 for leg,first,second,third,stub in [('h',5.65,6.5,7.7,4.6),('l',6.6,4.54,6.9,2.6)]:
  def sec(name,n1,n2,length):
   induct=length*6e-12*60
   cap=length*6e-12/120
   lines.extend([f'R{name}{leg} {n1}{leg} r{name}{leg} {length*.002}',f'L{name}{leg} r{name}{leg} {n2}{leg} {induct}',f'C{name}a{leg} {n1}{leg} 0 {cap}',f'C{name}b{leg} {n2}{leg} 0 {cap}'])
  sec('a','local','tap',first)
  sec('b','tap','esdnode',second)
  sec('c','esdnode','jack',third)
  sec('d','tap','term',stub)
  lines.extend([f'Cesd{leg} esdnode{leg} 0 17p',f'Ct{leg} local{leg} 0 20p',f'Cr{leg} remote{leg} 0 20p',f'Rcm{leg} local{leg} mid 20k',f'Rref{leg} remote{leg} mid 20k',f'Rloss{leg} jack{leg} near{leg} .18',f'Tbus{leg} near{leg} 0 remote{leg} 0 Z0={z/2} TD=10.752n'])
 lines.extend(['.control',f'tran .5n {duration}n 0 .5n','set wr_singlescale','set wr_vecnames','wrdata out.txt v(localh,locall) v(remoteh,remotel)','quit','.endc','.end'])
 text='\n'.join(lines)+'\n'
 (directory/'can.cir').write_text(text)
 subprocess.run([sys.argv[1],'-b','can.cir'],cwd=directory,capture_output=True,check=True)
 data=np.loadtxt(directory/'out.txt',skiprows=1)
 t=data[:,0]*1e9
 y=data[:,2 if source=='local' else 1]
 assert t[-1]>=duration-.1
 errors=[]
 for k,bit in enumerate(bits):
  mask=(t>=(k+.6)*period)&(t<=(k+.9)*period)
  errors.append(y[mask].min()-1 if bit=='1' else .4-y[mask].max())
 return [min(errors),y.max(),y.min(),min(errors)>0],text
with tempfile.TemporaryDirectory() as tmp,open('can.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['period_ns','ohms','edge_ns','source','drive_mA','minimum_margin_V','peak_V','min_V','inside'])
 for params in itertools.product([500,2000],[108,120,132],[10,50],['local','remote'],[27,35]):
  result,text=simulate(Path(tmp),*params)
  w.writerow([*params,*result])
  if params==(500,108,50,'local',27):Path('can.cir').write_text(text)
  assert result[-1]

