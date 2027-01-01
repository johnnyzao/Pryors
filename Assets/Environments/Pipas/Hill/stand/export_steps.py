"""Blender background, same axis and unit convention as the existing stand FBX."""
from pathlib import Path
import json,sys,bpy,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
M=D/'model'
spec=json.loads((M/'prop.json').read_bytes())
data=json.loads((M/'stairs.json').read_bytes())
assert spec['zone_sha256']==data['zone_sha256']==hashlib.sha256((D.parent/'zone.json').read_bytes()).hexdigest()
name=spec['stair_contact']
target=M/'fbx'/(name+'.fbx')
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(M/(spec['id']+'.blend'))) as (src,dst):
    dst.objects=[k for k in src.objects if k.endswith('_LOD0')]
m=dst.objects[0].data
tree=BVHTree.FromPolygons([v.co.copy() for v in m.vertices],[list(p.vertices) for p in m.polygons])
def dist(x,y,h):
    return tree.find_nearest((-x/100,y/100,h/100))[3]*100
audit=json.loads((M/'audit.json').read_bytes())
boxes=spec['meshes']['']['collision']
assert len(boxes)==len(audit['kinds'])
for i,(k,b) in enumerate(zip(audit['kinds'],boxes)):
    x,y,z=b['centre_cm']
    w,d,h=b['size_cm']
    if k=='guard':
        # The post collar projects 5 cm past the centre of its end post.
        delta=((w/2-5),0) if w>d else (0,(d/2-5))
        gaps=[dist(x+j*delta[0],y+j*delta[1],z+h/2) for j in (-1,-.5,0,.5,1)]
        tol=.1
    elif k=='leg':
        gaps=[dist(x+w/2,y,z+j*h) for j in (-.43,0,.43)]
        tol=.1
    else:
        gaps=[dist(x+a*w,y+b*d,z+h/2) for a in (-.48,0,.48) for b in (-.48,0,.48)]
        tol=.15
    assert max(gaps)<tol,(k,i,gaps)
print('LOD0 box witnesses PASS',len(boxes))
# Only horizontal top faces. The sloping side stringers are above the last
# few centimetres of some treads, outside the two rails.
tops=BVHTree.FromPolygons([v.co.copy() for v in m.vertices],
    [list(p.vertices) for p in m.polygons if p.normal.z>.999999])
vertices=data['vertices_cm']
faces=data['faces']
m=bpy.data.meshes.new(name)
# The axis reflection changes winding. Keep every tread facing up in FBX.
m.from_pydata([(x/100,-y/100,z/100) for x,y,z in vertices],[],[f[::-1] for f in faces])
m.update()
assert not m.validate() and len(m.polygons)==len(faces)
o=bpy.data.objects.new(name,m)
bpy.context.scene.collection.objects.link(o)
o.select_set(True)
bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={'MESH'},
    mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(target))
o,=[o for o in bpy.context.selected_objects if o.type=='MESH']
def key(v):return tuple(round(a,3) for a in v)
def canonical(t):
    a,b,c=t
    return min((a,b,c),(b,c,a),(c,a,b))
vs=[o.matrix_world@v.co for v in o.data.vertices]
coords=[(p.x*100,-p.y*100,p.z*100) for p in vs]
assert Counter(canonical([key(coords[i]) for i in p.vertices]) for p in o.data.polygons)==Counter(
    canonical([key(vertices[i]) for i in f[::-1]]) for f in faces),'FBX coordinates, winding or indices changed'
assert sum(1 for p in o.data.polygons if (o.matrix_world.to_3x3()@p.normal).normalized().z>.99999)==2*sum(
    s['steps'] for s in json.loads((D.parent/'zone.json').read_bytes())['stairs'])
print('Stair FBX read-back PASS',len(faces),'triangles')
gap=0
for j,(name,kind) in enumerate(data['patches']):
    if kind!='tread': continue
    ids=faces[2*j]+[faces[2*j+1][-1]]
    a,b,c,e=[Vector(vertices[i]) for i in ids]
    for u in (.01,.5,.99):
        for v in (.01,.5,.99):
            p=a+(b-a)*u+(e-a)*v
            hit=tops.ray_cast((-p.x/100,p.y/100,p.z/100+.025),(0,0,-1),.05)[0]
            assert hit is not None,(p,name)
            gap=max(gap,abs(hit.z*100-p.z))
assert gap<.001,gap
print('All tread contacts vs real LOD0 maximum error cm',gap)
print('Stair data and FBX hashes',*[hashlib.sha256(p.read_bytes()).hexdigest() for p in (M/'stairs.json',target)])

