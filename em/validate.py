import csv
import hashlib
import tempfile
import zipfile
from pathlib import Path
from itertools import product
from check_tail import spectrum,np

def rows(name):
    with Path(name+'.csv').open() as f:
        return list(csv.DictReader(f))

with tempfile.TemporaryDirectory() as work:
    with zipfile.ZipFile('solver_evidence.zip') as archive:
        assert archive.testzip() is None
        archive.extractall(work)
    evidence=rows('convergence')
    assert len(evidence)==14
    for row in evidence:
        tag='_'.join(['long' if row['target_decay_dB']=='55' else 'launch',row['board'],row['mesh_mm'],row['drive'],row['Dk'],str(float(row['air_mm']))])
        path=Path(tag+'.csv')
        assert row['csv_lf_sha256']==hashlib.sha256(path.read_text().encode()).hexdigest()
        record=np.loadtxt(path,delimiter=',',skiprows=1)
        actual=np.array([record[:,1]+1j*record[:,2],record[:,3]+1j*record[:,4]])
        port=int(row['drive'])
        replay=spectrum(Path(work)/tag,record[:,0]*1e6,1.,port)
        assert np.max(abs(actual-replay))<1e-8
    print('Replayed 14 sets of four port traces')

for variant in ('','_wide'):
    pulses=rows('coupled'+variant)
    bursts=rows('patterns'+variant)
    assert len(pulses)==108 and all(r['verdict']=='inside' for r in pulses)
    assert len(bursts)==24 and all(r['pass']=='True' for r in bursts)
    assert {(int(r['cable_m']),int(r['z']),int(r['bit_period_ns']),r['direction']) for r in bursts}==set(product((2,10),(95,100,105),(1000,2000),('forward','reverse')))
    print(variant or 'constant','burst minimum ns',min(float(r['minimum_ns']) for r in bursts))
duplex=rows('duplex')
assert len(duplex)==24 and all(r['pass']=='True' for r in duplex)
assert {(int(r['length_m']),int(r['z_ohm']),int(r['clock_kHz']),r['model']) for r in duplex}==set(product((2,10),(95,100,105),(500,1000),('constant','broadband')))
assert all(float(r['minimum_ns'])>=35 and 0<float(r['max_inversion_ns'])<=70 and float(r['max_idle_V'])<.05 for r in duplex)
print('duplex',min(float(r['minimum_ns']) for r in duplex),max(float(r['max_idle_V']) for r in duplex))
cable=rows('cable')
assert len(cable)==60 and max(abs(float(r['error_dB'])) for r in cable)<.02
for name in ('turnaround','wide'):
    data=rows(name)
    assert len(data)==36
    widths=['outgoing_first_ns','outgoing_second_ns','return_first_ns','return_second_ns']
    assert all(0<float(r['inversion_ns'])<=70 and max(float(r[k]) for k in ['idle_A_V','idle_B_V'])<.05 for r in data)
    change=max(abs(float(a[k])-float(b[k])) for a,b in zip(data[::2],data[1::2]) for k in widths)
    minimum=min(float(r[k]) for r in data for k in widths)
    assert minimum>=35 and change<.01
    print(name,minimum,change)
