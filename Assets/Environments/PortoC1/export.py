import bpy,json,math,gzip
from pathlib import Path
from collections import defaultdict
dst=Path(__file__).parent
src=dst.parents[2]/'output/porto-c1-prep'
c=json.loads((src/'cut.json').read_text())
cs,sn=math.cos(math.radians(c['yaw'])),math.sin(math.radians(c['yaw']))
def world(p):
    x,y,z=p
    y-=c['depth']/2
    return [c['center'][0]+x*cs+y*sn,c['center'][1]+x*sn-y*cs,z]
replace={}
for i,layer,slot,polys in c['replace']:
    assert layer==0
    replace[str(i)]=[[world(p) for p in (poly[0],poly[j],poly[j+1])] for poly in polys for j in range(1,len(poly)-1)]
t=json.loads((dst.parents[2]/'Assets/Maps/PortoGaia/River/terrain.json').read_text())
v=iter(t['positions'])
verts=[(x,y,z) for x,z,y in zip(v,v,v)]
(dst/'ground.json').write_text(json.dumps(dict(replace={k:dict(source=[verts[j] for j in t['indices'][int(k)*3:int(k)*3+3]],outside=r) for k,r in replace.items()},insert=[])))
bpy.ops.wm.open_mainfile(filepath=str(src/'C1.blend'))
groups=defaultdict(list)
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    m=obj.data
    m.calc_loop_triangles()
    for tri in m.loop_triangles:
        key='Register' if obj.name.startswith('Register') else m.materials[tri.material_index].name
        for li in tri.loops:
            x,y,z=obj.matrix_world@m.vertices[m.loops[li].vertex_index].co
            u,v=m.uv_layers.active.data[li].uv
            groups[key].append([round(f,6) for f in (x,c['depth']/2-y,z,u,1-v)])
for name,l,r,a,b,z,t in json.loads((src/'collision.json').read_text())['boxes']:
    if name!='Glazing':continue
    for i in [0,1,2,0,2,3,2,1,0,3,2,0]:
        groups['glass'].append([r if i in (1,2) else l,c['depth']/2-a,t if i>=2 else z,float(i in (1,2)),float(i<2)])
print(list(groups))
with gzip.open(dst/'geometry.json.gz','wt') as f:json.dump(dict(groups={'Structure':groups}),f)
