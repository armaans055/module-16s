import os
import json
from pathlib import Path
import vtk

root = Path(os.environ['MESH_CACHE'])
for mode in ('exploded','core','monitor','bridge'):
    ren = vtk.vtkRenderer()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.AddRenderer(ren)
    window.SetSize(1400,1600 if mode=='exploded' else 1050)
    ren.SetBackground(.94,.96,.98)
    for name,color,z in json.loads((root/'parts.json').read_text()):
        if mode=='core' and name.startswith(('Cover','Tray','Monitor','Master','Transformer','Header','Pad','Bridge','Bond')):
            continue
        if mode=='monitor' and not name.startswith(('Monitor','Transformer','Header')):
            continue
        if mode=='bridge' and not name.startswith(('Monitor','Transformer','Header','Pad','Bridge','Bond','Master')):
            continue
        mesh = vtk.vtkSTLReader()
        mesh.SetFileName(str(root/(name+'.stl')))
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputConnection(mesh.GetOutputPort())
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*[c/255 for c in bytes.fromhex(color)])
        actor.GetProperty().SetSpecular(.23)
        actor.GetProperty().SetSpecularPower(24)
        actor.GetProperty().SetAmbient(.2)
        if mode=='exploded':
            z = {'Tray':-130,'Cover':200,'Master':110}.get(name,z)
            actor.SetPosition(0,0,z)
        ren.AddActor(actor)
    camera = ren.GetActiveCamera()
    camera.SetPosition(240,-390,190 if mode=='exploded' else 320)
    if mode=='bridge':
        camera.SetPosition(-300,-440,355)
    camera.SetViewUp(0,0,1)
    camera.ParallelProjectionOn()
    ren.ResetCamera()
    camera.Zoom(1.14)
    window.Render()
    frame = vtk.vtkWindowToImageFilter()
    frame.SetInput(window)
    frame.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetInputConnection(frame.GetOutputPort())
    writer.SetFileName(mode+'.png')
    writer.Write()
    window.Finalize()




