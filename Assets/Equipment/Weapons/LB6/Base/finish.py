"""Preserve ORM red in the standalone export and arrange editable nodes in the packed scene."""
from pathlib import Path
import bpy
w=Path(__file__).parent
m=bpy.data.materials['M_LB6']
nt=m.node_tree
nodes=nt.nodes
bs=nodes.get('Principled BSDF')
bs.location=(100,220)
nodes.get('Material Output').location=(490,200)
for node in nodes:
    if node.type=='TEX_IMAGE':
        channel=node.image.name.split('_')[-1].split('.')[0]
        node.location=(-660,{'BaseColor':540,'ORM':190,'Normal':-155}[channel])
        node.label=channel
        assert node.image.packed_file
    if node.type=='NORMAL_MAP':node.location=(-280,-170)
    if node.type=='SEPARATE_COLOR':
        sep=node;sep.location=(-300,180)
group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
group.nodes.new('NodeGroupInput');group.nodes.new('NodeGroupOutput')
dst=nodes.new('ShaderNodeGroup');dst.node_tree=group;dst.location=(90,465)
nt.links.new(sep.outputs[0],dst.inputs[0])
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
    if ob.type=='MESH' and ob.name.endswith('_L0'):ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(w/'export/SM_LB6.glb'),use_selection=True,export_tangents=True,export_materials='EXPORT')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(w/'final.blend'))
print('Embedded ORM with occlusion in red')
