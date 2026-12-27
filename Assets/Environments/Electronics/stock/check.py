"""Isolated test with the default Blender camera and lamp, separate from the store."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent.resolve()
sys.path.insert(0,str(D))
import stock
sc=bpy.context.scene
cube=bpy.data.objects['Cube']
cube.hide_render=True
sc.render.engine='CYCLES'
sc.cycles.samples=4
sc.cycles.use_denoising=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.78,.78,.78,1)
lamp=bpy.data.objects['Light']
lamp.location=(-1,-2,2)
lamp.data.energy=155
lamp.data.shadow_soft_size=1
cam=sc.camera
cam.data.type='ORTHO'
cam.data.ortho_scale=2.15
sc.render.resolution_x=1720
sc.render.resolution_y=1100
sc.render.resolution_percentage=100
group=[]
report={}
for k in stock.SIZES:
    report[k]=[]
    for l in range(3):
        o=stock.place(k,0,0,0,lod=l)
        mesh=o.data
        o.hide_render=True
        report[k].append(len(mesh.loop_triangles))
        assert not mesh.validate(),(k,l)
        assert len(mesh.materials)==1
        assert min(p.area for p in mesh.polygons)>1.e-10
        assert min(p.co.z for p in mesh.vertices)>-1.e-6
        assert all(abs(o.dimensions[i]-stock.SIZES[k][i])<.00001 for i in range(3))
        mesh.calc_tangents()
        assert all(loop.tangent.length>.90 for loop in mesh.loops)
        if l==0:group.append(o)
(D/'checks.json').write_text(json.dumps(report,indent=2))
bpy.ops.object.select_all(action='DESELECT')
def arrange(k,x,y,z,yaw=0):
    o=group[list(stock.SIZES).index(k)]
    o.hide_render=False
    o.select_set(True)
    o.location=x,y,z
    o.rotation_euler.z=yaw
for i,k in enumerate(('deck','amplifier','receiver')):arrange(k,-.31,.1,.13*i)
arrange('speaker',-.69,.10,0)
arrange('tower',-.99,.10,0)
arrange('camera',.04,.1,.01,.28)
arrange('headphones',.27,.1,0,.4)
arrange('laptop',.65,.1,0)
arrange('phone',-.76,.3,.64)
arrange('console',.64,.3,.64)
for i,k in enumerate(('box','box2','box3')):arrange(k,-.45+i*.25,.3,.64,.14)
bpy.ops.export_scene.gltf(filepath=str(D/'Stock.glb'),use_selection=True,export_tangents=True,export_image_format='AUTO')
bpy.ops.file.pack_all()
def render(name,target,offset,width):
    cam.location=Vector(target)+Vector(offset)
    cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    sc.render.filepath=str(D/(name+'.png'))
    bpy.ops.render.render(write_still=True)
render('check',(-.12,.08,.51),(.30,-2,.54),2.23)
sc.render.resolution_percentage=65
render('macro',(.036,.105,.070),(.33,-2,.59),.212)
render('back',(-.12,.08,.44),(-.75,2,.61),2.26)
