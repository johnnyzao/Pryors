from pathlib import Path
import bpy,json,sys,os
D=Path(__file__).resolve().parent
R=D.parents[1]
src=R/'Assets/Environments/Electronics'
sc=bpy.context.scene
site={'E1_RearApron','E1_Foundation','E1_FrontWalk','E1_PavingEnds'}
maps={}
boxes=json.loads((D/'SiteCollision.json').read_text())['shell_boxes_cm']
def offset(x,y):
    if abs(y)>10.55:return (0,-math.copysign(2.5,y))
    if abs(x)>10:return (math.copysign(3,x),0)
    return (math.copysign(1.3,x),-math.copysign(1.25,y) if abs(y)>5 else 0)
import math
for b in json.loads((src/'boxes.json').read_text())[18:]:
    x,y=offset((b[0]+b[3])/200,-(b[1]+b[4])/200)
    if b[0]==-1172.5:continue
    boxes.append([round(v+delta,4) for v,delta in zip(b,[x*100,-y*100,-4]*2)])
(D/'boxes.json').write_text(json.dumps(boxes))
for name in ['Hall','Ground']:
    def export_native():
        from collections import defaultdict
        import gzip,array
        chunks=defaultdict(lambda:array.array('f'))
        for o in sc.objects:
            if (o.name in site)!=(name=='Ground') or o.type!='MESH' or o.name.startswith(('Translated','Street ','CameraServer_')) or o.get('native_case') or o.get('study_only') or o.get('goods'):continue
            me=o.data;me.calc_loop_triangles()
            uv=me.uv_layers.active.data
            m=o.matrix_world; normal=m.inverted().transposed().to_3x3()
            for t in me.loop_triangles:
                slot=me.materials[t.material_index].name
                buf=chunks[slot,int(o.get('last_lod',2))]
                # A few small camera facets have contradictory corner normals in the source.
                face=t.normal
                use_face=slot=='M_Camera' and sum(face.dot(me.corner_normals[j].vector) for j in t.loops)<0
                for j in t.loops:
                    x,y,z=m@me.vertices[me.loops[j].vertex_index].co
                    nx,ny,nz=(normal@(face if use_face else me.corner_normals[j].vector)).normalized()
                    u,v=uv[j].uv
                    buf.extend((100*x,-100*y,100*z,nx,-ny,nz,u,1-v))
        chunks=dict(sorted(chunks.items()))
        with gzip.open(D/(name+'.bin.gz'),'wb',compresslevel=2) as f:
            for buf in chunks.values():f.write(buf.tobytes())
        manifest=dict(batches=[[k,l,len(b)//24] for (k,l),b in chunks.items()],maps={k:[str(Path(p).relative_to(R).as_posix()) if not Path(p).is_relative_to(D) else "tiles/"+Path(p).name for p in paths] for k,paths in maps.items()})
        (D/(name+'.json')).write_text(json.dumps(manifest,indent=2))
        print('ES_DATA',sum(len(b)//24 for b in chunks.values()),'triangles',len(boxes),'collision boxes')
    export_native()
