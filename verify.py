import ast,csv,io,tokenize
from pathlib import Path
if not __debug__:raise RuntimeError("Enable assertions to verify the results")
def rows(path):
 with open(path,encoding='utf-8-sig') as f:
  return list(csv.DictReader(f))
for path in Path('.').rglob('*.py'):
 code=path.read_text(encoding='utf-8-sig')
 ast.parse(code)
 assert not any(t.type==tokenize.COMMENT for t in tokenize.generate_tokens(io.StringIO(code).readline)),path
tests=rows('control/tests.csv')
assert len(tests)==25 and all(r['status']=='pass' for r in tests)
a={r['mode']:r for r in rows('twin/results.csv')+rows('twin/sensitivity.csv')}
gain=float(a['active']['Ah'])/float(a['off']['Ah'])-1
loss=lambda key:float(a[key]['balancer_loss_Wh'])
saving=1-loss('active_target')/loss('passive_target')
assert .089<gain<.090 and .798<saving<.800 and loss('passive')<loss('active')
import hashlib,json,zipfile
fab=Path('fab')
for rel,digest in json.loads((fab/'sha256.json').read_text()).items():
 assert hashlib.sha256((fab/rel).read_bytes()).hexdigest()==digest,rel
for name,count,pages in [('monitor',273,27),('master',67,10)]:
 drc=json.loads((fab/(name+'-drc.json')).read_text())
 assert all(not drc[k] for k in ['violations','unconnected_items','schematic_parity'])
 sheets=json.loads((fab/(name+'-erc.json')).read_text())['sheets']
 assert len(sheets)==pages and all(not v['violations'] for v in sheets)
 bom=rows(fab/name/(name+'_bom.csv'))
 assert all(v['MPN'] and v['Rating'] for v in bom)
 positions=rows(fab/name/(name+'-positions.csv'))
 assert len(positions)==count and {v['Ref'] for v in positions}=={v['Reference'] for v in bom if not v['Reference'].startswith('J')}
 with zipfile.ZipFile(fab/(name+'-fabrication.zip')) as z:
  assert len(z.namelist())==13 and z.testzip() is None
  for file in z.namelist():
   assert z.read(file)==(fab/name/file).read_bytes()
 print(name,pages,'sheets',count,'placements',len(bom),'fitted')
print(len(tests),'cases passed',format(gain,'.2%'),'capacity gain',format(saving,'.2%'),'loss reduction at target')

ins=json.loads(Path('insulation/inputs.json').read_text())
for row in Path('thermal/boards.sha256').read_text().splitlines():
 name,h=row.split()
 assert hashlib.sha256(Path('boards',name+'.kicad_pcb').read_bytes()).hexdigest()==h==ins[name][0]
gaps=rows('insulation/monitor-pairs.csv')
assert len(gaps)>200 and all(r['Status']=='above' for r in gaps)
pairs=rows('boards/pairs.csv')
assert len(pairs)==12 and all(float(r['revised_abs_error_ohm'])<float(r['initial_abs_error_ohm']) for r in pairs)
assert len(rows('thermal/derating.csv'))==861 and len(rows('thermal/routes.csv'))==30
print(len(gaps),'spacing rows',len(pairs),'conductors, thermal and insulation board hashes matched')

for board in ['master','monitor']:
 assert ins[board][0]==json.loads(Path('em',board+'.json').read_text())['sha256']
 for label in ['ISOSPI_A_P','ISOSPI_A_N']:
  assert any(r['net']==label and r['board']==board for r in pairs)
 launch=rows('link/lengths.csv')
 netnames=('J3_IP','J3_IM') if board=='master' else ('LINK_IP','LINK_IM')
 paths=[[r for r in launch if r['Board']==board and r['Net']==n] for n in netnames]
 assert all(paths) and all(r['Layer']=='F.Cu' for path in paths for r in path)
 lengths=[sum(float(r['Track_mm']) for r in path) for path in paths]
 assert abs(lengths[0]-lengths[1])<.001
 assert len(Path('em',board+'.s2p').read_text().splitlines())==21
 print(board,format(lengths[0],'.3f'),'mm matched cable pair')
