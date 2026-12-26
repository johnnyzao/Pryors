"""Orthographic study views of a .blend. blender -b file.blend -P views.py -- outdir [clay|tex] name:view:cx:cz:width ...
view = L R T B F K (left -Y, right +Y, top, bottom, front, back). Centre in cm of weapon space, muzzle +X."""
import bpy,sys,math,os
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:];out,mode,shots=a[0],a[1],a[2:]
flip=-1 if 'nospin' not in os.environ.get('VIEWS','') else 1   # source blend has the muzzle at -X
s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
d=s.display.shading;d.light='MATCAP' if mode=='clay' else 'STUDIO';d.color_type='SINGLE' if mode=='clay' else 'TEXTURE'
if mode=='clay':
    d.studio_light='basic_1.exr' if False else d.studio_light
    d.single_color=(.7,.7,.7);d.show_cavity=True;d.cavity_type='BOTH'
s.display.render_aa='8';s.render.film_transparent=False
s.world=s.world or bpy.data.worlds.new('w')
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));s.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=10
D={'L':((0,-1,0),(0,0,1)),'R':((0,1,0),(0,0,1)),'T':((0,0,1),(0,1,0)),'B':((0,0,-1),(0,1,0)),'F':((1,0,0),(0,0,1)),'K':((-1,0,0),(0,0,1))}
for q in shots:
    n,view,u,w,width=q.split(':');u,w,width=float(u),float(w),float(width)
    ax,up=map(Vector,D[view])
    c={'L':(u,0,w),'R':(u,0,w),'T':(u,w,0),'B':(u,w,0),'F':(0,u,w),'K':(0,u,w)}[view]
    z=ax;x=up.cross(z);M=Matrix((x,up,z)).transposed()
    p=Vector(c)/100+ax*2
    S=Matrix.Rotation(math.pi,4,'Z') if flip<0 else Matrix()
    cam.matrix_world=S@(Matrix.Translation(p)@M.to_4x4())
    cam.data.ortho_scale=width/100
    s.render.resolution_x=1800;s.render.resolution_y=900 if view in 'LRTB' else 1500
    s.render.filepath=os.path.join(out,n+'.png');bpy.ops.render.render(write_still=True)
