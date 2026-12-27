"""Run in background Blender on the complete fixture assembly."""
from pathlib import Path
import sys,json,collections
HERE = Path(__file__).parent
sys.path.insert(0,str(HERE))
import bpy,inside
objs = list(inside.build().objects)
print('Fixtures',len(objs),len(inside.COLLISIONS))
mins = [999,999,999]
maxs = [-999,-999,-999]
bounds={}
for o in objs:
    pts = [o.matrix_world @ p.co for p in o.data.vertices]
    b = tuple(round(f(p[i] for p in pts),5) for f in (min,max) for i in range(3))
    mins=[min(v,m) for v,m in zip(b,mins)]
    maxs=[max(v,m) for v,m in zip(b[3:],maxs)]
    if b[0]<1.099 and b[3]>-1.099:
        print('Aisle intrusion:',o.name,b)
    bounds[o.name]=b
assert len([o for o in objs if o.get('native_case')])==4
print('Bounds',mins,maxs)
def overlaps(a,b):
    return min(min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3))>.0005
for i,a in enumerate(inside.COLLISIONS):
    for b in inside.COLLISIONS[:i]:
        if overlaps(a,b): print('Collision overlap',a,b)
items=[o for o in objs if 'Stock_' in o.data.name]
for i,o in enumerate(items):
    for b in items[:i]:
        if overlaps(bounds[o.name],bounds[b.name]): print('Product overlap',o.name,b.name,bounds[o.name],bounds[b.name])
def tri(mesh):
    return sum(len(f.vertices)-2 for f in mesh.polygons)
report=dict(objects=len(objs), linked_meshes=len({o.data for o in objs}),products=len(items),native=[o.name for o in objs if o.get('native_case')],
triangles=sum(tri(o.data) for o in objs),unique_triangles=sum(tri(m) for m in {o.data for o in objs}),
materials=dict(collections.Counter(o.active_material.name for o in objs)),extent=[mins,maxs],collisions=inside.COLLISIONS)
print(report)
(HERE/'check.json').write_text(json.dumps(report,indent=2))
(HERE/'bounds.json').write_text(json.dumps(bounds,indent=2))

# Clearances for the two native cases and the lower fixed showcase.
assert mins[0] >= -5.8 and maxs[0] <= 5.8 and mins[1] >= -3.93 and maxs[1] <= 4.8
assert mins[2] >= 0 and maxs[2] <= 3
assert all(b[0]>=1.0999 or b[3]<=-1.0999 for b in bounds.values())
assert all(o.type == 'MESH' and o.data.uv_layers.active for o in objs)
assert all(not overlaps(a,b) for i,a in enumerate(inside.COLLISIONS) for b in inside.COLLISIONS[:i])
assert all(not overlaps(bounds[a.name],bounds[b.name]) for i,a in enumerate(items) for b in items[:i])
native_items=0
min_glass_gap=999
for obj in items:
    n=obj.name
    x0,y0,z0,x1,y1,z1=bounds[n]
    if n.startswith(('PhoneCabinet_','WindowCase_')):
        native_items+=1
        left=n.startswith('WindowCase_')
        back,front=(-5.24,-4.744) if left else (4.744,5.24)
        center=-3 if left else 0
        assert back <= x0 < x1 <= front and center-.51 < y0 < y1 < center+.51, n
        assert (z0 in (.14,.27) and z1<.67) or (z0==.70 and z1<1.32), n
        min_glass_gap=min(min_glass_gap,front-x1 if left else x0-back)
    elif n.startswith('Showcase_'):
        assert z0==.615 and z1<.93 and -2.708<x0<x1<-2.132 and -2.061<y0<y1<-.605, n
    elif n.startswith('Shelf_'):
        tops=[.11,.38,.743,1.107,1.471,1.82]
        ceilings=[.35,.713,1.077,1.441,1.79,3]
        assert z0 in tops and z1 < ceilings[tops.index(z0)], n
        x,y,_,X,Y,_=bounds[n[:8]+'_Body']
        assert x<x0<x1<X and y<y0<y1<Y, n
    else:
        assert n.startswith('Repairs_') and z0 in (.76,.766,1.3), n
assert native_items == 25
report.update(native_products=native_items,glass_gap_mm=round(min_glass_gap*1000,1),checked=True)
(HERE/'check.json').write_text(json.dumps(report,indent=2))
print('PASS floor, aisle, window, cabinet fit, shelf support heights, product separation, collision bounds')
