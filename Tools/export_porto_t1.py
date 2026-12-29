"""Extract the fitted hotel in local metres for the PortoGaia importer."""
from pathlib import Path
import bpy,json,gzip
from collections import defaultdict
out=Path(__file__).resolve().parents[1]/'Assets/Environments/PortoT1'
meshdata=defaultdict(list)
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    mesh=ob.data
    uv=mesh.uv_layers.active
    for tri in mesh.loop_triangles:
        name=mesh.materials[tri.material_index].name.split('.')[0]
        for j in tri.loops:
            x,y,z=ob.matrix_world@mesh.vertices[mesh.loops[j].vertex_index].co
            # The intermediate landing is half a storey higher than the hall.
            if name in ('iron','light') and abs(x-28.5)<.28 and abs(y-10)<.28 and 2.9<z<10:
                z+=1.675
            u,v=uv.data[j].uv if uv else (0.,0.)
            meshdata[name].append([round(t,6) for t in (x,-y,z,u,1-v)])
print('HOTEL',list(meshdata))
with gzip.open(out/'geometry.json.gz','wt',compresslevel=2) as f:json.dump({'groups':{'Structure':meshdata}},f,separators=(',',':'))

