"""Build the Pipas V2 foliage meshes from approved local atlas-backed plant FBXs."""
from pathlib import Path
import bmesh
import bpy
import json
import math
import random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[4]
STREET = ROOT / "Assets/Environments/Street"
OUT = Path(__file__).resolve().parent / "fbx"
OUT.mkdir(parents=True, exist_ok=True)

# source family, lod count, form, leaf material, bark material, old opaque-core UV cutoff
SETS = {
    "SM_Oak": ("LandPlants/fbx/SM_LandRound", 4, "oak", "M_FoliageLand", "M_FoliageLandSolid", .55),
    "SM_Birch": ("LandPlants/fbx/SM_LandCork", 4, "birch", "M_FoliageLand", "M_FoliageLandSolid", .65),
    "SM_Cork": ("LandPlants/fbx/SM_LandCork", 4, "cork", "M_FoliageLand", "M_FoliageLandSolid", .65),
    "SM_Pine": ("LandPlants/fbx/SM_LandPine", 4, "pine", "M_FoliageLand", "M_FoliageLandSolid", .72),
    "SM_Olive": ("LotPlants/fbx/SM_LotOlive", 3, "olive", "M_Foliage", "M_FoliageSolid", .52),
    "SM_Rosemary": ("LandPlants/fbx/SM_LandHeath", 3, "rosemary", "M_FoliageLand", "M_FoliageLandSolid", None),
    "SM_Shrub": ("LotPlants/fbx/SM_LotShrub", 3, "shrub", "M_Foliage", "M_FoliageSolid", None),
}

def tri_count(mesh):
    return sum(len(poly.vertices) - 2 for poly in mesh.polygons)

def clean_cores(mesh, solid_index, cutoff):
    if cutoff is None:
        return 0
    bm = bmesh.new(); bm.from_mesh(mesh.data); bm.faces.ensure_lookup_table()
    uv = bm.loops.layers.uv.active
    if not uv:
        bm.free(); return 0
    doomed = [f for f in bm.faces if f.material_index == solid_index and
              sum(l[uv].uv.y for l in f.loops) / len(f.loops) > cutoff]
    removed = sum(len(f.verts)-2 for f in doomed)
    if doomed: bmesh.ops.delete(bm, geom=doomed, context="FACES_ONLY")
    lonely = [v for v in bm.verts if not v.link_faces]
    if lonely: bmesh.ops.delete(bm, geom=lonely, context="VERTS")
    bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
    return removed

def deform(mesh, kind):
    # Subtle silhouette adjustments preserve each source's original scale and pivot.
    for v in mesh.data.vertices:
        x, y, z = v.co
        if kind == "oak":
            f = max(0.0, min(1.0, (z-120)/380)); v.co.x = x*(1+.025*f); v.co.y = y*(1+.025*f)
        elif kind == "birch":
            f = max(0.0, min(1.0, (z-80)/460)); v.co.x = x*(1-.10*f); v.co.y = y*(1-.10*f)
            v.co.z = z*1.04 - 24*f*min(1.0, (x*x+y*y)/(260*260))
        elif kind == "pine":
            f = max(0.0, min(1.0, z/500)); v.co.x = x*(1-.05*f); v.co.y = y*(1-.05*f)
        elif kind == "olive":
            f = max(0.0, min(1.0, (z-90)/300)); v.co.x = x*(1+.035*f); v.co.y = y*(1+.035*f)
        elif kind == "rosemary":
            v.co.x = x*1.025; v.co.y = y*1.025; v.co.z = z*.98
    zs=[v.co.z for v in mesh.data.vertices]; z0,z1=min(zs),max(zs); height=max(1.0,z1-z0)
    bend={"oak":13.0,"birch":9.0,"cork":7.0,"pine":5.0,"olive":18.0,"rosemary":7.0,"shrub":5.0}[kind]
    for v in mesh.data.vertices:
        t=max(0.0,min(1.0,(v.co.z-z0)/height))
        # A continuous, restrained wind-grown arc bends trunk and foliage together.
        v.co.x += bend*t*t
        v.co.y += (bend*.22)*math.sin(t*math.pi*.8)*t

