from pathlib import Path
import json,math,subprocess,sys,tempfile,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
geometry=json.loads((root/'geometry.json').read_text())

def deck(case):
    c=case
    src,dst=('A','B') if c['direction']=='forward' else ('B','A')
    width=c['width']
    drive=c['drive'] if src=='A' else -c['drive']
    dv=c['edge']
    t0=40
    times=[0,t0,t0+dv,t0+width,t0+width+dv,t0+2*width,t0+2*width+dv]
    if c['gap']:
        times=[0,t0,t0+dv,t0+width,t0+width+dv,t0+width+c['gap'],t0+width+c['gap']+dv,t0+2*width+c['gap'],t0+2*width+c['gap']+dv]
    wave=' '.join(f'{t}n {v:.9g}' for t,v in zip(times,[0,0,drive,drive,0,0,-drive,-drive,0] if c["gap"] else [0,0,drive,drive,-drive,-drive,0]))
    rows=['isoSPI differential port experiment',f'Itransmit 0 {src} PWL({wave})']
    if c['limited']:
        rows.append(f'Blimit {src} 0 I=(max(v({src})-1.6,0)+min(v({src})+1.6,0))/2')
    def section(label,a,b,mm,z,ps,width=.31):
        td=mm*ps*1e-12
        cap=td/z/2
        induct=z*td
        rows.extend([f'C{label}a {a} 0 {cap:.10g}',f'R{label} {a} {label}mid {0.000985*mm/width:.7g}',f'L{label} {label}mid {b} {induct:.10g}',f'C{label}b {b} 0 {cap:.10g}'])
    for n,board in enumerate(['master','monitor']):
        key='AB'[n]
        local=geometry[board]
        primary=key+'pri'
        term=key+'term'
        rows.extend([f'Rinput{key} {key} 0 70k',f'Cinput{key} {key} 0 {c["portcap"]}p',f'Rterm{key} {term} 0 {c["termination"]}'])
        for j,(a,b,length,z,ps) in enumerate(local['primary']):
            section(key+str(j),key+a,key+b,length,z,ps)
        lp=c['mag']
        ratio=c['ratio'] if n==0 else 1/c['ratio']
        k=math.sqrt(1-c['leak']/lp)
        rows.extend([f'R{key}pri {primary} {key}p 0.45',f'L{key}p {key}p 0 {lp}u',f'L{key}s {key}s 0 {lp*ratio**2:.8g}u',f'K{key} L{key}p L{key}s {k:.10g}',f'R{key}sec {key}s {key}sec 0.85',f'C{key}par {key}sec 0 {c["stray"]}p'])
        for j,(length,z,ps,width_mm) in enumerate(local['secondary']):
            start=key+'sec' if j==0 else key+'inner'
            end=key+'outer' if j else key+'inner'
            section(key+str(j+2),start,end,length,(c['impedance'] or z) if j else z,ps,width_mm)
        rows.append(f'L{key}launch {key}outer {key}jack {local["launch_nH"]}n')
        rows.append(f'C{key}esd {key}jack 0 {c["esd"][n]}p')
    z=c['cable_z']
    length=c['cable_m']
    a=10**((c['loss']*(length-.2)+.20)/40)
    series=z*(a-1)/(a+1)
    shunt=2*z*a/(a*a-1)
    for side in 'AB':
        rows.extend([f'R{side}dc {side}jack {side}r {c["loop_ohm"]/2:.9g}',f'R{side}a {side}r {side}pad {series:.9g}',f'R{side}b {side}pad {side}line {series:.9g}',f'R{side}sh {side}pad 0 {shunt:.9g}'])
    rows.extend([f'Tpair Aline 0 Bline 0 Z0={z} TD={c["cable_delay_ns"]:.9g}n','.options method=trap reltol=0.0001','.control',f'tran 0.1n {int(2*width+270)}n 0 0.1n','set wr_singlescale','set wr_vecnames',f'wrdata wave.txt v({src}) v({dst}) v(ajack) v(bjack)','quit','.endc','.end'])
    return '\n'.join(rows)+'\n'

