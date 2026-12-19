import sys
import math
import pcbnew as p

route=[
(94.875,67,2),(97.25,64.625,2),(103.5,64.625,2),(105.875,67,2),(110.875,72,2),
(115.875,72,1),(117,72,1),(117,72.75,1.8),(117,73.125,1.8),
(130.25,86.375,.8),(130.75,86.875,.32),(131.375,87.5,.32),
(131.375,88.25,.6),(131.375,88.625,1.2),(131.625,88.875,1.8),
(134,91.25,1),(135.5,92.75,1.8),(137.875,95.125,1),
(139.375,96.625,2),(146,103.25,2),(146.25,103.25,2),(147.75,104.75,2),(151,108,0)]
b=p.LoadBoard(sys.argv[1])
net=b.FindFootprintByReference("D1").FindPadByNumber("1").GetNet()
old=[t for t in b.GetTracks() if t.GetNetname()==net.GetNetname() and max(t.GetStart().y,t.GetEnd().y)<=p.FromMM(108)]
assert len(old)==9
for t in old:
    b.Remove(t)
def point(x,y):
    return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
squares=0
for (x,y,w),(u,v,_) in zip(route,route[1:]):
    track=p.PCB_TRACK(b)
    track.SetLayer(p.F_Cu)
    track.SetStart(point(x,y))
    track.SetEnd(point(u,v))
    track.SetWidth(p.FromMM(w))
    track.SetNet(net)
    b.Add(track)
    squares+=math.hypot(x-u,y-v)/w
print('squares',squares,'mV',squares*.6*.01724/.035)
b.BuildConnectivity()
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(sys.argv[2],b)