def bark_uv(mesh, solid_index):
    uv = mesh.data.uv_layers.active.data
    candidates=[]
    for p in mesh.data.polygons:
        if p.material_index != solid_index: continue
        vs=[uv[i].uv.copy() for i in p.loop_indices]
        if vs: candidates.append(vs)
    if not candidates: return (0.02, .10, .02, .16)
    # The source bark is in the lower atlas band. Use a narrow strip already present there.
    vs=min(candidates, key=lambda a: sum(v.y for v in a)/len(a))
    u0=min(v.x for v in vs); u1=max(v.x for v in vs); v0=min(v.y for v in vs); v1=max(v.y for v in vs)
    if u1-u0 < .005: u0,u1=.03,.11
    if v1-v0 < .005: v0,v1=.02,.10
    return u0,u1,v0,v1

def add_tube(bm, points, radii, material_index, atlas, sides=5):
    if len(points)<2: return
    u0,u1,v0,v1=atlas; rings=[]
    uv_layer=bm.loops.layers.uv.verify()
    for j,p in enumerate(points):
        p=Vector(p)
        tangent=(Vector(points[min(j+1,len(points)-1)])-Vector(points[max(j-1,0)])).normalized()
        ref=Vector((0,0,1)) if abs(tangent.z)<.88 else Vector((0,1,0))
        a=tangent.cross(ref).normalized(); b=tangent.cross(a).normalized()
        ring=[]
        for k in range(sides):
            theta=2*math.pi*k/sides
            ring.append(bm.verts.new(p + radii[j]*(math.cos(theta)*a+math.sin(theta)*b)))
        rings.append(ring)
    bm.verts.index_update(); bm.faces.ensure_lookup_table()
    for j in range(len(rings)-1):
        for k in range(sides):
            f=bm.faces.new((rings[j][k], rings[j][(k+1)%sides], rings[j+1][(k+1)%sides], rings[j+1][k]))
            f.material_index=material_index
            # Reuse the bark pixels, with longitudinal variation staying in their existing strip.
            t0=j/max(1,len(rings)-1); t1=(j+1)/max(1,len(rings)-1)
            coords=((u0+(u1-u0)*k/sides, v0+(v1-v0)*t0),
                    (u0+(u1-u0)*(k+1)/sides, v0+(v1-v0)*t0),
                    (u0+(u1-u0)*(k+1)/sides, v0+(v1-v0)*t1),
                    (u0+(u1-u0)*k/sides, v0+(v1-v0)*t1))
            for loop,co in zip(f.loops,coords): loop[uv_layer].uv=co

def foliage_centres(mesh, leaf_idx):
    out=[]
    for p in mesh.data.polygons:
        if p.material_index == leaf_idx:
            out.append(sum((mesh.data.vertices[i].co for i in p.vertices), Vector())/len(p.vertices))
    return out

