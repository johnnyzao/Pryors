"""Cut the actual editable host, preserving material islands and atlas UVs at every level."""
from pathlib import Path
from collections import defaultdict
import bpy
from mathutils import Vector
import court

HERE = Path(__file__).parent.resolve()
HOST = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())/'Assets/Environments/SerraPilar/SerraPilar.blend'
SLOTS = ('SP_SteelProps','SP_Granite','SP_Plaster','SP_Clay','SP_Limestone')


def split(loop, axis, at, sign):
    inside, outside = [], []
    for p,q in zip(loop[-1:]+loop,loop):
        a,b = (p[axis]-at)*sign, (q[axis]-at)*sign
        if a*b<0:
            t = a/(a-b)
            cut = tuple(x+t*(y-x) for x,y in zip(p,q))
            inside.append(cut)
            outside.append(cut)
        if b >= 0:
            inside.append(q)
        if b <= 0:
            outside.append(q)
    return inside, outside


def remove_box(loop, low, high):
    for i in range(3):
        if max(p[i] for p in loop) < low[i] or min(p[i] for p in loop) > high[i]:
            yield loop
            return
    for i in range(3):
        for at,sign in ((low[i],1),(high[i],-1)):
            if all((p[i]-at)*sign>=0 for p in loop):
                continue
            loop, rest = split(loop,i,at,sign)
            if len(rest)>=3:
                yield rest
            if len(loop)<3:
                return


def shell(body):
    """Subtract the volume including the base of the tower, then the two doors."""
    for face in body.polygons:
        loop=[]
        for i in reversed(list(face.loop_indices)):
            x,y,z = body.vertices[body.loops[i].vertex_index].co
            u,v = body.uv_layers.active.data[i].uv
            loop.append((round(x*100,3),round(-y*100,3),round(z*100,3),u,v))
        if all((x-860)**2+y*y<665.1**2 and z<=537.01 for x,y,z,*_ in loop):
            continue  # Former inner drum, colonnade, floor and roof
        for part in remove_box(loop,(court.X-court.HALF,-court.HALF,-25),
                               (court.X+court.HALF,court.HALF,court.ROOF)):
            for final in remove_box(part,(court.X-court.PORT,-1100,-25),
                                    (court.X+court.PORT,1100,court.HEAD)):
                if len({p[:3] for p in final})<3:
                    continue
                a=Vector(final[0][:3])
                area=sum((Vector(p[:3])-a).cross(Vector(q[:3])-a).length
                         for p,q in zip(final[1:],final[2:]))
                if area>.001:
                    yield face.material_index,final


def assemble(materials, build):
    with bpy.data.libraries.load(str(HOST)) as (ref,out):
        out.objects=[f'SM_SerraPilar_LOD{lod}' for lod in range(3)]
    result=[]
    for lod,source in enumerate(out.objects):
        group=bpy.data.collections.new(f'Pilar_L{lod}')
        bpy.context.scene.collection.children.link(group)
        old=source.data
        # The source contains one material per original FBX slot, including the
        # limestone region that the map overrides with its plaster finish.
        assert [m.name.split('.')[0] for m in old.materials]==list(SLOTS)
        verts,polys,indices,uvs=[],[],[],[]
        for index,face in shell(old):
            polys.append(list(range(len(verts),len(verts)+len(face))))
            verts.extend(p[:3] for p in face)
            uvs.extend(p[3:] for p in face)
            indices.append(index)
        mesh=bpy.data.meshes.new(f'Pilar_L{lod}')
        mesh.from_pydata(verts,[],polys)
        assert not mesh.validate(),lod
        for slot in old.materials:
            mesh.materials.append(slot)
        layer=mesh.uv_layers.new(name='Surface')
        for loop,uv in zip(layer.data,uvs):
            loop.uv=uv
        for poly,index in zip(mesh.polygons,indices):
            poly.material_index=index
        host=bpy.data.objects.new(mesh.name,mesh)
        host.scale.z=court.SCALE
        group.objects.link(host)
        mesh.calc_loop_triangles()
        level={name:[] for name in (*SLOTS,*materials)}
        build.buffers(host,level)
        # Original Blender UVs are converted to UE's texture V convention once.
        for key in SLOTS:
            data=level[key]
            data[7::8]=[round(1-v,5) for v in data[7::8]]
        interior={**materials,court.WALL:old.materials[2],court.TILE:old.materials[3]}
        parts=defaultdict(list)
        for part,key,loop in court.rooms(lod):
            parts[part].append((key,loop))
        for name,rows in parts.items():
            obj=build.part(group,f'{name}_L{lod}',rows,interior,court.SCALE)
            build.buffers(obj,level)
        assert all(level.values())
        print(f'Pilar L{lod}',{k:len(v)//24 for k,v in level.items()})
        result.append(level)
        group.hide_render=group.hide_viewport=lod!=0
    return dict(levels=result,boxes=court.contacts())
