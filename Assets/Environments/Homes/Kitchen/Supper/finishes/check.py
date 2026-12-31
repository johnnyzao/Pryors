import bpy as b, json, struct
from pathlib import Path
from mathutils import Vector
base=Path(__file__).parent
for name in ['Stew','Meter','Supper']:
 for ext in ['blend','glb']:
  p=base/(name+'.'+ext)
  if ext=='blend':
   b.ops.wm.open_mainfile(filepath=str(p))
   imgs=[i for i in b.data.images if i.source=='FILE' and i.users]
   assert imgs and all(i.packed_file for i in imgs),[i.name for i in imgs if not i.packed_file]
  else:
   data=p.read_bytes()
   assert data[:4]==b'glTF' and struct.unpack_from('<I',data,8)[0]==len(data)
   desc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
   assert desc['images'] and all('bufferView' in i for i in desc['images'])
   b.ops.wm.read_factory_settings(use_empty=True)
   b.ops.import_scene.gltf(filepath=str(p))
  objects=[o for o in b.context.scene.objects if o.type=='MESH']
  assert all(o.data.uv_layers and len(o.data.materials) for o in objects)
  pts=[o.matrix_world@Vector(p) for o in objects for p in o.bound_box]
  size=[round(100*(max(v[i] for v in pts)-min(v[i] for v in pts)),2) for i in range(3)]
  print('VERIFIED',name,ext,len(objects),size,p.stat().st_size)
