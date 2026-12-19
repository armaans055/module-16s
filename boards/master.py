import json
import csv
import os
import subprocess
from pathlib import Path
import pcbnew as p

b=p.BOARD()
b.SetCopperLayerCount(4)
lib=Path(os.environ["KICAD10_FOOTPRINT_DIR"])
def pt(x,y):
    return p.VECTOR2I(p.FromMM(x+40),p.FromMM(y+50))
for a,c in zip([(0,0),(120,0),(120,90),(0,90)],[(120,0),(120,90),(0,90),(0,0)]):
    line=p.PCB_SHAPE(b)
    line.SetStart(pt(*a))
    line.SetEnd(pt(*c))
    line.SetWidth(p.FromMM(.05))
    line.SetLayer(p.Edge_Cuts)
    b.Add(line)
nets={}
bom=[]
parts=[]
col=0
top=22
def part(ref,value,mpn,price,foot,x,y,pins):
    global col,top
    pins=pins.split() if isinstance(pins,str) else pins
    pins=['' if n=='-' else n for n in pins]
    prefix,key=foot.split(':')
    fp=p.FootprintLoad(str((lib if prefix!='Module16' else Path.cwd())/(prefix+'.pretty')),key)
    assert fp,foot
    fp.SetFPID(p.LIB_ID(prefix,key))
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pt(x,y))
    fp.Value().SetVisible(False)
    fp.Reference().SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)))
    fp.Reference().SetTextThickness(p.FromMM(.14))
    b.Add(fp)
    for pad in fp.Pads():
        if pins and pad.GetNumber():
            net=pins[int(pad.GetNumber())-1]
            if net:
                if net not in nets:
                    nets[net]=p.NETINFO_ITEM(b,net)
                    b.Add(nets[net])
                pad.SetNet(nets[net])
    if not pins or ref.startswith('TP'):
        fp.SetExcludedFromBOM(True)
        fp.Reference().SetVisible(ref.startswith('TP'))
    height=4*((len(pins)+1)//2)+18
    if top+height>376:
        col+=1
        top=22
    parts.append([ref,value,pins,65+col*111,top+height/2])
    top+=height
    bom.append([ref,value,mpn,price,foot])

m=['-']*64
for i,n in {1:'3V3',7:'NRST',8:'NEG_CMD',9:'PRE_CMD',10:'POS_CMD',11:'HVIL_RET',12:'ADC_P',13:'ADC_N',14:'BUS_ADC',17:'PACK_ADC',30:'NEG_FB',33:'PRE_FB',34:'POS_FB',15:'GND',16:'3V3',18:'CS',19:'SCK',20:'MISO',21:'MOSI',27:'GND',28:'3V3',29:'3V3',31:'GND',32:'3V3',45:'CAN_RX',46:'CAN_TX',47:'GND',48:'3V3',49:'SWDIO',50:'SWCLK',61:'BOOT',63:'GND',64:'3V3'}.items():
    m[i-1]=n
for i,(x,y) in enumerate([(5,5),(115,5),(5,85),(115,85)],1):
    part('H'+str(i),'M3','',0,'MountingHole:MountingHole_3.2mm_M3',x,y,[])
for i,(mpn,price,foot,x,y,pins) in enumerate([
('STM32G474RET6',10,'Package_QFP:LQFP-64_10x10mm_P0.5mm',57,42,m),
('TCAN1042HGVDRQ1',2.8,'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',94,20,'CAN_TX GND 5V CAN_RX 3V3 CAN_L CAN_H GND'),
('LTC6820IMS#PBF',9,'Package_SO:MSOP-16_3x4.039mm_P0.5mm',26,20,'GND MOSI MISO SCK CS 3V3 GND GND 5V IM IP 3V3 GND GND ICMP IBIAS'),
('AMC1300BDWVR',7.5,'Package_SO:SOIC-8_7.5x5.85mm_P1.27mm',25,60,'ISO5 IN_P IN_N ISO_RET GND ADC_N ADC_P 3V3'),
('ULN2003ADR',.8,'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm',91,64,'NEG_CMD PRE_CMD POS_CMD GND GND GND GND GND COIL12 - - - - POS_LO PRE_LO NEG_LO')],1):
    part('U'+str(i),mpn,mpn,price,foot,x,y,pins)
for i,(x,y,pins) in enumerate([(40,6,'GND 3V3 5V VIN12'),(112,16,'CAN_H CAN_L GND'),(13,5,'J3_IP J3_IM'),(6,55,'ISO5 SHUNT_P SHUNT_N ISO_RET'),(111,58,'COIL12 NEG_LO PRE_LO POS_LO'),(69,75,'HVIL_OUT HVIL_RET'),(76,6,'3V3 SWDIO SWCLK NRST GND'),(40,68,'BUS_IN PACK_IN GND'),(100,37,'3V3 NEG_AUX PRE_AUX POS_AUX')],1):
    n=len(pins.split())
    part(f'J{i}',f'1x{n}','TSW-10'+str(n)+'-07-G-S',.65,f'Connector_PinHeader_2.54mm:PinHeader_1x0{n}_P2.54mm_Vertical',x,y,pins)
for i,(x,y,value,pins) in enumerate([(103,21,'120','CAN_H CAN_L'),(26,13,'1.5k','IBIAS ICMP'),(32,13,'634','ICMP GND'),(15,25,'100','IP IM'),(37,22,'4.7k','MISO 3V3'),(35,17,'10k','CS 3V3'),(12,55,'10','SHUNT_P IN_P'),(12,64,'10','SHUNT_N IN_N'),(47,29,'10k','BOOT GND'),(62,72,'1k','3V3 HVIL_OUT'),(61,79,'10k','HVIL_RET GND'),(78,58,'10k','NEG_CMD GND'),(78,64,'10k','POS_CMD GND'),(78,70,'10k','PRE_CMD GND'),
(46,68,'1k','BUS_IN BUS_ADC'),(46,74,'1k','PACK_IN PACK_ADC'),
(93,37,'1k','NEG_AUX NEG_FB'),(93,43,'1k','PRE_AUX PRE_FB'),(93,49,'1k','POS_AUX POS_FB'),
(85,37,'10k','NEG_FB GND'),(85,43,'10k','PRE_FB GND'),(85,49,'10k','POS_FB GND')],1):
    part(f'R{i}',value,'RC0603FR-07'+value.replace('k','K').replace('1.5K','1K5').replace('4.7K','4K7')+('L' if 'k' in value else 'RL'),.03,'Resistor_SMD:R_0603_1608Metric',x,y,pins)
for i,(x,y,pins) in enumerate([(48,49,'3V3 GND'),(63,52,'3V3 GND'),(66,36,'3V3 GND'),(51,32,'3V3 GND'),(56,52,'3V3 GND'),(59,32,'3V3 GND'),(87,23,'5V GND'),(100,26,'3V3 GND'),(20,25,'3V3 GND'),(32,25,'5V GND'),(17,55,'ISO5 ISO_RET'),(33,55,'3V3 GND'),(16,60,'IN_P IN_N'),(42,39,'NRST GND'),(44,13,'3V3 GND'),(52,68,'BUS_ADC GND'),(52,74,'PACK_ADC GND'),(12,30,'CT_LOCAL GND')],1):
    value,mpn={18:('10n','GRM188R71H103KA01D'),16:('1n','GRM1885C1H102JA01D'),17:('1n','GRM1885C1H102JA01D'),13:('1n','GRM1885C1H102JA01D'),15:('4.7u','GRM188R61A475KE15D')}.get(i,('100n','GRM188R71C104KA01D'))
    part(f'C{i}',value,mpn,.08,'Capacitor_SMD:C_0603_1608Metric',x,y,pins)
part('T1','SM91502ALA-E','SM91502ALA-E',5.2,'Module16:SM91502AL',15,16,'IP CT_LOCAL IM J3_IM - J3_IP')
part('F1','1A','0467001.NR',.52,'Fuse:Fuse_1206_3216Metric',48,18,'VIN12 FUSED12')
part('D1','SS34','SS34-13-F',.35,'Diode_SMD:D_SMB',57,17,'COIL12 FUSED12')
part('D2','SMBJ15A','SMBJ15A-13-F',.41,'Diode_SMD:D_SMB',68,17,'COIL12 GND')
part('D3','PESD1CAN','PESD1CAN,215',.51,'Package_TO_SOT_SMD:SOT-23',106,15,'CAN_H CAN_L GND')
esd=[(18,6,'J3_IP J3_IM','isoSPI'),(35,5,'3V3 GND','Power'),(35,10,'5V GND','Power'),(63,75,'HVIL_RET GND','Interlock and feedback'),(39,77,'BUS_IN GND','Voltage sense'),(39,82,'PACK_IN GND','Voltage sense'),(10,72,'SHUNT_P SHUNT_N','Current sense'),(11,48,'ISO5 ISO_RET','Current sense'),(82,8,'SWDIO GND','Control'),(82,14,'SWCLK GND','Control'),(82,20,'NRST GND','Control'),(106,38,'NEG_AUX GND','Interlock and feedback'),(106,44,'PRE_AUX GND','Interlock and feedback'),(106,50,'POS_AUX GND','Interlock and feedback'),(70,69,'HVIL_OUT GND','Interlock and feedback')]
for i,(x,y,pins,group) in enumerate(esd,4):
    part('D'+str(i),'ESD 5V','CDSOD323-T05LC' if i==4 else 'PESD5V0S1BA,115',1.29 if i==4 else .2,'Diode_SMD:D_SOD-323',x,y,pins)
part('R23','1k','RC0603FR-071KL',.03,'Resistor_SMD:R_0603_1608Metric',47,6,'3V3 PWR_LED')
part('D19','Green','LTST-C190KGKT',.12,'LED_SMD:LED_0603_1608Metric',47,11,'GND PWR_LED')
for i,(x,y) in enumerate([(3,13),(116,31),(14,86)],1):
    part('FID'+str(i),'Fiducial','',0,'Fiducial:Fiducial_1mm_Mask2mm',x,y,[])
for i,(x,y,net) in enumerate([(56,7,'GND'),(62,7,'3V3'),(68,7,'5V'),(77,22,'COIL12'),(40,54,'ADC_P'),(40,60,'ADC_N')],1):
    part('TP'+str(i),net,'',0,'TestPoint:TestPoint_Pad_D1.0mm',x,y,[net])
for x,y,msg in [(55,84,'M16   /   CONTROL   /   B  2026-12-19'),(58,61,'ENGINEERING SAMPLE'),(21,34,'ISOSPI'),(20,74,'ISOLATED SHUNT'),(94,31,'CAN FD'),(94,77,'COILS'),(79,80,'HVIL'),(51,8,'POWER'),(87,8,'SWD')]:
    label=p.PCB_TEXT(b)
    label.SetLayer(p.F_SilkS)
    label.SetText(msg)
    label.SetTextSize(p.VECTOR2I(p.FromMM(1.1),p.FromMM(1.1)))
    label.SetTextThickness(p.FromMM(.18))
    label.SetPosition(pt(x,y))
    b.Add(label)

Path('master.json').write_text(json.dumps(parts,indent=2))
with open('master_bom.csv','w',newline='') as f:
    csv.writer(f).writerows([['ref','value','mpn','assumed_usd','footprint']]+bom)
print(len(parts),col,sum(row[3] for row in bom))
cache=Path(os.environ['MASTER_WORK'])
ids={v:i+1 for i,v in enumerate(nets)}
names={v:k for k,v in ids.items()}
with (cache/'master_pads.txt').open('w') as f:
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            x,y=pad.GetPosition()
            a,c=pad.GetSize()
            name=pad.GetNetname()
            print(ids.get(name,-1),name or 'NC',round(p.ToMM(x)-40,5),round(p.ToMM(y)-50,5),p.ToMM(a)/2,p.ToMM(c)/2,int(pad.GetDrillSize().x>0),fp.GetReference(),file=f)
subprocess.run([os.environ['MASTER_ROUTER']],cwd=cache,check=True)
paths=[tuple(map(float,row.split())) for row in (cache/'master_paths.txt').read_text().splitlines()]
for n,l,x,y,u,v,width in paths:
    if l==-1 and names[n]!='GND' and len({layer for net,layer,a,c,d,e,w in paths if net==n and layer!=-1 and (x,y) in ((a,c),(d,e))})<2:
        continue
    if l==-1:
        track=p.PCB_VIA(b)
        track.SetPosition(pt(x/8,y/8))
        track.SetLayerPair(p.F_Cu,p.B_Cu)
        track.SetDrill(p.FromMM(.3))
        track.SetWidth(p.FromMM(.6))
    else:
        track=p.PCB_TRACK(b)
        track.SetStart(pt(x/8,y/8))
        track.SetEnd(pt(u/8,v/8))
        track.SetWidth(p.FromMM(width))
        track.SetLayer([p.F_Cu,p.B_Cu,p.In2_Cu][int(l)])
    track.SetNet(nets[names[int(n)]])
    b.Add(track)
ground=p.ZONE(b)
ground.SetLayer(p.In1_Cu)
ground.SetNet(nets['GND'])
ground.SetLocalClearance(p.FromMM(.25))
ground.SetPadConnection(p.ZONE_CONNECTION_FULL)
outline=p.SHAPE_LINE_CHAIN()
for x,y in [(1,20),(24,20),(24,1),(119,1),(119,89),(29,89),(29,39),(1,39)]:
    outline.Append(pt(x,y))
outline.SetClosed(True)
ground.AddPolygon(outline)
b.Add(ground)
power=p.ZONE(b)
power.SetLocalClearance(p.FromMM(.25))
power.SetPadConnection(p.ZONE_CONNECTION_FULL)
power.AddPolygon(outline)
power.SetNet(nets['3V3'])
power.SetLayer(p.In2_Cu)
b.Add(power)
mapping={'GND':'GND_MCU','3V3':'+3V3_MCU','5V':'+5V_MCU','ISO5':'+5V_ISO','ISO_RET':'GND_ISO','PRE_CMD':'PRECHARGE_EN','NEG_CMD':'CONTACTOR_NEG_EN','POS_CMD':'CONTACTOR_POS_EN','IP':'ISOSPI_A_P','IM':'ISOSPI_A_N','COIL12':'+12V_COIL','VIN12':'+12V_IN'}
for n,obj in nets.items():obj.SetNetname(mapping.get(n,n))
for row in parts:row[2]=[mapping.get(n,n) for n in row[2]]
Path('master.json').write_text(json.dumps(parts,indent=2))
b.BuildConnectivity()
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard('master.kicad_pcb',b)



board_file=Path("master.kicad_pcb")
from master_stackup import apply_stackup
apply_stackup(board_file)
pin_labels={
'U1':'VBAT PC13 PC14 PC15 PF0 PF1 NRST PC0 PC1 PC2 PC3 PA0 PA1 PA2 VSS VDD PA3 PA4 PA5 PA6 PA7 PC4 PC5 PB0 PB1 PB2 VSSA VREF+ VDDA PB10 VSS VDD PB11 PB12 PB13 PB14 PB15 PC6 PC7 PC8 PC9 PA8 PA9 PA10 PA11 PA12 VSS VDD PA13 PA14 PA15 PC10 PC11 PC12 PD2 PB3 PB4 PB5 PB6 PB7 PB8 PB9 VSS VDD',
'U2':'TXD GND VCC RXD VIO CANL CANH STB',
'U3':'EN MOSI MISO SCK CS VDDS POL PHA VDD IM IP MSTR SLOW GND ICMP IBIAS',
'U4':'VDD1 VINP VINN GND1 GND2 VOUTN VOUTP VDD2',
'U5':'1B 2B 3B 4B 5B 6B 7B E COM 7C 6C 5C 4C 3C 2C 1C',
'T1':'IP CT1 IM LM CT2 LP','D1':'K A','D2':'K A','D3':'IO1 IO2 GND'
}
groups={
'Control':'U1 J7 R9 C1 C2 C3 C4 C5 C6 C14',
'CAN FD':'U2 J2 C7 C8 R1 D3',
'isoSPI':'U3 J3 T1 R2 R3 R4 R5 R6 C9 C10 C18',
'Current sense':'U4 J4 R7 R8 C11 C12 C13 TP5 TP6',
'Interlock and feedback':'J6 J9 R10 R11 R17 R18 R19 R20 R21 R22',
'Coil drivers':'U5 J5 R12 R13 R14 F1 D1 D2 TP4',
'Voltage sense':'J8 R15 R16 C16 C17',
'Power':'J1 C15 TP1 TP2 TP3'
}
ratings={'U1':'3.3 V','U2':'5 V / 3.3 V','U3':'5 V / 3.3 V','U4':'+/-250 mV','U5':'50 V outputs','T1':'1:1','D1':'40 V','D2':'15 V standoff','D3':'24 V standoff','F1':'1 A'}
for i,(_,_,_,g) in enumerate(esd,4):
    groups[g]+=' D'+str(i)
    ratings['D'+str(i)]='5 V bidirectional'
groups['Power']+=' R23 D19'
ratings['D19']='20 mA max'
pin_labels['D19']='K A'
data={}
for (ref,value,pins,_,_),(_,_,mpn,price,foot) in zip(parts,bom):
    labels=pin_labels[ref].split() if ref in pin_labels else pins if ref.startswith(('J','TP')) else [str(i+1) for i in range(len(pins))]
    assert len(labels)==len(pins)
    group=next((k for k,v in groups.items() if ref in v.split()),'Mechanical')
    rating=ratings.get(ref,'1% 0.1 W' if ref.startswith('R') else {'1n':'50 V','10n':'50 V','100n':'16 V','4.7u':'10 V'}.get(value,''))
    data[ref]=dict(group=group,pins=labels,rating=rating,mpn=mpn,exclude_from_bom=not mpn,footprint=foot)
Path('master_pins.json').write_text(json.dumps(data,indent=2))



