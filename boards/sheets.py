from pathlib import Path
import json,uuid,sys,collections,re
import pcbnew as pcb
def uid(key):
 return str(uuid.uuid5(uuid.NAMESPACE_URL,'module16/'+key))
def font(h=1.27,extra=''):
 return f'(effects (font (size {h} {h})) {extra})'
def txt(x,y,s,h=1.7):
 return f'(text "{s}" (exclude_from_sim no) (at {x} {y} 0) {font(h,"(justify left bottom)")} (uuid {uid(str((x,y,s)))}))'
def poly(points):
 return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in points)+')(stroke (width 0.3) (type default))(fill (type none)))'
def rect(w,h):
 return f'(rectangle (start {-w} {h}) (end {w} {-h})(stroke (width 0.3)(type default))(fill (type background)))'
def field(k,v,x,y,hide=False,size=1.27):
 return f'(property "{k}" "{v}" (at {x} {y} 0) {font(size,"hide" if hide else "")})'
def doc(name,title,ident,lib,items,page):
 return f'(kicad_sch (version 20231120)(generator "eeschema")(uuid {ident})(paper "A3")(title_block (title "{title}")(date "2026-12-19")(rev "B")(company "16S    /    {name.upper()}     +     ENGINEERING REVIEW"))(lib_symbols '+''.join(lib.values())+')'+''.join(items)+f'(sheet_instances (path "/" (page "{page}"))))'
def note(g):
 return {
 'Cell monitor':'C17 and C18 follow C16. Keep S17 and S18 open. DTEN low disables extended discharge timing. Check all 16 channels for opens.',
 'Control':'R9 holds boot low. Place each bypass across its supply pins. Use the internal oscillator. Keep SWD short and hold outputs off at reset.',
 'Mechanical':'M3 holes are unplated. Keep conductive fasteners away from cell and isolated domains. Fiducials need clear mask openings.',
 'Power':'J1 requires independently regulated, current-limited rails. Green LED indicates presence of 3.3 V only. Confirm polarity before connection.',
 'Monitor supply':'R102 through R105 distribute dissipation. Check transistor junction temperature at maximum load. Keep the VREG bypass close.',
 'Monitor diagnostics':'Measure against stack return with isolated instruments. WDT is an indicator and cannot independently disconnect the battery.',
 'Remote probes':'Connector pin 1 goes to the NTC. Return through pin 2. The 5 V ESD devices do not tolerate sustained connection to a cell tap.',
 'Monitor sensing':'Use VREF2 for ratiometric sensing. Check for open and shorted probes. Remote returns connect to the floating stack domain only.',
 'Interlock and feedback':'Dry auxiliary contacts close to the local 3.3 V rail. Check for stuck inputs. A separate hardware disconnect is required.',
 'Current sense':'Route a Kelvin pair from an external shunt. Maintain the isolation gap on every layer. Do not bridge isolated and MCU returns.',
 'Voltage sense':'Only external isolated transducer outputs are allowed here. Never apply raw bus voltage. The RC networks reject high frequency pickup.',
 'Coil drivers':'Clamp common returns to the protected coil supply. The contacts, precharge resistor and independent cutoff are external.',
 'CAN FD':'Fit the 120 ohm resistor only at a bus end. Route H and L together and keep the protection close to the connector.',
 'Stack return':'Stack connector pin 1 is negative. Use a keyed, externally fused harness. Verify polarity and continuity before enabling any donor.'
 }.get(g,'Keep the winding dots as marked. Keep the switch loop compact. Fit a fuse at the cell. The active-low command references local cell negative.' if g.startswith('Converter') else 'Keep Kelvin taps separate from the converter harness. 100 ohm and 100 nF differential ladder. Modelled channel 8 corner is 6.89 kHz.' if 'Sense bank' in g else 'Route the pair together. Target 100 ohms differential. No planes or stitching across the transformer barrier. Confirm cable polarity.')
