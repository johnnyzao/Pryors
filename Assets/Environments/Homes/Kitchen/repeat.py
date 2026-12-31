"""Adapt only the fitted kitchen inside copies of Second's three material groups."""
import bpy as b,bmesh
from pathlib import Path
root=Path(__file__).resolve().parent
for group,label in [('Third_SteelProps','ThirdFridge'),('ThirdWear_OldMarks','ThirdPatina'),('ThirdDetail_OldLitter','ThirdNote'),('BrickBay','BrickSplit')]:
 for lod in range(3):
  b.ops.wm.read_factory_settings(use_empty=True)
  src=(root/'bays' if group=='BrickBay' else root.parent/'Third/fbx')/f'SM_{group}_LOD{lod}.fbx'
  if not src.is_file():continue
  b.ops.import_scene.fbx(filepath=str(src),colors_type='LINEAR')
  o,=[o for o in b.context.scene.objects if o.type=='MESH']
  original=o.matrix_world.copy()
  bm=bmesh.new();bm.from_mesh(o.data);bm.transform(original)
  def center(f):return f.calc_center_median()*100
  def clone(faces):
   return [a for a in bmesh.ops.duplicate(bm,geom=list(faces))['geom'] if isinstance(a,bmesh.types.BMVert)]
  def verts(fs):return set(v for f in fs for v in f.verts)
  if group.startswith('Third'):
   fridge=[f for f in bm.faces if -2021<center(f).x<-1947 and 299<center(f).y<371 and -.2<center(f).z<186]
   for v in verts(fridge):
    v.co.y+=3.19
    if label=='ThirdNote':v.co.z-=.32
   print('SHIFT',label,lod,len(fridge))
   if label=='ThirdPatina':
    # Layer only intersecting paint chips. Keep the note and larger stains intact.
    layers=[]
    chips=[f for f in fridge if all(abs(v.co.x+19.538)<.00001 for v in f.verts)]
    while chips:
     group=set(chips.pop(0).verts)
     for f in chips[:]:
      if group.intersection(f.verts):
       group.update(f.verts)
       chips.remove(f)
     bounds=[(min(v.co[k] for v in group),max(v.co[k] for v in group)) for k in (1,2)]
     used={level for other,level in layers if all(a<d and c<b for (a,b),(c,d) in zip(bounds,other))}
     level=next(i for i in range(len(used)+1) if i not in used)
     layers.append((bounds,level))
     for v in group:v.co.x+=.001*level
  if label in ('ThirdFridge','BrickSplit'):
   if label=='ThirdFridge':
    front=[f for f in fridge if -1954.5<center(f).x<-1947 and 12<center(f).z<183]
    handle=[f for f in front if center(f).x>-1954.25 and 77<center(f).z<139]
   else:
    front=[f for f in bm.faces if 357<center(f).x<433 and 1794<center(f).y<1800.6 and 12<center(f).z<183]
    handle=[f for f in front if center(f).y<1800.45 and 77<center(f).z<139]
   slab=[f for f in front if max(v.co.z for v in f.verts)-min(v.co.z for v in f.verts)>1.55 and max(max(v.co[i] for v in f.verts)-min(v.co[i] for v in f.verts) for i in [0,1])>.5]
   if slab:
    # The simplified doors have different bounds. Share the same seam at every LOD.
    low=min(v.co.z for v in verts(slab))
    span=max(v.co.z for v in verts(slab))-low
    strip=bmesh.ops.duplicate(bm,geom=slab)["geom"]
    uv=bm.loops.layers.uv.active
    if handle and uv:
     shade=handle[0].loops[0][uv].uv.copy()
     for g in strip:
      if isinstance(g,bmesh.types.BMFace):
       for l in g.loops:l[uv].uv=shade+(l[uv].uv-shade)*.0001
    for v in strip:
     if isinstance(v,bmesh.types.BMVert):v.co.z=1.302+(v.co.z-low)*(.03/span)
    for v in clone(slab):v.co.z=1.332+(v.co.z-low)*(.479/span)
    for v in verts(slab):v.co.z=.139+(v.co.z-low)*(1.163/span)
   if handle:
    for v in clone(handle):v.co.z=1.38+(v.co.z-.78)*.54
    for v in verts(handle):v.co.z=.695+(v.co.z-.78)*.92
   print('FRIDGE',lod,len(slab),len(handle))
  bm.normal_update();bm.transform(original.inverted());bm.to_mesh(o.data);bm.free()
  b.ops.export_scene.fbx(filepath=str(root/'bays'/f'SM_{label}_LOD{lod}.fbx'),object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')
