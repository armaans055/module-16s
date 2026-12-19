import csv,math,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
with (root/'results.csv').open() as f:
    rows=list(csv.DictReader(f))

def miso():
    lines=['MISO release at controller input','Vrail rail 0 3.3']
    for load in [10,25,50]:
        lines.extend([f'R{load} rail data{load} 4747',f'C{load} data{load} 0 {load}p IC=0'])
    lines.extend(['.control','tran 0.1n 800n 0 0.1n uic'])
    for load in [10,25,50]:
        lines.append(f'meas tran rise{load} WHEN v(data{load})=2.31 rise=1')
    lines.extend(['quit','.endc','.end'])
    (root/'miso.cir').write_text('\n'.join(lines)+'\n')
    with tempfile.TemporaryDirectory() as tmp:
        result=subprocess.run([sys.argv[1],'-b',str(root/'miso.cir')],cwd=tmp,capture_output=True,text=True,check=True)
    measured={int(s.split()[0][4:]):1e9*float(s.split('=')[1]) for s in result.stdout.splitlines() if s.startswith('rise')}
    with (root/'miso.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Load_pF','Spice_ns','RC_ns','Halfcycle_reserve_1MHz_ns'])
        for load in [10,25,50]:
            rc=-math.log(.3)*4.747*load
            assert abs(rc-measured[load])<.1
            w.writerow([load,round(measured[load],4),round(rc,4),round(450-55-measured[load]-25,4)])
    return measured[50]

rise=miso()
with (root/'timing.csv').open('w',newline='') as f,(root/'path_proxy.csv').open('w',newline='') as diag,(root/'clock_guard.csv').open('w',newline='') as clocks:
    writer=csv.writer(f)
    writer.writerow(['Cable_m','Clock_kHz','Period_ns','Cable_roundtrip_ns','PCB_roundtrip_ns','Modeled_roundtrip_ns','ADI_cable_margin_ns','Period_floor_margin_ns','Return_budget_margin_ns','MISO_halfcycle_margin_ns','Screen'])
    compare=csv.writer(diag)
    compare.writerow(['Cable_m','Clock_kHz','Threshold_roundtrip_ns','Proxy_min_period_ns','Proxy_margin_ns','Proxy_screen'])
    guard=csv.writer(clocks)
    guard.writerow(['Cable_m','Clock_source','SCK_kHz','Period_ns','Early_edge_ns','Minimum_period_ns','Period_floor_margin_ns','ADI_cable_margin_ns','Screen'])
    for length in (2,10):
        selected=[r for r in rows if r['label'] in ('weak_2m','stress') and r['width']=='40' and int(r['cable_m'])==length]
        delay=sum(max(float(r['crossing_delay_ns']) for r in selected if r['direction']==d) for d in ('forward','reverse'))
        cable=2*max(float(r['cable_delay_ns']) for r in selected)
        pcb=2
        min_cable=900+cable+pcb
        for khz in [500,1000]:
            period=1e6/khz
            margins=[period-min_cable,period-1000,period-50-delay-425-55-rise-25,.45*period-55-rise-25]
            writer.writerow([length,khz,period,round(cable,4),pcb,round(delay,4),*[round(m,4) for m in margins],'within' if min(margins)>=0 else 'derate'])
            proxy=max(1000,900+delay)
            compare.writerow([length,khz,round(delay,4),round(proxy,4),round(period-proxy,4),'within' if period>=proxy else 'derate'])
        for source,khz,jitter in [('HSI16 high at 30C div32',16080/32,0),('ideal div16',1000,0),('ideal div16 with jitter',1000,1),('HSI16 high at 30C div16',16080/16,0),('qualified target 990k +0.5%',990*1.005,2),('backoff 950k +0.5%',950*1.005,2)]:
            period=1e6/khz
            minimum=period-jitter
            guard.writerow([length,source,round(khz,4),round(period,4),jitter,round(minimum,4),round(minimum-1000,4),round(minimum-min_cable,4),'within' if minimum>=1000 and minimum>min_cable else 'derate'])
