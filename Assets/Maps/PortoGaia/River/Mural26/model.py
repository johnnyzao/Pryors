"""Cut a paint carrier to the clear bay. Local +Y faces the stairs."""
from pathlib import Path
import bpy
import json
here=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
# Clip the lower left empty area beneath the raised arm.
points=[(0,0),(1,0),(1,.76),(.29,.76),(.29,.60),(0,.43),(1,1),(.29,1)]
# Only the bottom of the coat and flag follow the slope. The head and crest stay true.
verts=[((s-.5)*6.24,0,(1-t)*3.72 if t<1 else 26.65-.205*(22.785+(s-.5)*6.24-20)-26.72)
       for s,t in points]
faces=[(0,1,4),(1,2,4),(2,3,4),(0,4,5),(3,2,6),(3,6,7)]
mesh=bpy.data.meshes.new('Mural26')
mesh.from_pydata(verts,[],faces)
assert not mesh.validate()
obj=bpy.data.objects.new('Mural26',mesh)
bpy.context.collection.objects.link(obj)
uv=mesh.uv_layers.new(name='Paint')
for loop in mesh.loops:
    s,t=points[loop.vertex_index]
    uv.data[loop.index].uv=(s,1-t)
assert all(f.normal.y>.99 for f in mesh.polygons)
mat=bpy.data.materials.new('Pigment')
mat.use_nodes=True
tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(here/'T_Mural26.png'))
tex.image.pack()
shader=mat.node_tree.nodes.get('Principled BSDF')
for a,b in [('Color','Base Color'),('Alpha','Alpha')]:
    mat.node_tree.links.new(tex.outputs[a],shader.inputs[b])
shader.inputs['Roughness'].default_value=.79
obj.data.materials.append(mat)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'Mural26.blend'))
(here/'mesh.json').write_text(json.dumps(dict(vertices=verts,uv=points,faces=[f[::-1] for f in faces])))
