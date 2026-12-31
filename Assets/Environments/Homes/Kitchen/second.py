"""Adapt only the fitted kitchen inside copies of Second's material groups."""
import bpy as b,bmesh
from pathlib import Path
root=Path(__file__).resolve().parent
dest=root/'bays';dest.mkdir(exist_ok=True)
for group,label in [('Interior_SecondProps', 'SecondBay'), ('Joinery_RanchParts', 'SecondTrim'), ('Interior_SteelProps', 'SecondFridge'), ('Joinery_SecondGlass', 'SecondPane'), ('Joinery_SecondProps', 'SecondShutters'), ('House_RanchWall', 'SecondInside'), ('House_SecondSiding', 'SecondOutside')]:
 for lod in range(3):
  b.ops.wm.read_factory_settings(use_empty=True)
  src=root.parent/'Second/fbx'/f'SM_Second{group}_LOD{lod}.fbx'
  b.ops.import_scene.fbx(filepath=str(src),colors_type='LINEAR')
  o,=[o for o in b.context.scene.objects if o.type=='MESH']
  original=o.matrix_world.copy()
  bm=bmesh.new();bm.from_mesh(o.data);bm.transform(original)
  def center(f):return f.calc_center_median()*100
  def clone(faces):
   return [a for a in bmesh.ops.duplicate(bm,geom=list(faces))['geom'] if isinstance(a,bmesh.types.BMVert)]
  def verts(fs):return set(v for f in fs for v in f.verts)
  if label=='SecondBay':
   fs=[f for f in bm.faces if -1742<center(f).x<-1418 and 1023<center(f).y<1101 and 0<center(f).z<120]
   loose=[f for f in fs if center(f).y<1041.9 and center(f).z<85 and center(f).x<-1699]
   bmesh.ops.delete(bm,geom=loose,context='FACES')
   fs=[f for f in fs if f.is_valid]
   sink=[f for f in fs if center(f).z>90.15 and center(f).y<1097]
   panels=[f for f in fs if abs(center(f).y-1042)<.1 and 11<center(f).z<86]
   assert sink and panels,(label,lod)
   for v in verts(sink):v.co.x-=.70
   # Preserve two full-width double pairs on each half under the sink. Clone one two-door return.
   base=set(fs)-set(sink)
   copy=bmesh.ops.duplicate(bm,geom=list(base))['geom']
   layer=bm.loops.layers.uv.active
   for f in copy:
    if isinstance(f,bmesh.types.BMFace) and abs(center(f).y-1042)<.1 and 11<center(f).z<86:
     for l in f.loops:l[layer].uv.x=(4+300*(l.vert.co.x+17.4)/3.2)/1024
   for v in copy:
    if isinstance(v,bmesh.types.BMVert):v.co.x=-15.04+(v.co.x+17.41)*(.85/3.22)
   for v in verts(base)-verts(sink):v.co.x=-18.96+(v.co.x+17.41)*(3.32/3.22)
   print('BAY',lod,len(loose),len(sink),len(panels),max(v.co.x for v in verts(base)))
  elif label in ('SecondInside','SecondOutside','SecondPane','SecondTrim','SecondShutters'):
   # Fixed left reveal. Move the right jamb, its exterior shutter and the wall seam 92 cm left.
   count=0
   for v in bm.verts:
    x,y,z=v.co*100
    if not (1085<y<1160 and -1740<x<-1425):continue
    if label in ('SecondInside','SecondOutside'):
     if abs(x+1490)>.05:continue
     x=-1582
    elif not 90<z<240:continue
    elif label=='SecondShutters':
     if x<-1580:continue
     x-=92
    elif x>=-1496.1:x-=92
    elif x<=-1663.9:continue
    else:x=-1664+(x+1664)*76/168
    v.co.x=x/100
    count+=1
   print('WINDOW',label,lod,count)
  else:
   front=[f for f in bm.faces if -1373<center(f).x<-1297 and 1024<center(f).y<1030.2 and 12<center(f).z<183]
   handle=[f for f in front if center(f).y<1029.99 and 77<center(f).z<139 and center(f).x<-1360]
   slab=[f for f in front if max(v.co.z for v in f.verts)-min(v.co.z for v in f.verts)>1.55 and max(v.co.x for v in f.verts)-min(v.co.x for v in f.verts)>.5]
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
  b.ops.export_scene.fbx(filepath=str(dest/f'SM_{label}_LOD{lod}.fbx'),object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',colors_type='LINEAR')
