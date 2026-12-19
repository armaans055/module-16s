import re
def build(b,p,nets,parts,pt):
 def line(n,w,*coords,layer=p.F_Cu):
  for a,c in zip(coords,coords[1:]):
   t=p.PCB_TRACK(b)
   t.SetLayer(layer)
   t.SetStart(pt(x+a[0],y+a[1]))
   t.SetEnd(pt(x+c[0],y+c[1]))
   t.SetWidth(p.FromMM(w))
   t.SetNet(nets[n])
   b.Add(t)
 def via(n,a,c):
  v=p.PCB_VIA(b)
  v.SetPosition(pt(x+a,y+c))
  v.SetWidth(p.FromMM(.65))
  v.SetDrill(p.FromMM(.3))
  v.SetNet(nets[n])
  b.Add(v)
 for i in range(1,17):
  x=25+50*((i-1)%4)
  y=15+26*((i-1)//4)
  lo,hi=f'CELL{i}_PWR_N',f'CELL{i}_PWR_P'
  cl,sw=f'CL{i}',f'SW{i}'
  line(lo,1.1,(-19.8,-2.1),(-14,-2.1),(-13.35,-1.45),(-12.375,-1.45),(-11.2,-1.45),(-9.5,-.65))
  line(lo,.23,(-12.375,.975),(-10.4,.975))
  line(lo,1.15,(-9.5,0),(-9.5,3),(-10.375,3.875),(-10.375,5.3))
  line(hi,1.2,(-6.625,1.625),(-6.625,4.5),(-7.425,5.3))
  line(hi,1.25,(-19.8,1.86),(-21.6,3.66),(-21.6,7.25),(-19.65,9.2),(-11.325,9.2),(-7.425,5.3))
  line(lo,.55,(-17.6,7.25),(-15.8,4.2),(-14.375,4.2))
  line('OUT'+str(i),.2,(-12.375,2.275),(-12.375,3.75),(-12.825,4.2))
  line('S'+str(i),.18,(-12.375,1.625),(-13.9,1.625),(-14.55,2.15))
  line(sw,.65,(-6.625,-1.625),(-6.625,-2.55),(-7.275,-3.2),(-10.65,-3.2),(-12.45,-5))
  line(cl,.55,(-8.45,-5),(-8.45,-6.5),(-6.962,-7.962),(-6.962,-9),(-6.962,-10.5),(-5.662,-11.8),(-4.775,-11.8))
  line(hi,.55,(-1.038,-9),(-1.038,-10.5),(-2.338,-11.8),(-3.225,-11.8))
  line(hi,.55,(-1.038,-9),(-1.038,-1),(-3.24,1.25))
  line('SEC'+str(i),.8,(8.44,-3.75),(14,-3.75))
  line('B16',.75,(18,-4),(18.05,1),(18.05,6),(18.05,8.65))
  line('B0',.75,(8.44,3.75),(11.2,3.75),(13.95,1),(13.95,6),(13.95,8.65))
  via('B16',18.05,8.65)
  via('B0',13.95,8.65)
  for u in [-10.1,-8.9]:
   for v in [-.65,.65]:via(lo,u,v)
  via(lo,-14.9,3.25)
  line(lo,.5,(-14.375,4.2),(-14.9,3.25))
  line(lo,1,(-14.9,3.25),(-12.3,.65),(-8.9,.65),layer=p.B_Cu)
  line(lo,1,(-10.1,-.65),(-8.9,-.65),(-8.9,.65),layer=p.B_Cu)
  line(hi,.2,(-12.375,.325),(-15.5,.325),(-17,1.825),(-19.8,1.86))
 for layer,name in [(p.In1_Cu,'B0'),(p.In2_Cu,'B16')]:
  z=p.ZONE(b)
  z.SetLayer(layer)
  z.SetNet(nets[name])
  z.SetPadConnection(p.ZONE_CONNECTION_FULL)
  z.SetLocalClearance(p.FromMM(.35))
  z.SetMinThickness(p.FromMM(.22))
  poly=p.SHAPE_LINE_CHAIN()
  for ax,ay in [(.5,.5),(199.5,.5),(199.5,139.5),(22,139.5),(22,105),(.5,105)]:
   poly.Append(pt(ax,ay))
  poly.SetClosed(True)
  z.AddPolygon(poly)
  b.Add(z)
 def rename(n):
  table={'B0':'GND_STACK','B16':'VBAT_STACK','VREG':'+5V_AFE','IPA':'ISOSPI_A_P','IMA':'ISOSPI_A_N','IPB':'ISOSPI_B_P','IMB':'ISOSPI_B_N'}
  m=re.fullmatch(r'(CL|OUT|SEC|SW|K|F|S)(\d+)',n)
  if not m:return table.get(n,n)
  suffix={'F':'SENSE','K':'KELVIN','S':'BAL_EN_N','CL':'CLAMP','SW':'SW','SEC':'SEC','OUT':'TEMP'}
  return 'CELL'+m[2]+'_'+suffix[m[1]]
 for name,obj in nets.items():obj.SetNetname(rename(name))
 for row in parts:row[2]=[rename(n) for n in row[2]]



