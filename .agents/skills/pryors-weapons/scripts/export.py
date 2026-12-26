"""blender -b base.blend -P export.py -- <weapon folder> <NAME> : FBX of the whole weapon, and each separate asset at the four levels, same axes as the present import.
Also a .glb with the sheets and final.blend with the sheets packed."""
import bpy,sys,os,json
W,NAME=sys.argv[sys.argv.index('--')+1:][:2];W=os.path.abspath(W);O=W+'/export';os.makedirs(O,exist_ok=True);T=f'{W}/textures/T_{os.path.basename(W)}_'
m=bpy.data.materials.new('M_'+NAME);m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF']
def tex(k,cs):
    t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(T+k+'.png');t.image.colorspace_settings.name=cs;t.image.pack();return t
n.links.new(tex('BaseColor','sRGB').outputs[0],b.inputs['Base Color']);r=n.nodes.new('ShaderNodeSeparateColor');n.links.new(tex('ORM','Non-Color').outputs[0],r.inputs[0]);n.links.new(r.outputs[1],b.inputs['Roughness']);n.links.new(r.outputs[2],b.inputs['Metallic'])
k=n.nodes.new('ShaderNodeNormalMap');n.links.new(tex('Normal','Non-Color').outputs[0],k.inputs[1]);n.links.new(k.outputs[0],b.inputs['Normal'])
get=lambda p,L:bpy.data.objects[f'{NAME.upper()}_{p}_L{L}']
for o in bpy.data.objects:
    if o.type=='MESH':o.hide_viewport=o.hide_render=False;o.data.materials.clear();o.data.materials.append(m);o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons))
def sel(q):
    bpy.ops.object.select_all(action='DESELECT')
    for o in q:o.select_set(True)
    bpy.context.view_layer.objects.active=q[0]
for L in range(4):
    for s,ps in json.load(open(W+'/uv.json'))['assets'].items():
        sel([get(p,L) for p in ps]);bpy.ops.export_scene.fbx(filepath=f'{O}/SM_{NAME}{s}_LOD{L}.fbx',use_selection=True,axis_forward='-Y',axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',use_tspace=False,add_leaf_bones=False,path_mode='STRIP')
sel([get(p,0) for p in json.load(open(W+'/uv.json'))['assets']['']]);bpy.ops.export_scene.gltf(filepath=f'{O}/SM_{NAME}.glb',use_selection=True,export_tangents=True)
for o in bpy.data.objects:o.hide_viewport=o.hide_render=o.name[-1]!='0'
bpy.ops.wm.save_as_mainfile(filepath=W+'/final.blend');print('EXPORTED',sorted(os.listdir(O)))
