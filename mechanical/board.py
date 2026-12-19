import subprocess
import tempfile
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import vtk
from vtk.util.numpy_support import vtk_to_numpy

def model(n):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        nx,ny = 100*n,70*n
        step = 2/n
        def node(i,j,k):
            return 1+i+(nx+1)*(j+(ny+1)*k)
        with (d/'mesh.nodes').open('w') as f:
            for k,j,i in np.ndindex(2,ny+1,nx+1):
                print(node(i,j,k),-1,i*step*.001,j*step*.001,k*.0016,file=f)
        with (d/'mesh.elements').open('w') as f, (d/'mesh.boundary').open('w') as b:
            t=q=hot=0
            for j,i in np.ndindex(ny,nx):
                t += 1
                p = [node(i+a,j+c,z) for z in (0,1) for a,c in [(0,0),(1,0),(1,1),(0,1)]]
                source = abs((i+.5)*step-75)<5 and abs((j+.5)*step-67)<5
                hot += int(source)
                print(t,2 if source else 1,808,*p,file=f)
                for side in (p[:4][::-1],p[4:]):
                    q += 1
                    print(q,1,t,0,404,*side,file=b)
        assert hot*step**2==100
        (d/'mesh.header').write_text(f'{node(nx,ny,1)} {t} {q}\n2\n808 {t}\n404 {q}\n')
        (d/'case.sif').write_text(Path('board.sif').read_text())
        r = subprocess.run(['ElmerSolver','case.sif'],cwd=d,capture_output=True,text=True)
        if r.returncode:
            raise RuntimeError(r.stdout[-900:]+r.stderr[-500:])
        reader = vtk.vtkXMLUnstructuredGridReader()
        reader.SetFileName(str(next(d.glob('*.vtu'))))
        reader.Update()
        grid = reader.GetOutput()
        xyz = vtk_to_numpy(grid.GetPoints().GetData())
        rise = vtk_to_numpy(grid.GetPointData().GetArray('temperature'))-298.15
        mask = xyz[:,2]==0
        order = np.lexsort((xyz[mask,0],xyz[mask,1]))
        z = rise[mask][order].reshape(ny+1,nx+1)
        heat = (z[1:,1:]+z[1:,:-1]+z[:-1,1:]+z[:-1,:-1]).sum()/4*(step*.001)**2*16
        print(t,z.max(),heat)
        assert abs(heat-1)<1e-4
        return z

a = model(1)
z = model(2)
assert abs(a.max()/z.max()-1)<.02
np.savetxt('board_K_per_W.csv',z,delimiter=',',fmt='%.6f')
fig,axes = plt.subplots(1,3,figsize=(13,4),layout='constrained')
for ax,mode,power in zip(axes,['Active 0.1 A','Passive 0.1 A','Active 1 A'],[.074,.37,.74]):
    temp = 25+power*z
    print(mode,temp.max())
    im = ax.imshow(temp,extent=(0,200,140,0),vmin=25,vmax=np.ceil(25+.74*z.max()),cmap='inferno')
    for x in range(25,200,50):
        for y in range(15,100,26):
            ax.plot(x,y,'+',color='white',alpha=.5)
    ax.set_title(f'{mode}   /   {power:.3f} W\nPeak {temp.max():.2f} °C',loc='left')
    ax.set_xlabel('mm')
fig.colorbar(im,ax=axes,label='Board temperature (°C)',shrink=.75)
fig.savefig('comparison.png',dpi=180)
