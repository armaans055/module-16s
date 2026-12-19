from pathlib import Path
import subprocess
import tempfile
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
import matplotlib.pyplot as plt

def solve(n):
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        nx, ny, nz = 36*n, 10*n, n
        def node(i,j,k):
            return 1 + i + (nx+1)*(j+(ny+1)*k)
        with (d/'mesh.nodes').open('w') as f:
            for k,j,i in np.ndindex(nz+1,ny+1,nx+1):
                print(node(i,j,k),-1,i*.001/n,j*.001/n,k*.0005/n,file=f)
        with (d/'mesh.elements').open('w') as f, (d/'mesh.boundary').open('w') as b:
            t = q = 0
            for k,j,i in np.ndindex(nz,ny,nx):
                t += 1
                p = [node(i+a,j+c,k+z) for z in (0,1) for a,c in [(0,0),(1,0),(1,1),(0,1)]]
                print(t,1,808,*p,file=f)
                if i in (0,nx-1):
                    q += 1
                    print(q,1,t,0,404,*[p[x] for x in ([0,4,7,3] if i==0 else [1,2,6,5])],file=b)
        (d/'mesh.header').write_text(f'{node(nx,ny,nz)} {t} {q}\n2\n808 {t}\n404 {q}\n')
        (d/'case.sif').write_text(Path('bar.sif').read_text())
        r = subprocess.run(['ElmerSolver','case.sif'],cwd=d,capture_output=True,text=True)
        if r.returncode:
            raise RuntimeError(r.stdout[-900:]+r.stderr[-500:])
        reader = vtk.vtkXMLUnstructuredGridReader()
        reader.SetFileName(str(next(d.glob('*.vtu'))))
        reader.Update()
        grid = reader.GetOutput()
        xyz = vtk_to_numpy(grid.GetPoints().GetData())
        temp = vtk_to_numpy(grid.GetPointData().GetArray('temperature'))
        print(t, temp.min(), temp.max())
        assert abs(temp.max()-298.15-275200*.036**2/(8*390)) < .0001
        return xyz*1000,temp-273.15

solve(1)
xyz,temp = solve(2)
mask = xyz[:,2]==0
fig,ax = plt.subplots(figsize=(9,3.6),layout='constrained')
im = ax.tricontourf(*xyz[mask,:2].T,temp[mask],20,cmap='inferno')
fig.colorbar(im,ax=ax,label='Temperature (°C)')
ax.set(aspect='equal',xlabel='Length (mm)',ylabel='Width (mm)')
ax.set_title('Copper link   /   20 A steady state   /   both ends held at 25 °C',loc='left')
fig.savefig('temperature.png',dpi=180)
np.savetxt('surface.csv',np.c_[xyz[mask],temp[mask]],delimiter=',',header='x_mm,y_mm,z_mm,temperature_C',comments='')