def longest(t,y,threshold):
    on=np.flatnonzero(np.diff(np.r_[False,y>threshold,False]))
    if not len(on):return np.nan,0.
    spans=[]
    for left,right in on.reshape(-1,2):
        def cross(k):
            return t[k-1]+(threshold-y[k-1])*(t[k]-t[k-1])/(y[k]-y[k-1])
        start=cross(left) if left else t[0]
        stop=cross(right) if right<len(t) else t[-1]
        spans.append((start,stop-start))
    return max(spans,key=lambda pair:pair[1])

def run(case,folder):
    path=folder/'run.cir'
    path.write_text(deck(case))
    completed=subprocess.run([sys.argv[1],'-b','run.cir'],cwd=folder,check=True,capture_output=True,text=True)
    if 'error' in (completed.stdout+completed.stderr).lower():raise RuntimeError(completed.stderr)
    data=np.loadtxt(folder/'wave.txt',skiprows=1)
    t,tx,rx=data[:,:3].T
    t=t*1e9
    width=case['width']
    assert t[-1]>2*width+269
    if case['direction']=='reverse':rx=-rx
    th=case['threshold']
    start,pos=longest(t,rx,th)
    stop,neg=longest(t,-rx,th)
    minimum=35 if width<100 else 110
    window=70 if width<100 else 220
    end=stop+neg
    tail=t>end+30
    peak_tail=np.max(np.abs(rx[tail]))
    last=np.flatnonzero((t>=stop)&(np.abs(rx)>.05))
    settle=t[last[-1]]-end if len(last) and last[-1]<len(t)-1 else np.nan
    verdict='inside' if peak_tail<th and min(pos,neg)>=minimum and 0<stop-start<=window else 'review'
    if case['direction']=='reverse':rx=-rx
    compliance='sensitivity' if case['limited'] else 'extrapolated' if max(abs(tx))>1.6 else 'within'
    return [round(float(x),4) for x in (max(abs(tx)),max(rx),min(rx),start-40,pos,neg,stop-start,peak_tail,settle)]+[verdict,compliance],np.column_stack([t,tx,rx])

def model(label,direction,width,corner='typical',length=2,z=100,stub=0,legacy=False,bias=(1500,634),gap=0):
    weak=corner=='weak'
    high=corner=='strong'
    top,bottom=bias
    total=top+bottom
    drive=(1.9*18/(total*1.01) if weak else 2.1*22/(total*.99) if high else 40/total)
    th=(.6*2.1*bottom*1.01/(top*.99+bottom*1.01) if weak else .4*1.9*bottom*.99/(top*1.01+bottom*.99) if high else bottom/total)
    return dict(label=label,limited=False,top_ohm=top,bottom_ohm=bottom,gap=gap,direction=direction,width=width,corner=corner,cable_m=length,cable_z=z,impedance=stub,drive=drive,threshold=th,edge=6 if weak else 2 if high else 4,termination=99 if weak else 101 if high else 100,portcap=10 if weak else 5,mag=150 if weak else 450 if high else 300,leak=.5 if weak else .25,ratio=.98 if weak else 1.02 if high else 1,esd=[(45 if weak else 35) if legacy else (2 if weak else 1),2 if weak else 1],stray=12 if weak else 5,loss=.191 if weak else .056,loop_ohm=.15*(length-.2)+.20,cable_delay_ns=(length-.2)*(4.3 if weak else 4.2)+.2*5.4+2)

