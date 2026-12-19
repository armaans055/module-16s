import json
from pathlib import Path
def cls(name,width,clearance):
 return dict(name=name,clearance=clearance,track_width=width,via_diameter=.6,via_drill=.3,diff_pair_width=.33,diff_pair_gap=.22,diff_pair_via_gap=.3)
for name in ['monitor','master']:
 classes=[cls('Default',.16,.15),cls('CellFeed',1,.2),cls('Sense',.16,.15),cls('Differential',.33,.16),cls('Stack',.4,.2)]
 patterns=[{'netclass':c,'pattern':m} for m,c in [('CELL*_PWR*','CellFeed'),('CELL*_SENSE','Sense'),('ISOSPI*','Differential'),('VBAT_STACK','Stack')]]
 data={'meta':{'filename':name+'.kicad_pro','version':3},'board':{'design_settings':{'meta':{'version':2},'rules':{'min_clearance':.15,'min_track_width':.15,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_copper_edge_clearance':.3,'min_hole_clearance':.2,'min_hole_to_hole':.25,'min_silk_clearance':.1,'min_text_height':.8,'min_text_thickness':.12},'track_widths':[0,.15,.16,.2,.33,.4,.8,1,1.2],'via_dimensions':[{'diameter':.6,'drill':.3}]}},'net_settings':{'meta':{'version':5},'classes':classes,'netclass_patterns':patterns}}
 Path(name+'.kicad_pro').write_text(json.dumps(data,indent=2))

