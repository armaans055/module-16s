import csv
import json
from decimal import Decimal

def populate(add,b,parts,nets,p,root):
    table={}
    bom=[]
    res='Resistor_SMD:R_0603_1608Metric'
    large='Resistor_SMD:R_2010_5025Metric'
    cap='Capacitor_SMD:C_0603_1608Metric'
    jst='Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'
    tp='TestPoint:TestPoint_Pad_D1.0mm'
    def place(ref,val,fp,x,y,names,labels,mpn,rating,price,source,angle=0):
        assert len(names)==len(labels)
        assert ref not in table
        sx=50+75*(len(table)%7)
        sy=50+48*(len(table)//7)
        if fp.startswith('Module16:'):
            key=fp.split(':')[1]
            f=p.FootprintLoad(str(root/'Module16.pretty'),key)
            f.SetFPID(p.LIB_ID('Module16',key))
            f.SetReference(ref)
            f.SetValue(val)
            f.Reference().SetVisible(False)
            f.Value().SetVisible(False)
            f.SetPosition(p.VECTOR2I_MM(x,y))
            b.Add(f)
            for pad in f.Pads():
                name=names[int(pad.GetNumber())-1]
                if name:
                    if name not in nets:
                        nets[name]=p.NETINFO_ITEM(b,name)
                        b.Add(nets[name])
                    pad.SetNet(nets[name])
            parts.append([ref,val,names,sx,sy])
        else:
            f=add(ref,val,fp,x,y,names,sx,sy)
        if angle:
            f.SetOrientationDegrees(angle)
        table[ref]=dict(group=group,pins=labels,mpn=mpn,rating=rating,intent=val)
        url='https://www.digikey.com/en/products/detail/'+source if source else ''
        bom.append([ref,mpn,val,fp,rating,1,price,url])
    def r(n,value,x,y,a,z,angle=0):
        code,id={'100':('100R','726888'),'1M':('1M','729791'),'10k':('10K','726880'),'1k5':('1K5','729811'),'634':('634R','727341')}[value]
        mpn='RC0603FR-07'+code+'L'
        place('R'+str(n),value,res,x,y,[a,z],['1','2'],mpn,'1% 0.1 W','0.10','yageo/'+mpn+'/'+id,angle)
    def c(n,value,x,y,net):
        mpn,v,price,url={
          '100n HV':('CL10E104KC8VPNC','100 V X8L','0.14','samsung-electro-mechanics/CL10E104KC8VPNC/20498486'),
          '1u':('C0603C105K4RACTU','16 V X7R','0.40','kemet/C0603C105K4RACTU/2199788'),
          '10n':('C0603C103K5RACTU','50 V X7R','0.20','kemet/C0603C103K5RACTU/411090'),
          '100n':('C0603C104K5RACTU','50 V X7R','0.13','kemet/C0603C104K5RACTU/1465623')}[value]
        place('C'+str(n),value,cap,x,y,[net,'B0'],['1','2'],mpn,v,price,url)
    def connector(n,val,x,y,a,z):
        place('J'+str(n),val,jst,x,y,[a,z],['IP','IM'] if n==101 else ['NTC','RETURN'],'B2B-XH-A','2.50 mm XH','0.10','jst-sales-america-inc/B2B-XH-A/1651045',180 if n==101 else 0)
    group='Monitor supply'
    r(101,'100',69,122,'B16','VPLUS_FILTERED')
    c(101,'100n HV',69,125,'VPLUS_FILTERED')
    taps=['B16','PASS_DROP_A','PASS_DROP_B','PASS_DROP_C','PASS_COLLECTOR']
    for i in range(4):
        place('R'+str(102+i),'220',large,111,122.5+3.65*i,taps[i:i+2],['1','2'],'RC2010FK-07220RL','1% 0.75 W','0.35','yageo/RC2010FK-07220RL/5921157')
    place('Q101','FZT653','Package_TO_SOT_SMD:SOT-223-3_TabPin2',101,128,['DRIVE','PASS_COLLECTOR','VREG'],['B','C','E'],'FZT653TA','100 V NPN','1.34','diodes-incorporated/FZT653TA/92830')
    c(102,'100n HV',101,134,'PASS_COLLECTOR')
    c(103,'1u',91.8,132,'VREG')
    c(104,'1u',91.8,126,'VREF1')
    c(105,'1u',91.8,129,'VREF2')
    group='Monitor diagnostics'
    r(106,'1M',91.8,123,'VREG','WDT')
    for i,(name,x,y) in enumerate([('B0',91.5,136),('VREG',95,136),('WDT',95,123),('VREF2',95,129),('DRIVE',95,133)]):
        place('TP'+str(101+i),name,tp,x,y,[name],['PROBE'],'PCB','1 mm copper pad','0','')
    group='Monitor isoSPI'
    r(107,'1k5',78,120,'IBIAS','ICMP')
    r(108,'634',82,120,'ICMP','B0')
    r(109,'100',30,114,'IPB','IMB',90)
    r(110,'100',30,122,'IPA','IMA',90)
    place('TR101','SM91502ALA-E','Module16:SM91502AL',20,122,['IPA','ISOSPI_CT','IMA','LINK_IM','','LINK_IP'],['IP','CT','IM','CABLE_M','NC_CT','CABLE_P'],'SM91502ALA-E','1:1 CT with choke','2.35','bourns-inc/SM91502ALA-E/15211516',90)
    c(106,'10n',27.5,122,'ISOSPI_CT')
    connector(101,'isoSPI A',8.5,123,'LINK_IP','LINK_IM')
    place('D101','CDSOD323-T05LC','Diode_SMD:D_SOD-323',12.8,122,['LINK_IP','LINK_IM'],['P','M'],'CDSOD323-T05LC','5 V bidirectional','1.29','bourns-inc/CDSOD323-T05LC/3742080',-90)
    group='Monitor sensing'
    for i in range(8):
        net='GPIO'+str(i+1)
        x=168+7.8*(i%4)
        y=107.6 if i<4 else 119
        r(111+i,'10k',x,y,'VREF2',net)
        c(107+i,'100n',x,y+2.5,net)
        if i<4:
            place('RT'+str(101+i),'10k NTC',res,x,y+5,[net,'B0'],['1','2'],'NCP18XH103F03RB','3380 K 1%','0.50','murata-electronics/NCP18XH103F03RB/1644665')
        else:
            place('D'+str(98+i),'ESD 5V','Diode_SMD:D_SOD-323',168+8.5*(i-4),123.2,[net,'B0'],['A','B'],'PESD5V0S1BA,115','5 V bidirectional','0.20','')
            connector(98+i,'Remote NTC '+str(i-3),168+8.5*(i-4),127.5,net,'B0')
    r(119,'10k',168,134,'VREG','GPIO9')
    r(120,'10k',173,134,'GPIO9','B0')
    c(115,'100n',178,134,'GPIO9')
    (root/'support_pins.json').write_text(json.dumps(table,indent=2)+'\n')
    with (root/'support-bom.csv').open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['Ref','MPN','Value','Footprint','Rating','Qty','Budget USD','Source'])
        writer.writerows(bom)
        writer.writerow(['Support total','','','','',len(bom),sum(Decimal(row[6]) for row in bom),''])

