import sys
from pathlib import Path
import numpy as np
import csv

def spectrum(folder,freq,fraction,source=1):
    def wave(key):
        a=np.loadtxt(folder/key,comments='%')
        t,v=a[:int(len(a)*fraction)].T
        return (t[1]-t[0])*(np.exp(-2j*np.pi*freq[:,None]*t)@v)
    u,v=wave("port_ut_1"),wave("port_ut_2")
    i,j=wave("port_it_1"),wave("port_it_2")
    if source==2:u,v,i,j=v,u,j,i
    return np.array([(u-100*i)/(u+100*i),(v-100*j)/(u+100*i)])

def check(d):
    first=max(abs(d[0]))
    second=max(abs(d[1]))
    assert first<.001 and second<.001
    return first,second

def measure(a,b,freq):
    delay=max(abs(np.angle(a[1]/b[1])/(2*np.pi*freq)*1e12))
    assert delay<1
    return [*check(a-b),delay]

if __name__=='__main__':
    scratch=Path(sys.argv[1])
    with open('duration.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['board','max_abs_delta_reflection','max_abs_delta_transmission','max_delay_change_ps','half_delta_reflection','half_delta_transmission','half_delay_change_ps'])
        for board in ('master','monitor'):
            signals=[]
            for kind in ('launch','long'):
                tag=f'{kind}_{board}_0.18_1_4.4_12.0'
                data=np.loadtxt(Path(f'{tag}.csv'),delimiter=',',skiprows=1)
                data=data[data[:,0]<=250]
                freq=data[:,0]*1e6
                full=spectrum(scratch/tag,freq,1.)
                reported=np.array([data[:,1]+1j*data[:,2],data[:,3]+1j*data[:,4]])
                assert abs(full-reported).max()<1e-8,abs(full-reported).max()
                signals.append(full)
            half=spectrum(scratch/tag,freq,.5)
            w.writerow([board,*measure(*signals,freq),*measure(half,full,freq)])

