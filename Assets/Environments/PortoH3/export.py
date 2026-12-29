"""Export fitted Blender geometry in local Unreal centimetres, preserving the shared cache actors."""
import bpy, json, gzip, struct
from pathlib import Path
from collections import defaultdict
D=Path(__file__).resolve().parent
src=D
bpy.ops.wm.open_mainfile(filepath=str(src/'H3_Fitted.blend'))
scene=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
doc=json.loads((src/'fitted.json').read_text())
boxes=[]
shell={v['name'] for v in doc['shell']}
for p in doc['shell']:
    key=p['name'].split('.')[0]
    if key not in ('WingFloor','CentralFloor','WingCeiling','CentralCeiling','EntryHeader','EntryWall','EntryJamb','WingPortal','Return','Pier','Spandrel','Lintel','Pane','Flank','SideWindow','Glass','Roof'):continue
    boxes.append([round(v*100,4) for v in p['xyz']+p['size']]+[p['pitch']*57.295779513])
for p in doc['fixtures']:
    if p['id'] in ('SmallSafe','DrawerChest'):continue
    lo,hi=p['bounds']
    boxes.append([round((a+b)*50,4) for a,b in zip(lo,hi)]+[round((b-a)*100,4) for a,b in zip(lo,hi)]+[0])
(D/'collision.json').write_text(json.dumps(boxes,indent=1))
slots={'Dock07_wall':'Wall','Dock07_ivory':'Trim','Dock07_stone':'Stone','Dock07_sidewalk':'Setts','Dock07_lamp':'Iron'}
for level in range(3):
    buffers=defaultdict(bytearray)
    for o in scene.objects:
        key=o.name.split('.')[0]
        if o.type!='MESH' or key in ('DrawerChest','SmallSafe','SafeBase'):continue
        if level and key.startswith('SM_DailyObjects'):continue
        if level==2 and o.name not in shell and not key.startswith(('SM_OakFloor','Sofa','Bed','Wardrobe','LivingSideboard')):continue
        if level==2 and key in ('Slat','Panel','Pipe'):continue
        obj=o.evaluated_get(deps) if not level else o
        data=obj.data
        data.calc_loop_triangles()
        uv=data.uv_layers.active
        world=obj.matrix_world
        normal=world.to_3x3().inverted().transposed()
        values=[]
        for mat in data.materials:
            name=mat.name.split('.')[0]
            slot=slots.get(name,name if name.startswith('M_') else 'Paint')
            bs=mat.node_tree.nodes.get('Principled BSDF')
            color=tuple(bs.inputs['Base Color'].default_value[:3])+(bs.inputs['Roughness'].default_value,)
            if slot=='Iron':slot='Paint';color=(.055,.046,.039,.49)
            values.append((buffers[slot],color if slot=='Paint' else None))
        for tri in data.loop_triangles:
            buf,paint=values[tri.material_index]
            pts=[world@data.vertices[i].co for i in tri.vertices]
            if key.startswith('SM_DailyObjects') and all(2.6<v.x<3.4 and 1.35<v.y<2.25 for v in pts):continue
            for v,li in zip(pts,tri.loops):
                n=(normal@data.corner_normals[li].vector).normalized()
                st=uv.data[li].uv if uv else (0,0)
                attr=paint or (st[0],1-st[1],0,0)
                buf.extend(struct.pack('<10f',-100*v.x,100*v.y,100*v.z,-n.x,n.y,n.z,*attr))
    print('H3',level,{k:len(v)//120 for k,v in buffers.items()},len(boxes),flush=True)
    with gzip.GzipFile(str(D/f'level{level}.gz'),'wb',mtime=0) as f:
        f.write((json.dumps({k:len(v) for k,v in buffers.items()})+'\n').encode())
        for b in buffers.values():f.write(b)