def generate(name):
 root=uid(name)
 board=pcb.LoadBoard(str(Path(name+'.kicad_pcb').resolve()))
 fp={f.GetReference():f for f in board.GetFootprints()}
 meta=json.load(open(name+'_pins.json',encoding='utf-8-sig'))
 rows=json.load(open(name+'.json',encoding='utf-8-sig'))
 groups=collections.defaultdict(list)
 for ref,v,n,_,_ in rows:
  m=meta[ref]
  group=m['group']
  if name=='monitor' and ref in ('C101','C103','C104','C105','R101','R107','R108'):group='Cell monitor'
  if group=='Monitor sensing' and (ref.startswith(('J','D')) or any(q in n for q in ['GPIO5','GPIO6','GPIO7','GPIO8'])):group='Remote probes'
  groups[group].append((ref,v,n))
 order=['Power','Control','CAN FD','isoSPI','Current sense','Voltage sense','Interlock and feedback','Coil drivers','Stack return','Monitor supply','Cell monitor','Sense bank 1','Sense bank 2','Monitor isoSPI','Monitor diagnostics','Monitor sensing']
 gs=sorted(groups,key=lambda g:order.index(g) if g in order else 99 if g=='Mechanical' else 50)
 sheets=[txt(22,27,'16S   /   '+name.upper()+'     +     FUNCTIONAL INDEX',3.5),txt(22,38,'Open a sheet for pin names, voltage domains and placement notes. Shared signals use global net names.',1.9)]
 full={}
 for page,g in enumerate(gs,2):
  short=name+'_'+re.sub('[^a-z0-9]+','_',g.lower())
  key=uid(short)
  path='/'+root+'/'+key
  x,y=22+126*((page-2)%3),55+22*((page-2)//3)
  file=short+'.kicad_sch'
  sheets.append(f'(sheet (at {x} {y})(size 111 10)(stroke (width 0.35)(type default))(fill (color 220 242 240 1))(uuid {key})(property "Sheetname" "{g}" (at {x} {y-1} 0) {font(1.8,"(justify left bottom)")} )(property "Sheetfile" "{file}" (at {x} {y+11} 0) {font(1.2,"(justify left top)")})(instances(project "{name}" (path "/{root}" (page "{page}")))))')
  items=[txt(21,24,f'{page:02}   /   '+g.upper(),3.2),txt(21,34,note(g),1.7)]
  lib={}
  def priority(row):
   r,v,n=row
   return 0 if r.startswith('J') else 1 if r.startswith('U') else 2 if r.startswith('T') and not r.startswith('TP') else 3 if r.startswith('C') else 4
  cells=sorted(groups[g],key=priority)
  pos=[48,48,48]
  for ref,val,nets in cells:
   m=meta[ref]
   labels=m['pins']
   assert len(labels)==len(nets),(ref,nets,labels)
   ident=uid(name+ref)
   footprint=fp[ref]
   link=pcb.KIID_PATH('/'+key+'/'+ident)
   footprint.SetPath(link)
   footprint.SetSheetfile(file)
   footprint.SetSheetname(g)
   land=footprint.GetFPIDAsString()
   exclude=ref.startswith(('H','FID','TP'))
   footprint.SetExcludedFromBOM(exclude)
   bom='no' if exclude else 'yes'
   prefix=re.match('[A-Z]+',ref)[0]
   small=len(nets)==2 and prefix in ('C','R','D','F','RT')
   count=(len(nets)+1)//2
   h=2.54 if small else max(4.0,2.54*count)
   w=3.81 if small else 15.24
   col=min(range(3),key=lambda c:pos[c])
   x=round((78+130*col)/1.27)*1.27
   y=round((pos[col]+h+4)/1.27)*1.27
   pos[col]=y+h+12
   assert y+h<257,(g,ref,pos)
   part=name+'_'+ref
   skey='M16:'+part
   pinstyle='(pin_numbers hide)(pin_names hide)' if small else '(pin_names(offset 0.8))'
   sym=f'(symbol "{skey}" {pinstyle} (in_bom {bom})(on_board yes)'
   inst=f'(symbol (lib_id "{skey}")(at {x} {y} 0)(unit 1)(in_bom {bom})(on_board yes)(uuid {ident})'
   rating=m.get('rating','') or ('2.54 mm THT' if prefix=='J' else '')
   if prefix in ('R','C','RT') and '_' in land:rating+=' '+land.split(':')[-1].split('_')[1] if land.split(':')[-1].split('_')[1] not in rating else ''
   for k,v,dy in [('Reference',ref,-h-2),('Value',val,h+2.3),('Rating',rating,h+5),('Footprint',land,0),('MPN',m.get('mpn',''),0)]:
    hidden=k in ('Footprint','MPN')
    if k in ('MPN','Rating'):
     footprint.SetField(k,v)
     footprint.GetField(k).SetVisible(False)
    sym+=field(k,v,0,-dy,hidden)
    inst+=field(k,v,x,y+dy,hidden,1.1 if k=='Rating' else 1.4)
   shape=rect(w,h)
   if small:
    shape=rect(3.81,1.3)
    if prefix=='C':shape=poly([(-3.81,0),(-.8,0)])+poly([(.8,0),(3.81,0)])+''.join(poly([(i,-2),(i,2)]) for i in [-.8,.8])
    if prefix=='D':shape=poly([(-3.81,0),(3.81,0)])+poly([(-1.5,-1.8),(-1.5,1.8)])+poly([(-1.5,0),(1.5,-1.8),(1.5,1.8),(-1.5,0)])
   sym+=f'(symbol "{part}_0_1" {shape})(symbol "{part}_1_1"'
   for j,n in enumerate(nets):
    left=j<count
    dx=(-1 if left else 1)*(w+5.08)
    dy=0 if small else round((count-1)*2.54-(j if left else len(nets)-1-j)*5.08,4)
    lab=labels[j]
    if not n:
     nc=f'unconnected-({ref}-{lab}-Pad{j+1})'
     pad=footprint.FindPadByNumber(str(j+1))
     if pad and not pad.GetNetname():
      net=pcb.NETINFO_ITEM(board,nc)
      board.Add(net)
      pad.SetNet(net)
    typ='passive'
    if prefix=='U':
     if lab in ('SCK','MOSI','MISO','SWDIO','CANH','CANL','IP','IM','IPA','IMA','IMB','IPB'):typ='bidirectional'
     if lab in ('DIN','ISOMD','DTEN','VINP','VINN','TXD','CS','MSTR','SLOW','POL','PHA','STB','EN','MODE','RTMR'):typ='input'
     if lab in ('VOUTP','VOUTN','RXD','OUT','DRIVE','WDT','VREF1','VREF2'):typ='output'
    sym+=f'(pin {typ} line (at {dx} {dy} {0 if left else 180})(length 5.08)(name "{lab}" {font(1.1)})(number "{j+1}" {font(1.05)}))'
    inst+=f'(pin "{j+1}"(uuid {uid(ident+str(j))}))'
    a,c=round(x+dx,4),round(y-dy,4)
    if n:
     angle=180 if left else 0
     align='right' if left else 'left'
     items.append(f'(global_label "{n}" (shape bidirectional)(at {a} {c} {angle})(effects(font(size 1.1 1.1))(justify {align}))(uuid {uid(ident+"g"+str(j))}))')
    else:items.append(f'(no_connect (at {a} {c})(uuid {uid(ident+"nc"+str(j))}))')
   lib[skey]=sym+'))'
   items.append(inst+f'(instances(project "{name}"(path "{path}"(reference "{ref}")(unit 1)))))')
  full.update(lib)
  Path(file).write_text(doc(name,g,uid(file),lib,items,page),encoding='utf8')
 Path(name+'.kicad_sch').write_text(doc(name,'Functional index',root,{},sheets,1),encoding='utf8')
 pcb.SaveBoard(str(Path(name+'.kicad_pcb').resolve()),board)
 return full
allparts={}
for boardname in ['master','monitor']:
 allparts.update(generate(boardname))
Path('M16.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")'+''.join(s.replace('"M16:','"') for s in allparts.values())+')',encoding='utf8')
Path('sym-lib-table').write_text('(sym_lib_table\n (version 7)\n (lib (name "M16") (type "KiCad") (uri "${KIPRJMOD}/M16.kicad_sym") (options "") (descr "Module library"))\n)\n',encoding='utf8')

