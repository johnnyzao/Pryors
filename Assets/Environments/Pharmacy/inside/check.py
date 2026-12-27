"""Run in Blender background with a clean startup file. Writes only the local JSON report."""
import json
import math
import sys
from pathlib import Path
from collections import defaultdict, Counter
import itertools

import bpy
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"surfaces")]
sys.dont_write_bytecode=True
import inside

routes=json.loads((HERE/"boxes.json").read_text())
products=[]
def trace(f):
    def call(g,x,y,z,*args,**kwargs):
        if f.__name__=="bottle":
            h=args[0]
            w,d=h*.448,h*.448
        else:
            w,d,h=args[:3]
        products.append((g,x,y,z,w,d,h))
        return f(g,x,y,z,*args,**kwargs)
    return call

def bounds(objects):
    pts=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
    return [round(f(v[i] for v in pts),6) for f in (min,max) for i in range(3)]

def overlap(a,b,tolerance=.0006):
    return min(min(a[i+3],b[i+3])-max(a[i],b[i]) for i in range(3))>tolerance

def actual_clearance(objects, boxes):
    fixtures=defaultdict(list)
    for o in objects:
        if o.get("dynamic") and not o.get("offline_stock"):
            fixtures[o["fixture"]].append(o)
    dynamic={i:bounds(g) for i,g in sorted(fixtures.items())}
    assert sorted(dynamic)==list(range(7))
    assert abs(dynamic[0][5]-dynamic[4][2])<.0001
    assert dynamic[4][0]-dynamic[0][0]>.065 and dynamic[0][4]-dynamic[4][4]>.08
    assert all(not overlap(a,b) for a,b in itertools.combinations([*boxes,*dynamic.values()],2))
    assert all(not overlap(a,[-1.2,-4.31,0,1.2,-2.6,2.4]) for a in [*boxes,*dynamic.values()])
    assert all(-4.3<=v<=4.3 for b in [*boxes,*dynamic.values()] for v in b[0:2]+b[3:5])
    key={}
    for i,grp in sorted(fixtures.items()):
        cutoff=inside.FIXTURES[i]["model"]
        for ob in grp:
            part=ob.name.split(" ")[-1]
            if not (part.startswith("Door") or part.startswith("Drawer")): continue
            original=ob.matrix_basis.copy()
            for step in range(11):
                fraction=step/10
                if part.startswith("Door"):
                    sign=1 if part.endswith("Right") else -1
                    ob.matrix_basis=original@Matrix.Rotation(sign*math.pi/2*fraction,4,"Z")
                else:
                    travel={9:.272,15:.45,18:.36}[cutoff]
                    ob.matrix_basis=original@Matrix.Translation((-travel*fraction,0,0))
                bpy.context.view_layer.update()
                b=bounds([ob,*ob.children])
                assert all(not overlap(b,a) for j,a in dynamic.items() if j!=i),(i,part,b)
                assert all(not overlap(b,a) for a in boxes),(i,part,b)
            key[ob.name]=b
            ob.matrix_basis=original
    bpy.context.view_layer.update()
    return dynamic,key

def planar_faces(objects):
    byplane=defaultdict(list)
    near=defaultdict(int)
    eps=.0001
    for o in objects:
        if o.get("dynamic"): continue
        me=o.data
        for p in me.polygons:
            if len(p.vertices)!=4: continue
            pts=[o.matrix_world@me.vertices[i].co for i in p.vertices]
            mins=[min(v[i] for v in pts) for i in range(3)]
            maxs=[max(v[i] for v in pts) for i in range(3)]
            axis=next((i for i in range(3) if maxs[i]-mins[i]<.000001),None)
            if axis is None: continue
            normal=o.matrix_world.to_3x3()@p.normal
            key=(axis,round(mins[axis],5),normal[axis]>0.)
            x0,y0,x1,y1=[m[i] for m in (mins,maxs) for i in range(3) if i!=axis]
            for a,b,c,d,other in byplane[key]:
                if min(c,x1)-max(a,x0)>eps and min(d,y1)-max(b,y0)>eps:
                    near[(o.name,other,axis)]+=1
            byplane[key].append((x0,y0,x1,y1,o.name))
    return {str(k):v for k,v in near.items()}

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    inside.bottle=trace(inside.bottle)
    inside.carton=trace(inside.carton)
    objects=inside.build()
    sets=["dynamic" if ob.get("dynamic") else "fixed" for ob in objects]
    tris=Counter()
    for part,obj in zip(sets,objects):
        mesh=obj.data
        assert mesh.uv_layers.active and obj.active_material
        assert not mesh.validate(verbose=True),obj.name
        assert all(p.area>1e-10 for p in mesh.polygons),obj.name
        mesh.calc_tangents()
        assert all(loop.tangent.length>.95 for loop in mesh.loops),obj.name
        mesh.free_tangents()
        tris[part]+=sum(len(p.vertices)-2 for p in mesh.polygons)
    fixtures,open_poses=actual_clearance(objects,routes)
    anomalies=planar_faces(objects)
    print("OVERLAPS",anomalies)
    # Ray-test the support plane 0.3 millimetres beneath the product.
    deps=bpy.context.evaluated_depsgraph_get()
    errors=[]
    overlaps=[]
    placed=defaultdict(list)
    for g,x,y,z,w,d,h in products:
        local_box=(x-w/2,y-d/2,z,x+w/2,y+d/2,z+h)
        if any(overlap(local_box,b) for b in placed[g.name]): overlaps.append([g.name,x,y,z])
        placed[g.name].append(local_box)
        for i,j in [(0,0),(.38,.38),(.38,-.38),(-.38,.38),(-.38,-.38)]:
            v=g.origin+Matrix.Rotation(g.angle,3,"Z")@Vector((x+i*w,y+j*d,z+.00030))
            hit=bpy.context.scene.ray_cast(deps,v,Vector((0,0,-1)),distance=.0006)
            if not hit[0]:
                errors.append([g.name,x,y,z,i,j])
                break
    print("PRODUCTS",len(products),"UNSUPPORTED",len(errors),errors[:12],"OVERLAPS",len(overlaps),overlaps[:5])
    report=dict(mesh_objects=dict(Counter(sets)),triangles=tris,fixtures=fixtures,
                opened_bounds=open_poses,stock=dict(inside.COUNTS),support_checks=len(products)*5,
                missing_support=errors,intersecting_stock=overlaps,overlapping_faces=anomalies,
                bounds=bounds(objects),maps=[i.name for i in bpy.data.images])
    (HERE/"checks.json").write_text(json.dumps(report,indent=2))
    assert not errors and not overlaps and not anomalies
    print("SHOP CONTACT TESTS PASSED")

if __name__=="__main__":
    main()