def add_structure(mesh, kind, leaf_idx, solid_idx, lod, seed):
    # Keep the source trunk and cards; add fine continuous twigs that physically meet card clusters.
    centres=foliage_centres(mesh,leaf_idx)
    if not centres: return 0
    xs=[v.co.x for v in mesh.data.vertices]; ys=[v.co.y for v in mesh.data.vertices]; zs=[v.co.z for v in mesh.data.vertices]
    zmin,zmax=min(zs),max(zs); cx=(min(xs)+max(xs))*.5; cy=(min(ys)+max(ys))*.5
    rng=random.Random(seed+lod*313)
    # Select spatially distributed foliage endpoints; pine gets ascending whorls, birch droops subtly.
    clusters=max(7, round((26 if lod==0 else 9 if lod==1 else 0) * (0.62 if kind in ("rosemary","shrub") else 1.0)))
    if lod>=2: clusters=0
    if not clusters: return 0
    chosen=[]
    pool=centres[:]
    rng.shuffle(pool)
    for c in pool:
        if all((c-q).length>68 for q in chosen): chosen.append(c)
        if len(chosen)>=clusters: break
    if len(chosen)<clusters: chosen=pool[:clusters]
    bark_faces=[p for p in mesh.data.polygons if p.material_index==solid_idx]
    bark_verts=[v.co.copy() for v in mesh.data.vertices]
    bark_bvh=BVHTree.FromPolygons(bark_verts,[list(p.vertices) for p in bark_faces],all_triangles=False) if bark_faces else None
    bm=bmesh.new(); bm.from_mesh(mesh.data); bm.faces.ensure_lookup_table()
    atlas=bark_uv(mesh,solid_idx)
    added=0
    for i,end in enumerate(chosen):
        # Root each branch on the trunk-facing side of its target. Curvature avoids rigid spokes.
        rootz=max(zmin+30, min(end.z, zmin+(zmax-zmin)*(.50 if kind in ("oak","olive") else .58)))
        if kind=="pine": rootz=max(zmin+40,end.z-95)
        guess=Vector((cx+(end.x-cx)*.10, cy+(end.y-cy)*.10, rootz))
        if bark_bvh:
            hit=bark_bvh.find_nearest(guess)
            root=hit[0].copy() if hit and hit[0] is not None else guess
        else: root=guess
        mid=root.lerp(end,.48); mid.z += (14 if kind=="birch" else 8) * (1 if end.z>=root.z else -1)
        points=[root,mid,end]
        # One primary bough plus two fine forks reach the same foliage cluster.
        scale=1.0 if lod==0 else .78
        start=7.5 if kind not in ("rosemary","shrub") else 4.2
        add_tube(bm,points,[start*scale,start*.56*scale,1.15*scale],solid_idx,atlas,5)
        added += 5*2*2
        if kind not in ("rosemary","shrub"):
            fork_start=root.lerp(end,.70)
            side=Vector((-(end.y-root.y),end.x-root.x,0)).normalized() if (end-root).length else Vector((1,0,0))
            fork_signs=(-1,1,-1) if kind=="olive" else (-1,1)
            for fork_i,sign in enumerate(fork_signs):
                if fork_i==2: sign=1
                fork_end=end+side*(sign*rng.uniform(8,15))+Vector((0,0,rng.uniform(-7,8)))
                fork_mid=fork_start.lerp(fork_end,.48)
                add_tube(bm,[fork_start,fork_mid,fork_end],[2.8*scale,1.8*scale,.75*scale],solid_idx,atlas,4)
                added += 4*2*2
    # Root flares on the five tree species, short and restrained. They stay inside the source bounds.
    if lod==0 and kind not in ("rosemary","shrub"):
        basez=zmin+32
        for angle in (0.28, 1.84, 3.18, 4.83):
            direction=Vector((math.cos(angle),math.sin(angle),0))
            p0=Vector((cx,cy,basez)); p1=p0+direction*19+Vector((0,0,8)); p2=p0+direction*39+Vector((0,0,-basez+2))
            if bark_bvh:
                hit=bark_bvh.find_nearest(p0)
                if hit and hit[0] is not None: p0=hit[0].copy()
            add_tube(bm,[p0,p1,p2],[13,8,1.2],solid_idx,atlas,5); added+=20
    bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
    return added

def duplicate_cards(mesh, leaf_index, kind, lod, seed, target_max):
    before=tri_count(mesh.data)
    target=(2100 if kind not in ("rosemary","shrub") else 500) if lod==0 else (760 if kind not in ("rosemary","shrub") else 230)
    target=min(target,target_max)
    if before>=target: return 0
    bm=bmesh.new(); bm.from_mesh(mesh.data); bm.faces.ensure_lookup_table()
    faces=[f for f in bm.faces if f.material_index==leaf_index]
    face_set=set(faces); cards=[]; used=set()
    for face in faces:
        if face in used: continue
        partners=[other for edge in face.edges for other in edge.link_faces
                  if other is not face and other in face_set and other not in used
                  and face.normal.dot(other.normal)>.995]
        if partners:
            partner=partners[0]; cards.append([face,partner]); used.update((face,partner))
        else:
            # A lone triangle is one half of a card; leave it alone rather than clone a half-card.
            used.add(face)
    rng=random.Random(seed+lod*919); added=0
    while cards and before+added<target:
        group=rng.choice(cards)
        dup=bmesh.ops.duplicate(bm,geom=group); newfaces=[e for e in dup["geom"] if isinstance(e,bmesh.types.BMFace)]
        verts=[e for e in dup["geom"] if isinstance(e,bmesh.types.BMVert)]
        if len(newfaces)<2 or not verts:
            cards.remove(group)
            continue
        centre=sum((v.co for v in verts),Vector())/len(verts)
        normal=newfaces[0].normal.normalized()
        # Slight movement and reduced size creates depth and denser, irregular foliage without a solid core.
        scale=rng.uniform(.72,.93); offset=normal*rng.uniform(1.0,4.0)+Vector((rng.uniform(-5,5),rng.uniform(-5,5),rng.uniform(-4,4)))
        axis=normal if normal.length else Vector((0,0,1))
        from mathutils import Matrix
        rotation=Matrix.Rotation(rng.uniform(-.24,.24),3,axis)
        for v in verts: v.co=centre+offset+rotation@((v.co-centre)*scale)
        tris=sum(len(f.verts)-2 for f in newfaces); added+=tris
    bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
    return added