assert len(rows('thermal/bridge.csv'))==280
coil=rows('thermal/coil.csv')
assert len(coil)==15 and all(float(r['mV'])<25 for r in coil)
assert max(float(r['corrected_mV']) for r in rows('thermal/coil_heat.csv'))<25
thermal=rows('thermal/locations.csv')
assert len(thermal)==4256
intact=[r for r in thermal if r['scenario'] in ('nominal','combined')]
assert max(float(r['peak_C']) for r in intact)<85
for h,mesh in [(5,.25),(5,.5),(8,.5)]:
 for label in ('nominal','combined'):
  selected=[r for r in intact if float(r['h'])==h and float(r['mesh_mm'])==mesh and r['scenario']==label]
  assert {int(r['channel']) for r in selected}==set(range(1,17))
  print(h,mesh,label,max(float(r['peak_C']) for r in selected))
runs=rows('em/sweep.csv')
assert len(runs)==12 and all(float(r['worst_return_dB'])>20 and float(r['worst_transmission_dB'])>-.1 and float(r['max_power_error'])<.003 and float(r['tail_fraction'])<.001 for r in runs)
assert len(rows('em/duration.csv'))==2 and all(float(r['max_delay_change_ps'])<1 for r in rows('em/duration.csv'))
assert all(90<float(r['ohms'])<110 for r in rows('em/process.csv'))
for name,top,bottom,value in [('master','R2','R3','1.5k'),('monitor','R107','R108','1k5')]:
 parts={r['Reference']:r for r in rows(fab/name/(name+'_bom.csv'))}
 for ref,val,mpn in [(top,value,'RC0603FR-071K5L'),(bottom,'634','RC0603FR-07634RL')]:
  assert (parts[ref]['Value'],parts[ref]['MPN'])==(val,mpn)
  assert [r['Value'] for r in rows('link/frontends.csv') if r['Board']==name and r['Reference']==ref]==[val,val]
links=rows('link/results.csv')
assert len(links)==121 and all(r['width_screen']=='inside' and (float(r['top_ohm']),float(r['bottom_ohm']))==(1500,634) for r in links)
stress=[max(float(r['peak_C']) for r in intact if r['scenario']=='combined' and float(r['h'])==5 and float(r['mesh_mm'])==mesh) for mesh in (.5,.25)]
assert 85-max(stress)>abs(stress[1]-stress[0])
assert len(rows('link/timing.csv'))==4
for r in rows('link/timing.csv'):
 if float(r['Clock_kHz'])==500:
  assert r['Screen']=='within' and min(float(v) for k,v in r.items() if k.endswith('_margin_ns'))>0
assert len(Path('firmware/timing.txt').read_text().splitlines())==3
for length in [2,10]:
 pulses=[r for r in rows('em/coupled.csv') if float(r['cable_m'])==length]
 bursts=[r for r in rows('em/patterns.csv') if float(r['cable_m'])==length]
 assert len(pulses)==54 and len(bursts)==12
 assert {(r['direction'],int(r['z']),int(r['bit_period_ns'])) for r in bursts}=={(d,z,p) for d in ['forward','reverse'] for z in [95,100,105] for p in [1000,2000]}
 assert min(float(r['minimum_ns']) for r in bursts)>=35
 print(length,'m minimum burst width ns',min(float(r['minimum_ns']) for r in bursts))
assert all(r['Cases']==r['Inside_width_screen'] for r in rows('link/envelope.csv') if float(r['Cable_m'])<=10)
assert len(rows('em/coupled.csv'))==108 and all(r['verdict']=='inside' for r in rows('em/coupled.csv'))
assert len(rows('em/patterns.csv'))==24 and all(r['pass']=='True' for r in rows('em/patterns.csv'))
assert len(rows('link/can.csv'))==48 and all(r['inside']=='True' for r in rows('link/can.csv'))
print('coil drop, cooling, EM, isoSPI and CAN screens passed')
decays=rows('em/convergence.csv')
assert len(decays)==14
with zipfile.ZipFile('em/solver_evidence.zip') as evidence:
 assert evidence.testzip() is None
 for r in decays:
  cap=int(r['step_cap'])
  target=55 if cap==48000 else 50
  assert int(r['actual_steps'])<cap and float(r['decay_dB'])>=target and float(r['max_port_tail'])<.001
  stem='_'.join(r[k] for k in ['board','mesh_mm','drive','Dk'])
  log=evidence.read(stem+'_'+r['air_mm']+'_'+str(cap)+'.txt')
  assert ('Time for '+r['actual_steps']+' iterations').encode() in log
  tag=('long_' if target==55 else 'launch_')+stem+'_'+str(float(r['air_mm']))
  assert hashlib.sha256(Path('em',tag+'.csv').read_text().encode()).hexdigest()==r['csv_lf_sha256']
