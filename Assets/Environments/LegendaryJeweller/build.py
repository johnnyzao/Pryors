"""Blender 4.5: pack the editable scene and GLBs from the same geometry used in Unreal."""
from pathlib import Path
import bpy
import sys
import mathutils

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from hall import make, MATS

bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
shared=here.parent/'Shared'
dock=here.parents[1]/'Shared/Materials/Dock07'
materials={}
connections=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
connections.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')

def material(key,folder,stem,colour=(1,1,1,1)):
    m=bpy.data.materials.new(MATS[key])
    materials[key]=m
    m.use_nodes=True
    m.use_backface_culling=True
    nt=m.node_tree
    b=nt.nodes.get('Principled BSDF')
    if key=='Glass':
        b.inputs['Alpha'].default_value=.13
        b.inputs['Roughness'].default_value=.14
        b.inputs['Base Color'].default_value=(.24,.33,.31,1.)
        m.use_backface_culling=False
        return
    if key=='Light':
        b.inputs['Emission Color'].default_value=(1,.84,.56,1)
        b.inputs['Emission Strength'].default_value=1.6
        return
    def load(suffix,pos):
        path=folder/(stem+suffix+'.png')
        node=nt.nodes.new('ShaderNodeTexImage')
        node.location=(-1050,pos)
        im=bpy.data.images.load(str(path),check_existing=False)
        node.image=im
        if suffix in ('Normal','ORM','normal','orm'):
            im.colorspace_settings.name='Non-Color'
        if suffix=='Normal' and 'Town' in stem:
            # Convert the town library's DX tangent normals once for Blender and glTF.
            import numpy as np
            data=np.empty(len(im.pixels),dtype='f')
            im.pixels.foreach_get(data)
            data[1::4]=1-data[1::4]
            im.pixels.foreach_set(data)
            im.update()
            im.filepath_raw='//'+im.name[:-4]+'_GL.png'
        im.pack()
        return node.outputs[0]
    simple=folder==dock/'stone'
    col=load('basecolor' if simple else 'BaseColor',350)
    if colour!=(1,1,1,1):
        tint=nt.nodes.new('ShaderNodeMixRGB')
        tint.location=(-500,400)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1
        tint.inputs[2].default_value=colour
        nt.links.new(col,tint.inputs[1])
        col=tint.outputs[0]
    nt.links.new(col,b.inputs['Base Color'])
    normal=nt.nodes.new('ShaderNodeNormalMap')
    normal.location=(-430,-400)
    nt.links.new(load('normal' if simple else 'Normal',-390),normal.inputs['Color'])
    nt.links.new(normal.outputs[0],b.inputs['Normal'])
    split=nt.nodes.new('ShaderNodeSeparateColor')
    split.location=(-650,0)
    nt.links.new(load('orm' if simple else 'ORM',-40),split.inputs[0])
    nt.links.new(split.outputs[1],b.inputs['Roughness'])
    nt.links.new(split.outputs[2],b.inputs['Metallic'])
    group=nt.nodes.new('ShaderNodeGroup')
    group.location=(-390,-140)
    group.node_tree=connections
    nt.links.new(split.outputs[0],group.inputs[0])

material('Metal',shared/'SteelProps','T_SteelProps_')
material('Stone',dock/'stone','stone_')
material('Roof',shared/'Town','T_Town_RoofTile_',(.63,.196,.084,1))
material('Wall',shared/'Town','T_Town_Plaster_',(.88,.80,.71,1))
material('Floor',shared/'Town','T_Town_Concrete_',(.76,.70,.64,1))
material('Glass',None,None)
material('Light',None,None)

for level in range(3):
    bpy.ops.object.select_all(action='DESELECT')
    parts,_=make(level)
    for k,data in parts.items():
        name=f'Jeweller_{k}_L{level}'
        mesh=bpy.data.meshes.new(name)
        points=[(x/100,y/100,z/100) for x,y,z,*_ in data]
        mesh.from_pydata(points,[],[(i,i+1,i+2) for i in range(0,len(data),3)])
        mesh.materials.append(materials[k])
        uvs=mesh.uv_layers.new(name='UVMap')
        for i,p in enumerate(data):
            u,v=p[6:]
            if k=='Stone': u,v=u*3.75,v*3.75
            uvs.data[i].uv=(u,1-v)
        obj=bpy.data.objects.new(name,mesh)
        sc.collection.objects.link(obj)
        obj.select_set(True)
        mesh.update()
    bpy.ops.export_scene.gltf(filepath=str(here/f'SM_LegendaryGallery_LOD{level}.glb'),export_format='GLB',use_selection=True,export_tangents=True)
    for obj in bpy.context.selected_objects:
        obj.hide_render=level>0
        obj.hide_set(level>0)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'LegendaryGallery.blend'),compress=True)
print('JEWELLER PACKED',len(bpy.data.images), len(bpy.data.meshes))
