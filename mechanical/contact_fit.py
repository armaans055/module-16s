from pathlib import Path
import csv

groups = [
    ("Q101",3.30,6.30,3.,2.6,0,1.55,.50),
    ("R31-R34",6.25,3.05,2.5,2.5,1.45,0,.40),
    ("R102 R104",4.90,2.35,4.,1.8,0,0,None)
]
rows = []
for name,bx,by,w,h,dx,dy,gap in groups:
    envelope = (w+2*dx,h+2*dy)
    margins = ((bx-envelope[0])/2,(by-envelope[1])/2)
    assert min(margins)>0
    if gap is not None:
        assert abs(max(2*dx-w,2*dy-h)-gap)<1e-8
    for shift in (0,.1,.2):
        rows.append([name,bx,by,*envelope,gap,shift,round(margins[0]-shift,3),round(margins[1]-shift,3),min(margins)>=shift])
with Path(__file__).with_name("contact_fit.csv").open("w",newline="") as stream:
    writer=csv.writer(stream)
    writer.writerow("group,min_body_x_mm,min_body_y_mm,toe_x_mm,toe_y_mm,gap_mm,offset_each_axis_mm,remaining_x_mm,remaining_y_mm,inside".split(","))
    writer.writerows(rows)
assert abs(2*3.10-5.50-.70)<1e-8
assert rows[1][-1] and not rows[2][-1]
print("pass centered fit, translation sensitivity and separation")
