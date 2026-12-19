import csv,subprocess,tempfile,sys
from pathlib import Path
import numpy as np
from couple import simulate,replace

broadband=len(sys.argv)>2 and sys.argv[2]=='broadband'
import cable

def source(name,start,amp):
 t=start
 return f'I{name} 0 {name} PWL(0n 0 {t}n 0 {t+6}n {amp} {t+40}n {amp} {t+46}n {-amp} {t+80}n {-amp} {t+86}n 0)'

def run(folder,length,z,offset,step):
 c=simulate.model('turn','forward',40,'weak',length,z)
 deck=replace(c).splitlines()
 if broadband:
  deck=cable.broadband(deck,z,length)
 deck[1]=source('A',40,c['drive'])+'\n'+source('B',40+offset,-c['drive'])
 deck=[f'tran {step}n 1200n 0 {step}n' if x.startswith('tran ') else x for x in deck]
 text='\n'.join(deck)+'\n'
 (folder/'turn.cir').write_text(text)
 subprocess.run([sys.argv[1],'-b','turn.cir'],cwd=folder,timeout=12,capture_output=True,check=True)
 t,a,b=np.loadtxt(folder/'wave.txt',skiprows=1,usecols=[0,1,2]).T
 t*=1e9
 assert t[-1]>=1199.9
 widths=[]
 inversion=[]
 for begin,end,v in [(40,40+offset,b),(40+offset,1200,-a)]:
  m=(t>=begin)&(t<end)
  p,w=simulate.longest(t[m],v[m],c['threshold'])
  n,u=simulate.longest(t[m],-v[m],c['threshold'])
  widths.extend([w,u])
  inversion.append(n-p)
 assert min(inversion)>0
 if z==100 and length==10 and offset==500 and step==.05:Path('wide.cir' if broadband else 'turn.cir').write_text(text)
 return [*widths,max(inversion),max(np.abs(a[t>1050])),max(np.abs(b[t>1050]))]

with tempfile.TemporaryDirectory() as tmp,open('wide.csv' if broadband else 'turnaround.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow('length_m z_ohm offset_ns step_ns outgoing_first_ns outgoing_second_ns return_first_ns return_second_ns inversion_ns idle_A_V idle_B_V'.split())
 for length in [2,10]:
  for z in [95,100,105]:
   for offset in [300,400,500]:
    for step in [.1,.05]:
     result=run(Path(tmp),length,z,offset,step)
     w.writerow([length,z,offset,step,*result])
     f.flush()
     assert min(result[:4])>=35 and result[4]<=70 and max(result[5:])<.05,result
