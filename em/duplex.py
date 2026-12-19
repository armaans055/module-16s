import csv
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import cable
from couple import simulate,replace

def pulse(name,values,start,period,current):
    wave=['0n 0']
    for i,value in enumerate(values):
        t=start+i*period
        a=current*value
        wave.extend([f'{t}n 0',f'{t+6}n {a}',f'{t+40}n {a}',f'{t+46}n {-a}',f'{t+80}n {-a}',f'{t+86}n 0'])
    return f"I{name} 0 {name} PWL({' '.join(wave)})"

def test(folder,length,z,clock,mode):
    period=1000000//clock
    pattern=[1,-1,-1,1,-1,1,1,1]
    n=len(pattern)
    c=simulate.model('duplex','forward',40,'weak',length,z)
    lines=replace(c).splitlines()
    if mode=='broadband':
        lines=cable.broadband(lines,z,length)
    lines[1:2]=[pulse('A',pattern,40,period,c['drive']),pulse('B',[-1]*n,40+period//2,period,c['drive'])]
    lines=[f'tran 0.1n {period*n}n 0 0.1n' if line.startswith("tran ") else line for line in lines]
    text='\n'.join(lines)+'\n'
    (folder/'exchange.cir').write_text(text)
    if length==10 and z==100 and clock==1000 and mode=='broadband':
        Path('exchange.cir').write_text(text)
    subprocess.run([sys.argv[1],'-b','exchange.cir'],cwd=folder,capture_output=True,check=True,timeout=90)
    t,a,b=np.loadtxt(folder/'wave.txt',skiprows=1,usecols=[0,1,2]).T
    t*=1e9
    assert t[-1]>=period*n-.1
    widths=[]
    inversions=[]
    idle=[]
    for i,sign in enumerate(pattern):
        for offset,v in [(0,b*sign),(period//2,-a)]:
            start=i*period+offset+40
            m=(t>=start)&(t<min(start+period//2,period*n))
            times=t[m]-start
            values=v[m]
            p,w=simulate.longest(times,values,c['threshold'])
            q,u=simulate.longest(times,-values,c['threshold'])
            widths.extend([w,u])
            inversions.append(q-p)
            idle.append(abs(values[times>=250]).max())
    ok=min(widths)>=35 and min(inversions)>0 and max(inversions)<=70 and max(idle)<.05
    return [length,z,clock,mode,min(widths),max(inversions),max(idle),ok]

with tempfile.TemporaryDirectory() as d,open('duplex.csv','w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow('length_m z_ohm clock_kHz model minimum_ns max_inversion_ns max_idle_V pass'.split())
    for length in (10,2):
        for z in (95,100,105):
            for clock in (1000,500):
                for mode in ('constant','broadband'):
                    result=test(Path(d),length,z,clock,mode)
                    writer.writerow(result)
                    f.flush()
                    print(result,flush=True)
