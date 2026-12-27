"""Export and reopen an isolated swatch test with glTF and angled material lighting."""
import sys, json
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from surfaces import mat,span,MATERIALS

OUT = HERE/'checks'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
for i,key in enumerate(MATERIALS):
    a,b=span(key)
    m=mat(key)
    assert m==mat(key)
    assert 'construction' not in m
    mesh=bpy.data.meshes.new(key)
    mesh.from_pydata([(-.48,-.48,0),(.48,-.48,0),(.48,.48,0),(-.48,.48,0)],[],[(0,1,2,3)])
    layer=mesh.uv_layers.new(name='UVMap')
    for j in range(4):
        x,y,_=mesh.vertices[j].co
        layer.data[j].uv = (x/a+.5,(y/.96 if key in ['plinth','fascia','boards'] else y/b)+.5)
    obj=bpy.data.objects.new(key,mesh)
    scene.collection.objects.link(obj)
    obj.location=(i%6-2.5,1-i//6,0)
    obj.data.materials.append(m)
    mesh.update()

bpy.ops.export_scene.gltf(filepath=str(OUT/'test.glb'), export_format='GLB', export_tangents=True,
                          export_materials='EXPORT', export_image_format='AUTO')
cam=bpy.data.cameras.new('Surface check')
cam.type='ORTHO'
cam.ortho_scale=6.01
scene.camera=bpy.data.objects.new(cam.name,cam)
scene.collection.objects.link(scene.camera)
scene.camera.location=(0,0,9)
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.29,.29,.29)
sun=bpy.data.lights.new('Oblique light','SUN')
sun.energy=3
sun.angle=.18
light=bpy.data.objects.new(sun.name,sun)
scene.collection.objects.link(light)
scene.render.resolution_x=1440
scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.cycles.max_bounces=2
scene.cycles.use_denoising=False
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
for k,angle in [('diffuse',.31),('grazing',1.21)]:
    light.rotation_euler=(.11,angle,0)
    scene.render.filepath=str(OUT/f'{k}.png')
    bpy.ops.render.render(write_still=True)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'test.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'test.blend'))
packed=[img for img in bpy.data.images if img.packed_file]
assert len(packed)==3*len(MATERIALS),len(packed)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(OUT/'test.glb'))
assert len(bpy.context.scene.objects)==len(MATERIALS)
print('TEST PASS:',len(MATERIALS),'reopened surface samples,',len(packed),'packed source maps')