def scenarios():
    for direction in ('forward','reverse'):
        for width in ((50,150) if direction=='forward' else (50,)):
            yield model('nominal',direction,width)
        for width in ((40,120) if direction=='forward' else (40,)):
            for z in (95,105):
                yield model('stress',direction,width,'weak',10,z)
                yield model('legacy',direction,width,'weak',10,z,legacy=True)
            for z in (95,100,105):
                yield model('short',direction,width,'weak',.5,z)
                yield model('weak_2m',direction,width,'weak',2,z)
                yield model('weak_5m',direction,width,'weak',5,z)
            yield model('stress',direction,width,'weak',10,100)
        for width in ((60,180) if direction=='forward' else (60,)):
            yield model('strong',direction,width,'strong',.5,105)
        for z in (95,105):
            yield model('gap',direction,40,'weak',10,z,gap=10)

        for length in (1,3,4,6,7,8,9):
            for z in (95,100,105):
                yield model('length_sweep',direction,40,'weak',length,z)
        for z in (85,100,125,150,175,200):
            yield model('pcb_sweep',direction,40,'weak',10,95,z)

if __name__=='__main__':
    cases=list(scenarios())
    cases.extend([dict(case,limited=True) for case in cases if case['label'] in ('nominal','strong','weak_2m')])
    traces={}
    with tempfile.TemporaryDirectory() as tmp,(root/'results.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(list(cases[0])+['peak_tx_abs_V','positive_peak_V','negative_peak_V','crossing_delay_ns','first_ns','second_ns','inversion_ns','tail_after30_V','settle50mV_ns','width_screen','drive_range'])
        for case in cases:
            result,data=run(case,Path(tmp))
            writer.writerow(list(case.values())+result)
            if not case['limited'] and case['direction']=='forward' and case['impedance']==0 and ((case['cable_z']==95 and case['label'] in ('stress','legacy','weak_2m')) or case['label']=='nominal') and case['width']<100:
                label=case['label']
                traces[label]=(case,data)
                (root/(label+'.cir')).write_text(deck(case))
                np.savetxt(root/(label+'.csv'),data[::5],delimiter=',',fmt='%.7g',header='time_ns,tx_V,rx_V',comments='')
    with (root/'results.csv').open() as stream:
        records=list(csv.DictReader(stream))
    with (root/'envelope.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['Cable_m','Cases','Inside_width_screen','Min_first_ns','Min_second_ns','Max_tail_after_30ns_V','Max_settle_50mV_ns','Max_threshold_delay_ns'])
        for m in [.5,1,2,3,4,5,6,7,8,9,10]:
            selected=[r for r in records if r['width']=='40' and r['limited']=='False' and float(r['cable_m'])==m and r['label'] in ['length_sweep','weak_2m','stress','weak_5m','short']]
            assert len(selected)==6
            writer.writerow([m,len(selected),sum(r['width_screen']=='inside' for r in selected)]+[func(float(r[signal]) for r in selected) for signal,func in [('first_ns',min),('second_ns',min),('tail_after30_V',max),('settle50mV_ns',max),('crossing_delay_ns',max)]])
    fig,axes=plt.subplots(3,1,figsize=(9,9.2),layout='constrained')
    for ax,key in zip(axes,['nominal','weak_2m','stress']):
        case,data=traces[key]
        t,tx,rx=data.T
        ax.plot(t,tx,color='#697a92',label='Transmitted',lw=1.3)
        ax.plot(t,rx,color='#006751',label='Received',lw=1.9)
        if key=='stress':
            alt=traces['legacy'][1]
            ax.plot(alt[:,0],alt[:,2],label='Previous D4, 45 pF',color='#bb5511',lw=1.6)
        for sign in [-1,1]:ax.axhline(sign*case['threshold'],color='#812c55',ls='--',lw=.9)
        ax.set_title(f"{case['cable_m']} m cable  ·  {case['cable_z']} Ω  ·  {case['width']} ns per half  ·  ±{case['threshold']:.3f} V threshold",loc='left',weight='bold')
        ax.set(xlim=(25,260),ylabel='Differential V')
        ax.grid(alpha=.17)
        ax.spines[['right','top']].set_visible(False)
        ax.legend(loc='lower right',fontsize=8)
    axes[-1].set_xlabel('Time (ns)')
    fig.savefig(root/'pulses.png',dpi=170)
