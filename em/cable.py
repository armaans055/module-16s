from pathlib import Path
import csv,sys,tempfile,subprocess
from functools import lru_cache
import numpy as np
from scipy.optimize import nnls,least_squares

mhz=np.array([1,4,10,16,31.25,62.5,100,250,400,500])
loss=np.array([2.1,3.8,5.9,7.5,10.5,15,19.1,31.1,40.1,45.3])/10
poles=np.array([.5,2,6,15,40,100,250,500,1000,3000])
basis=1j*mhz[:,None]/(poles+1j*mhz[:,None])
delay=4.30
loop=.150

@lru_cache(None)
def fit(z):
    initial=nnls(basis.real,loss*np.log(10)/20-loop*10/(2*z))[0]
    def residual(c):
        r=basis@c/4+loop*10/(4*z)
        g=basis@c/2
        a=1+r*g
        b=2*r+r*r*g
        s21=2/(2*a+b+g)
        s11=(b-g)/(2*a+b+g)
        phase=np.exp(-2j*np.pi*mhz*.001*delay*10)
        through=s21**2*phase/(1-(s11*phase)**2)
        return -20*np.log10(abs(through))-loss
    return least_squares(residual,initial,bounds=(0,np.inf)).x

def network(z,length):
    length-=.2
    rows=[]
    for side in 'AB':
        ratio=10**(.1/20)
        r=z*(ratio-1)/(ratio+1)
        shunt=2*z*ratio/(ratio**2-1)
        rows.extend([f'R{side}tail {side}jack {side}lead {r+.1}',f'R{side}tailsh {side}lead 0 {shunt}',f'R{side}return {side}lead {side}main {r}'])
        for arm,src,dst in [('p',side+'main',side+'pad'),('q',side+'pad',side+'line')]:
            tag=side+arm
            rows.append(f'R{tag}dc {src} {tag}0 {loop*length/4}')
            j=0
            for pole,c in zip(poles,fit(z)):
                if c<1e-6:continue
                r=c*z*length/40
                w=2*np.pi*pole*1e6
                rows.extend([f'R{tag}{j} {tag}{j} {tag}{j+1} {r}',f'L{tag}{j} {tag}{j} {tag}{j+1} {r/w}'])
                if arm=='p':
                    g=c*length/(20*z)
                    rows.extend([f'R{side}s{j} {side}pad {side}s{j} {1/g}',f'C{side}s{j} {side}s{j} 0 {g/w}'])
                j+=1
            rows=[row.replace(f' {tag}{j} ',f' {dst} ') for row in rows]
    rows.append(f'Tpair Aline 0 Bline 0 Z0={z} TD={delay*length+3.08}n')
    return rows

def broadband(lines,z,length):
    a=next(i for i,line in enumerate(lines) if line.startswith('RAdc '))
    b=next(i for i,line in enumerate(lines) if line.startswith('Tpair '))
    lines[a:b+1]=network(z,length)
    return [x.replace('method=trap','method=gear maxord=2') for x in lines]

def check():
    with tempfile.TemporaryDirectory() as d,open('cable.csv','w',newline='') as f:
        folder=Path(d)
        w=csv.writer(f)
        w.writerow(['length_m','ohms','MHz','target_dB','simulated_dB','error_dB'])
        for length in (2,10):
            for z in (95,100,105):
                deck=['matched line','Vin in 0 AC 2',f'Rsource in Ajack {z}',f'Rload Bjack 0 {z}',*network(z,length),'.control','ac lin 1997 1Meg 500Meg','set wr_singlescale','set wr_vecnames','wrdata loss.txt vdb(Bjack)','quit','.endc','.end']
                (folder/'test.cir').write_text('\n'.join(deck)+'\n')
                subprocess.run([sys.argv[1],'-b','test.cir'],cwd=folder,capture_output=True,check=True)
                freq,db=np.loadtxt(folder/'loss.txt',skiprows=1).T
                for m,l in zip(mhz,loss):
                    k=np.argmin(abs(freq-m*1e6))
                    assert abs(freq[k]-m*1e6)<1
                    target=l*(length-.2)/10+.2+20*np.log10(1+.2/(2*z))
                    w.writerow([length,z,m,target,-db[k],-db[k]-target])

if __name__=='__main__':
    check()

