from pathlib import Path
import pcbnew as p
import json,sys
root=Path(__file__).resolve().parent
lib=Path(sys.argv[1]).resolve()
b=p.BOARD()
b.SetCopperLayerCount(4)
pt=lambda x,y:p.VECTOR2I_MM(x,y)
def box(x,y,w,h,layer):
 s=p.PCB_SHAPE(b)
 s.SetShape(p.SHAPE_T_RECT)
 s.SetStart(pt(x,y))
 s.SetEnd(pt(x+w,y+h))
 s.SetLayer(layer)
 s.SetWidth(p.FromMM(.15))
 b.Add(s)
box(0,0,200,140,p.Edge_Cuts)
def label(x,y,name):
 s=p.PCB_TEXT(b)
 s.SetText(name)
 s.SetPosition(pt(x,y))
 s.SetTextSize(pt(1,1))
 s.SetTextThickness(p.FromMM(.17))
 s.SetLayer(p.F_SilkS)
 b.Add(s)
nets={}
parts=[]
def add(ref,val,fp,x,y,names,sx,sy):
 folder,file=fp.split(':')
 f=p.FootprintLoad(str(lib/(folder+'.pretty')),file)
 if not f:raise ValueError(file)
 f.SetFPID(p.LIB_ID(folder,file))
 f.SetReference(ref)
 f.SetValue(val)
 f.Value().SetVisible(False)
 f.Reference().SetVisible(False)
 f.SetPosition(pt(x,y))
 b.Add(f)
 for pad in f.Pads():
  if not pad.GetNumber():continue
  n=names[int(pad.GetNumber())-1]
  if not n:continue
  if n not in nets:
   nets[n]=p.NETINFO_ITEM(b,n)
   b.Add(nets[n])
  pad.SetNet(nets[n])
 parts.append([ref,val,names,sx,sy])
 return f
def track(f,i,j,w):
 a,c=[f.FindPadByNumber(str(k)) for k in (i,j)]
 assert a.GetNetname()==c.GetNetname()
 t=p.PCB_TRACK(b)
 t.SetLayer(p.F_Cu)
 t.SetStart(a.GetPosition())
 t.SetEnd(c.GetPosition())
 t.SetNet(a.GetNet())
 t.SetWidth(p.FromMM(w))
 b.Add(t)
