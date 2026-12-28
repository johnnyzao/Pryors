"""Run the shared exporter then expose the packed AO channel in the standalone GLB."""
from pathlib import Path
import sys,bpy,runpy,json,struct
W=Path(sys.argv[sys.argv.index('--')+1]);S=W.parents[3]/'.agents/skills/pryors-weapons/scripts'
bpy.context.preferences.filepaths.save_version=0
runpy.run_path(str(S/'export.py'),run_name='__main__')
# glTF I/O recognises the dedicated group. All three ORM channels share a texture.
m=bpy.data.materials['M_G200'];tree=m.node_tree;nodes=tree.nodes
group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
ao=nodes.new('ShaderNodeGroup');ao.node_tree=group
separate=next(n for n in nodes if n.type=='SEPARATE_COLOR')
tree.links.new(separate.outputs[0],ao.inputs[0])
b=nodes['Principled BSDF'];b.location=(400,350)
next(x for x in nodes if x.type=='OUTPUT_MATERIAL').location=(740,350)
for n in nodes:
    if n.type=='TEX_IMAGE':
        n.location=(-340,450 if 'BaseColor' in n.image.name else 130 if 'ORM' in n.image.name else -210)
        n.image.filepath='//textures/'+n.image.name
    elif n.type=='NORMAL_MAP':n.location=(46,-210)
separate.location=(34,130);ao.location=(33,325)
for obj in bpy.context.scene.objects:
    if obj.type=='MESH':obj['study']='G-200 v2';obj['level']=int(obj.name[-1])
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.context.scene.objects:
    if ob.name.endswith('_L0'):ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(W/'export/SM_G200.glb'),use_selection=True,export_tangents=True)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        region=a.spaces.active.region_3d
        from mathutils import Vector
        region.view_location=(.22,0,.06);region.view_distance=1.27
        region.view_rotation=Vector((-.38,-1,.19)).to_track_quat('Z','Y')
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.shading.color_type='TEXTURE'
bpy.ops.wm.save_as_mainfile(filepath=str(W/'final.blend'))
data=(W/'export/SM_G200.glb').read_bytes();doc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
print('Standalone channels',doc['materials'])
assert len(doc['meshes'])==2 and doc['materials'][0]['occlusionTexture']['index']==doc['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']['index']

