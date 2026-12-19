import pcbnew as p
from pathlib import Path
import csv

root=Path(__file__).resolve().parent
def audit(name,expected):
    board=p.LoadBoard(str(root.parent/'boards'/(name+'.kicad_pcb')))
    found={}
    for ref,checks in expected.items():
        f=board.FindFootprintByReference(ref)
        for i,net in checks.items():
            pad=f.FindPadByNumber(str(i))
            actual=pad.GetNetname()
            assert actual==net,(name,ref,i,net,actual)
            found[ref,i]=actual
    return board,found

def pair(x,y):
    return {1:x,2:y}

if __name__=='__main__':
    m,n='ISOSPI_A_P','ISOSPI_A_N'
    tables={
        'master':{
            'U3':{1:'GND_MCU',6:'+3V3_MCU',7:'GND_MCU',8:'GND_MCU',9:'+5V_MCU',10:n,11:m,12:'+5V_MCU',13:'GND_MCU',14:'GND_MCU',15:'ICMP',16:'IBIAS'},
            'R2':pair('IBIAS','ICMP'),'R3':pair('ICMP','GND_MCU'),'R4':pair(m,n),
            'T1':{1:m,2:'CT_LOCAL',3:n,4:'J3_IM',6:'J3_IP'},'C18':pair('CT_LOCAL','GND_MCU'),
            'J3':pair('J3_IP','J3_IM'),'D4':pair('J3_IP','J3_IM')},
        'monitor':{
            'U17':{55:'+5V_AFE',57:'IBIAS',58:'ICMP',61:n,62:m},
            'R107':pair('IBIAS','ICMP'),'R108':pair('ICMP','GND_STACK'),'R110':pair(m,n),
            'TR101':{1:m,2:'ISOSPI_CT',3:n,4:'LINK_IM',6:'LINK_IP'},'C106':pair('ISOSPI_CT','GND_STACK'),
            'J101':pair('LINK_IP','LINK_IM'),'D101':pair('LINK_IP','LINK_IM')}
        }
    with (root/'frontends.csv').open('w',newline='') as pins,(root/'lengths.csv').open('w',newline='') as paths:
        writer=csv.writer(pins)
        rows=csv.writer(paths)
        writer.writerow(['Board','Reference','Value','Pin','Net'])
        rows.writerow(['Board','Net','Width_mm','Track_mm','Layer'])
        for name,expected in tables.items():
            board,found=audit(name,expected)
            for (ref,i),net in found.items():
                writer.writerow([name,ref,board.FindFootprintByReference(ref).GetValue(),i,net])
            for item in board.GetTracks():
                if item.GetNetname() in [m,n,'LINK_IP','LINK_IM','J3_IP','J3_IM']:
                    via=isinstance(item,p.PCB_VIA)
                    rows.writerow([name,item.GetNetname(),'via' if via else item.GetWidth()/1e6,round(item.GetLength()/1e6,6),'through' if via else board.GetLayerName(item.GetLayer())])