cap='Capacitor_SMD:C_0603_1608Metric'
res='Resistor_SMD:R_0603_1608Metric'
for i in range(1,17):
 x=25+50*((i-1)%4)
 y=15+26*((i-1)//4)
 sx=60+145*((i-1)%4)
 sy=34+92*((i-1)//4)
 lo,hi=f'CELL{i}_PWR_N',f'CELL{i}_PWR_P'
 sw,aux='SW'+str(i),'OUT'+str(i)
 label(x-15,y+11,'CELL %02d    1-  2+'%i)
 box(x-23,y-12,46,24,p.Dwgs_User)
 f=add('U'+str(i),'LT8584IFE','Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3x3mm',x-9.5,y,[lo]*4+[hi,lo,'S'+str(i),aux]+[hi]*4+[sw]*4+[lo],sx,sy)
 for j in [1,2,3,9,10,11,13,14,15]:track(f,j,j+1,.42)
 add('C'+str(i),'100u','Capacitor_SMD:C_1210_3225Metric',x-8.9,y+5.3,[hi,lo],sx-27,sy+30).SetOrientationDegrees(180)
 add('C'+str(20+i),'47n',cap,x-13.6,y+4.2,[aux,lo],sx+32,sy+30).SetOrientationDegrees(180)
 box(x-5,y-6.35,15.24,12.7,p.F_SilkS)
 label(x+2.6,y,'T%d  1:4'%i)
 f=p.FOOTPRINT(b)
 f.SetReference('T'+str(i))
 f.SetValue('NA5743-ALD')
 f.SetFPID(p.LIB_ID('Module','NA5743'))
 f.Value().SetVisible(False)
 f.Reference().SetVisible(False)
 f.SetPosition(pt(x+2.6,y))
 b.Add(f)
 tn=[hi,hi,sw,sw,'SEC'+str(i),'','','B0']
 for j,n in enumerate(tn):
  pad=p.PAD(f)
  pad.SetNumber(str(j+1))
  pad.SetAttribute(p.PAD_ATTRIB_SMD)
  pad.SetShape(p.PAD_SHAPE_RECT)
  pad.SetSize(pt(2.03,1.27))
  pad.SetLayerSet(pad.SMDMask())
  pad.SetPosition(pt(x+2.6+(-5.84 if j<4 else 5.84),y+(3.75-2.5*j if j<4 else -3.75+2.5*(j-4))))
  if n:
   if n not in nets:
    nets[n]=p.NETINFO_ITEM(b,n)
    b.Add(nets[n])
   pad.SetNet(nets[n])
  f.Add(pad)
 track(f,1,2,1.2)
 track(f,3,4,1.2)
 parts.append(['T'+str(i),'NA5743-ALD',tn,sx+59,sy-9])
 add('D'+str(i),'ES1G','Diode_SMD:D_SMA',x+16,y-4,['B16','SEC'+str(i)],sx+59,sy+10).SetOrientationDegrees(180)
 add('C'+str(40+i),'1u 250V','Capacitor_SMD:C_1812_4532Metric',x+16,y+1,['B16','B0'],sx+58,sy+30).SetOrientationDegrees(180)
 add('C'+str(300+i),'1u 250V','Capacitor_SMD:C_1812_4532Metric',x+16,y+6,['B16','B0'],0,0).SetOrientationDegrees(180)
 cl='CL'+str(i)
 add('D'+str(20+i),'ES1D','Diode_SMD:D_SMA',x-10.45,y-5,[cl,sw],sx-30,sy+48).SetOrientationDegrees(180)
 add('R'+str(30+i),'680 2W','Resistor_SMD:R_2512_6332Metric',x-4,y-9,[cl,hi],sx+15,sy+48)
 add('C'+str(80+i),'100n 100V',cap,x-4,y-11.8,[cl,hi],sx+60,sy+48)
 add('J'+str(10+i),'B2P-VH','Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical',x-19.8,y-2.1,[lo,hi],0,0).SetOrientationDegrees(-90)
 add('D'+str(40+i),'SMAJ5.0A','Diode_SMD:D_SMA',x-19.6,y+7.25,[hi,lo],0,0)
 add('TP'+str(i),'DIN','TestPoint:TestPoint_Pad_D1.0mm',x-14.55,y+2.15,['S'+str(i)],0,0)
for i in range(17):
 x=115-5*i
 add('R'+str(i+1),'100',res,x,112,['K'+str(i),'F'+str(i)],55,425+11*i)
 if i:add('C'+str(60+i),'100n',cap,x+2.5,116,['F'+str(i),'F'+str(i-1)],150,425+11*i)
 if i:add('D'+str(60+i),'PESD5V0S1BA','Diode_SMD:D_SOD-323',x+2.5,108,['K'+str(i),'K'+str(i-1)],0,0)
pins=['VPLUS_FILTERED']
for i in range(18,0,-1):pins+=['F'+str(min(i,16)),'S'+str(i) if i<=16 else '']
pins+=['F0']+['GPIO'+str(i) for i in range(1,10)]+['VREG','DRIVE','VREF2','VREF1','B0','','','VREG','WDT','IBIAS','ICMP','B0','B0','IMA','IPA','IMB','IPB','B0']
assert len(pins)==65
add('U17','LTC6813ILWE-1','Package_QFP:LQFP-64-1EP_10x10mm_P0.5mm_EP6.5x6.5mm',80,129,pins,270,512)
label(50,136,'16S MONITOR   B   2026-12-19')
for i in range(2):
 n=9-i
 add('J'+str(i+1),'XH sense','Connector_JST:JST_XH_B'+str(n)+'B-XH-A_1x0'+str(n)+'_P2.50mm_Vertical',124,112+i*11,['K'+str(j) for j in (range(8,-1,-1) if not i else range(16,8,-1))],0,0)
add('J3','STACK','Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical',155,116,['B0','B16'],0,0)
add('D80','SMBJ70A','Diode_SMD:D_SMB',157,126,['B16','B0'],0,0).SetOrientationDegrees(180)
label(157,109,'1-  2+')
for i,(x,y) in enumerate([(4,4),(196,4),(4,136),(196,136)]):
 add('H'+str(i+1),'M3','MountingHole:MountingHole_3.2mm_M3',x,y,[],0,0)
for i,(x,y) in enumerate([(9,3),(189,3),(115,136)]):
 add('FID'+str(i+1),'1mm','Fiducial:Fiducial_1mm_Mask2mm',x,y,[],0,0)
def connect(a,i,c,j,width):
 start=a.FindPadByNumber(str(i))
 end=c.FindPadByNumber(str(j))
 assert start.GetNetname()==end.GetNetname()
 t=p.PCB_TRACK(b)
 t.SetLayer(p.F_Cu)
 t.SetStart(start.GetPosition())
 t.SetEnd(end.GetPosition())
 t.SetWidth(p.FromMM(width))
 t.SetNet(start.GetNet())
 b.Add(t)
custom=root/'Module16.pretty'
custom.mkdir(exist_ok=True)
saved=set()
for f in b.GetFootprints():
 ref=f.GetReference()
 if ref.startswith('T') and ref[1:].isdigit():
  key='NA5743'
  i=int(ref[1:])
  u=b.FindFootprintByReference('U'+str(i))
  connect(u,15,f,3,.8)
  connect(u,10,f,2,.8)

 elif ref=='U17':
  key='LWE64'
  f.FindPadByNumber('65').SetSize(pt(5.74,5.74))
 elif ref.startswith('U'):
  key='FE16'
  f.FindPadByNumber('17').SetSize(pt(2.94,3.58))
 else:continue
 f.SetFPID(p.LIB_ID('Module16',key))
 if key not in saved:
  cp=p.FOOTPRINT(f)
  cp.ClearAllNets()
  cp.SetReference('REF**')
  cp.SetPosition(pt(0,0))
  p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(custom),cp)
  saved.add(key)

if Path('support.py').exists() and '--core' not in sys.argv:
 from support import populate
 populate(add,b,parts,nets,p,root)
from local import build
build(b,p,nets,parts,pt)
p.SaveBoard(str(root/'monitor.kicad_pcb'),b)
(root/'monitor.json').write_text(json.dumps(parts,indent=1))



file=root/'monitor.kicad_pcb'
file.write_text(file.read_text(encoding='utf8').replace('EP3x3mm.step','EP3.4x5mm.step'),encoding='utf8')




from master_stackup import apply_stackup
apply_stackup(file)