for name in ['master','monitor']:
 selected=[r for r in decays if r['board']==name]
 assert len(selected)==7 and sum(int(r['target_decay_dB'])==55 for r in selected)==1
 assert {r['drive'] for r in selected}=={'1','2'}
print('14 field solves reached energy limits before their caps')
assert len(rows('em/cable.csv'))==60 and max(abs(float(r['error_dB'])) for r in rows('em/cable.csv'))<.02
for study in ['turnaround','wide']:
 data=rows('em/'+study+'.csv')
 assert len(data)==36
 widths=['outgoing_first_ns','outgoing_second_ns','return_first_ns','return_second_ns']
 for r in data:
  assert 0<float(r['inversion_ns'])<=70 and max(float(r[k]) for k in ['idle_A_V','idle_B_V'])<.05
  assert min(float(r[k]) for k in widths)>=35
 for a,b in zip(data[::2],data[1::2]):
  assert all(a[k]==b[k] for k in ('length_m','z_ohm','offset_ns')) and float(a['step_ns'])==2*float(b['step_ns'])
  assert max(abs(float(a[k])-float(b[k])) for k in widths)<.01
 print(study,'minimum two-way width ns',min(float(r[k]) for r in data for k in widths))

from itertools import product
contacts=['Q101A','Q101B','R102','R104']+['R'+str(i)+side for i in range(31,35) for side in 'AB']
for prefix in ('lost ','stress lost '):
 trials=[r for r in thermal if r['scenario'].startswith(prefix)]
 assert len(trials)==1344 and max(float(r['peak_C']) for r in trials)<85
 for grid in [.25,.5]:
  weak=[r for r in trials if float(r['h'])==5 and float(r['mesh_mm'])==grid]
  assert {(int(r['channel']),r['scenario'][len(prefix):]) for r in weak}==set(product(range(1,17),contacts))
  print(prefix,grid,max(float(r['peak_C']) for r in weak))
assert all(r['inside']=='True' for r in rows('mechanical/contact_fit.csv') if float(r['offset_each_axis_mm'])<=.1)
assert 'range 1000 kHz nominal, 18 frame' in Path('firmware/timing.txt').read_text()
clock=rows('link/timing.csv')
assert {(int(r['Cable_m']),int(r['Clock_kHz'])) for r in clock}==set(product([2,10],[500,1000]))
for row in clock:
 assert row['Screen']=='within' and float(row['Period_floor_margin_ns'])>=0
 assert min(float(row[k]) for k in ['ADI_cable_margin_ns','Return_budget_margin_ns','MISO_halfcycle_margin_ns'])>0
assert any(r['Screen']=='derate' and float(r['SCK_kHz'])>1000 for r in rows('link/clock_guard.csv'))
assert len(rows('link/miso.csv'))==3 and all(float(r['Halfcycle_reserve_1MHz_ns'])>0 for r in rows('link/miso.csv'))
duplex=rows('em/duplex.csv')
assert len(duplex)==24 and all(r['pass']=='True' and float(r['minimum_ns'])>=35 and float(r['max_idle_V'])<.05 for r in duplex)
assert {(int(r['length_m']),int(r['z_ohm']),int(r['clock_kHz']),r['model']) for r in duplex}==set(product([2,10],[95,100,105],[500,1000],['constant','broadband']))
assert len(rows('em/coupled_wide.csv'))==108 and all(r['verdict']=='inside' for r in rows('em/coupled_wide.csv'))
assert len(rows('em/patterns_wide.csv'))==24 and all(r['pass']=='True' for r in rows('em/patterns_wide.csv'))
print('single contact losses and nominal 1 MHz cable checks passed')

returns=rows('control/return_time.csv')
assert len(returns)==12 and min(float(r['reserve_ns']) for r in returns)>0
