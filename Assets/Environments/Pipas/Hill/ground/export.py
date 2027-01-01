"""Miradouro FBX conventions, one fixed contact surface and two internal geometry checks."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from audit import *

out=HERE/"Exports"
out.mkdir(exist_ok=True,parents=True)
base="SM_Pipas_Miradouro_"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
scene.render.threads_mode="FIXED"
scene.render.threads=2

def make(name,verts,faces,collection):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(p[1],-p[0],p[2]) for p in verts],[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    return obj

def surface(col,name,verts,faces,atlas=False):
    obj=make(name,verts,faces,col)
    mesh=obj.data
    uv=mesh.uv_layers.new(name="UVMap")
    for tri in mesh.polygons:
        tri.use_smooth=True
        for i in tri.loop_indices:
            p=verts[mesh.loops[i].vertex_index]
            uv.data[i].uv=(p[3],1-p[4]) if atlas else (p[0]/20,p[1]/20)
    assert not mesh.validate(verbose=True)
    return obj

def save(obj,col):
    bpy.ops.object.select_all(action="DESELECT")
    for item in col.objects:item.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/(obj.name+".fbx")),use_selection=True,
        object_types={"MESH"},apply_unit_scale=False,bake_space_transform=False,add_leaf_bones=False,
        mesh_smooth_type="FACE",use_mesh_modifiers=True,path_mode="AUTO",bake_anim=False)

def group(name):
    col=bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

land=[]
for lod in range(3):
    suffix="" if not lod else f"_LOD{lod}"
    col=group("Land"+suffix)
    v,f=load(lod)
    obj=surface(col,base+"Land"+suffix,v.tolist(),f.tolist())
    land.append(obj)
    save(obj,col)
    col.hide_render=bool(lod)
    col.hide_viewport=bool(lod)
    col=group("Cards"+suffix)
    cards=json.loads((HERE/f"cards{lod}.json").read_text())
    obj=surface(col,base+"Cards"+suffix,cards["vertices"],cards["faces"],True)
    save(obj,col)
    col.hide_render=col.hide_viewport=True

col=group("Collision source")
sheet=json.loads((HERE/"contact.json").read_text())
obj=surface(col,base+"Contact",sheet["vertices"],sheet["faces"])
save(obj,col)
col.hide_render=col.hide_viewport=True
bpy.ops.object.select_all(action="DESELECT")
land[0].select_set(True)
bpy.context.view_layer.objects.active=land[0]
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"HillGround.blend"))

# Keep only the actual new terrain visible. Neutral clay, raking light, CPU only.
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=3
scene.cycles.max_bounces=1
scene.cycles.use_denoising=False
scene.render.resolution_x=720
scene.render.resolution_y=440
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Fill")
scene.world.color=(.42,.42,.42)
sun=bpy.data.lights.new("Side","SUN")
sun.energy=3
lamp=bpy.data.objects.new("Side",sun)
scene.collection.objects.link(lamp)
lamp.rotation_euler=Vector((.4,-1,-.65)).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Check",bpy.data.cameras.new("Check"))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type="ORTHO"
width=x1-approach[0][0]+2*bank
cam.data.ortho_scale=width
target=Vector(((y0+y1)/2,-(approach[0][0]+x1)/2,floor))
for label,ray in (("plan",(.02,.08,1)),("bank",(-1,.52,.57))):
    cam.location=target+Vector(ray)*width
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    if label=="plan":cam.rotation_euler=(0,0,-math.pi/2)
    scene.render.filepath=str(HERE/f"clay_{label}.png")
    bpy.ops.render.render(write_still=True)
print("HILL_GROUND_EXPORT_OK",flush=True)
