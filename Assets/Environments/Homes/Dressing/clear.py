"""Clear only the local room furniture replaced by approved models. Retain the kitchen's corrected bay."""
import bpy,bmesh,json
from pathlib import Path
H=Path.cwd()/'Assets/Environments/Homes'
D=Path(__file__).parent/'Clear'
D.mkdir(exist_ok=True)
targets={}
for house,names,regions in [
 ('Second',['SecondInterior_HouseFurniture','SecondFurnish_OldRoom','SecondInterior_RanchParts'],[(-672,-527,-702,-619,-1,220),(-991,-911,-622,-491,-1,103),(-759,-387,-316,-217,-1,94)]),
 ('Kitchen',['SecondBay'],[(-759,-387,-316,-217,-1,94),(-991,-911,-622,-491,-1,103)]),
 ('Third',['ThirdWear_HouseFurniture'],[(-1325,-1184,-1384,-1310,-2,225)]),
 ('Fourth',['FourthHouse_HomeBedroom'],[(-2068,-1997,-3835,-3662,-2,235)]),
 ('Kitchen',['BrickSplit'],[(-1528,-1456,-1467,-1336,-2,229)])]:
 for source in names:
  name='SM_Clear'+source
  for lod in range(3):
   bpy.ops.wm.read_factory_settings(use_empty=True)
   file=H/house/('bays' if house=='Kitchen' else 'fbx')/f'SM_{source}_LOD{lod}.fbx'
   bpy.ops.import_scene.fbx(filepath=str(file))
   gone=left=0
   for o in bpy.context.selected_objects:
    if o.type!='MESH':continue
    bm=bmesh.new();bm.from_mesh(o.data);kill=[]
    for f in bm.faces:
     p=o.matrix_world@f.calc_center_median();x,y,z=p.x*100,-p.y*100,p.z*100
     if any(a<x<b and c<y<d and e<z<f1 for a,b,c,d,e,f1 in regions):kill.append(f)
    gone+=len(kill)
    bmesh.ops.delete(bm,geom=kill,context='FACES');left+=len(bm.faces)
    bm.to_mesh(o.data);bm.free()
   print('CLEAR',source,lod,gone,left,flush=True)
   if lod==0:
    if not gone:break
    targets[name]=[house,source,bool(left)]
   if not left:continue
   bpy.ops.export_scene.fbx(filepath=str(D/f'{name}_LOD{lod}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
(D/'targets.json').write_text(json.dumps(targets,indent=2))
