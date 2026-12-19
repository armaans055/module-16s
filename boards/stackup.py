from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
c=Canvas('stackup.pdf',pagesize=A4)
def label(x,y,v,size=10,b=False,color='#153247'):
    c.setFillColor(HexColor(color))
    c.setFont('Helvetica-Bold' if b else 'Helvetica',size)
    c.drawString(x,y,v)
label(42,783,'16S    /    BOARD ENGINEERING                                     B     19 DEC 2026',11,True)
label(42,731,'Four-layer construction',27,True)
label(42,703,'Monitor  200 x 140 mm      /      Master  120 x 90 mm      /      ENIG      /      Nominal  1.6 mm')
label(42,656,'SECTION',10,True)
label(218,656,'LAYER',10,True)
label(364,656,'MATERIAL',10,True)
label(489,656,'mm',10,True)
y=631
for i,(name,desc,t,h) in enumerate([
('Top mask','Solder resist','.010',25),('F.Cu','Copper','.035',30),('Prepreg','7628','.2104',42),('In1.Cu','Copper','.0152',26),('Core','FR-4','1.065',100),('In2.Cu','Copper','.0152',26),('Prepreg','7628','.2104',42),('B.Cu','Copper','.035',30),('Bottom mask','Solder resist','.010',25)]):
    c.setFillColor(HexColor('#287967' if i in [0,8] else '#bc662b' if i%2 else '#dce8ec'))
    c.rect(42,y-h,143,h-1,fill=1,stroke=0)
    for x,s in [(218,name),(364,desc),(489,t)]:
        label(x,y-h/2-4,s,11,i%2==1)
    y-=h
label(42,255,'Schematic section. Dimensions govern. Copper and mask are exaggerated for clarity.',9)
label(42,212,'Fabrication review',16,True)
for i,s in enumerate([
'Reference construction JLC04161H-7628. Confirm pressed thickness and finished copper.',
'Minimum track and gap 0.15 mm. Standard via 0.60 mm land with 0.30 mm hole.',
'Filled and capped vias required where pads overlap holes. Confirm process with supplier.',
'Check drill registration, transformer land patterns, stencil apertures and connector orientation.',
'Pair geometry varies along routes. A controlled impedance tolerance has not been qualified.',
'Engineering review only. Withhold fabrication until electrical and process review is complete.']):
    label(42,183-i*20,s,10,i==5)
c.save()