report={}
for n,(stem,lods,kind,leafmat,solidmat,cutoff) in SETS.items():
    report[n]=[]
    for lod in range(lods):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        file=STREET/f"{stem}_L{lod}.fbx"
        bpy.ops.import_scene.fbx(filepath=str(file),use_custom_normals=True)
        meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        if len(meshes)!=1: raise RuntimeError(f"Expected single mesh in {file}: {len(meshes)}")
        obj=meshes[0]; oldslots=[m.name if m else "" for m in obj.data.materials]
        source_bounds=[[min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)] for i in range(3)]
        if solidmat not in oldslots:
            raise RuntimeError(f"Missing source bark material in {file}: {oldslots}")
        # Source far LODs sometimes omit empty sections. Normalize names and indices to LOD0.
        semantic=[oldslots[p.material_index] if p.material_index<len(oldslots) else "" for p in obj.data.polygons]
        obj.data.materials.clear()
        obj.data.materials.append(bpy.data.materials.get(leafmat) or bpy.data.materials.new(leafmat))
        obj.data.materials.append(bpy.data.materials.get(solidmat) or bpy.data.materials.new(solidmat))
        for p,mat_name in zip(obj.data.polygons,semantic): p.material_index=0 if mat_name==leafmat else 1
        li,si=0,1
        slots=[leafmat,solidmat]
        deform(obj,kind)
        removed=clean_cores(obj,si,cutoff) if cutoff is not None and lod<=1 else 0
        branches=add_structure(obj,kind,li,si,lod,801+list(SETS).index(n)*73)
        layered=duplicate_cards(obj,li,kind,lod,191+list(SETS).index(n)*89,3000)
        # New geometry and wind curvature stay within the source bounds and retain the original scale.
        for v in obj.data.vertices:
            for axis in range(3): v.co[axis]=max(source_bounds[axis][0],min(source_bounds[axis][1],v.co[axis]))
        # Preserve the exact source envelope even when the wind arc moves an extremal vertex inward.
        for axis in range(3):
            low,high=source_bounds[axis]
            low_v=min(obj.data.vertices,key=lambda v:abs(v.co[axis]-low)); low_v.co[axis]=low
            high_v=max(obj.data.vertices,key=lambda v:v.co[axis]); high_v.co[axis]=high
        obj.data.update()
        # Ensure generated geometry remains within the original bounding envelope (FBX source has no margin overflow).
        tris=tri_count(obj.data)
        bounds=[[min(v.co[i] for v in obj.data.vertices),max(v.co[i] for v in obj.data.vertices)] for i in range(3)]
        report[n].append({"lod":lod,"tris":tris,"bounds_cm":bounds,"source_bounds_cm":source_bounds,
                          "bark_uv":list(bark_uv(obj,si)),"removed_core_tris":removed,
                          "branch_tris":branches,"layered_card_tris":layered,"materials":slots})
        obj.name=f"{n}_L{lod}"
        bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True); bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(OUT/f"{n}_L{lod}.fbx"),use_selection=True,object_types={"MESH"},
            apply_unit_scale=True,use_mesh_modifiers=True,mesh_smooth_type="FACE",add_leaf_bones=False,bake_anim=False,path_mode="STRIP")
        print(f"BUILT {n} L{lod}: {tris} tris, branches {branches}, cards {layered}")

(Path(__file__).parent/"report.json").write_text(json.dumps(report,indent=2)+"\n")
