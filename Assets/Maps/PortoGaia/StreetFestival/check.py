"""Blender background audit of the actual packed festival meshes against Porto terrain."""
import ast
import sys
import bpy
import math
from pathlib import Path
from itertools import combinations
root=Path(__file__).resolve().parents[4]
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'Tools'))
import porto_squares, porto_square_north
site,cx,cy,tris=next(porto_squares.sites())
def terrain(x,y):
    return porto_square_north._height(tris,x-cx,cy-y)
tree=ast.parse((root/'Tools/porto33.py').read_text())
fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='layout')
exec(compile(ast.Module(body=[fn],type_ignores=[]),'layout','exec'))
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
bounds=[]
gaps=[]
count=[0,0,0]
for k,x,y,angle in layout():
    name='SM_Festival'+k
    sign=1 if angle==0 else -1
    for level in range(3):
        mesh=bpy.data.objects[name+(f'_LOD{level}' if level else '')].data
        assert mesh.uv_layers.active and all(0<=a<=1 for p in mesh.uv_layers.active.data for a in p.uv)
        assert all(p.area>1e-10 for p in mesh.polygons)
        count[level]+=len(mesh.loop_triangles)
    mesh=bpy.data.objects[name].data
    z=terrain(x,y)+.01
    points=[(x+sign*p.co.x,y-sign*p.co.y,z+p.co.z) for p in mesh.vertices]
    xs,ys,zs=zip(*points)
    assert min(xs)>-49 and max(xs)<-29 and min(ys)>-214 and max(ys)<-188
    bounds.append((min(xs),max(xs),min(ys),max(ys)))
    assert all(abs(py+201)>=2 or pz-terrain(px,py)>3.6 for px,py,pz in points)
    feet={}
    for px,py,pz in points:
        if pz-z<.27:
            feet[px,py]=min(feet.get((px,py),100),pz-terrain(px,py))
    gaps.append(min(feet.values()))
for a,b in combinations(bounds,2):
    assert a[0]>=b[1] or b[0]>=a[1] or a[2]>=b[3] or b[2]>=a[3],(a,b)
assert max(gaps)<0
print('PASS bounds, nonintersection, packed PBR, UV, pedestrian clearance, ground contact',len(bounds),count,min(gaps),max(gaps))
