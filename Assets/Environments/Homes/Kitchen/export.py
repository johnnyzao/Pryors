"""Run in Blender 4.5 from the project root. Export centimetre-accurate split pivots for the decoration importer."""
from pathlib import Path
import bpy as b,json,math
from mathutils import Vector
root=Path(__file__).resolve().parent
tiles=json.loads((root/'regions.json').read_text())
def collision(center,size):
    return {'centre_cm':center,'size_cm':size}
for asset in ('Cooker','Microwave','Extractor'):
    b.ops.wm.open_mainfile(filepath=str(root/'approved'/f'{asset}.blend'))
    b.context.view_layer.update()
    name='Home'+asset
    folder=root/asset
    (folder/'fbx').mkdir(parents=True,exist_ok=True)
    spec=json.loads((root/'approved/reference'/f'{asset}.json').read_text())
    pivot=spec['motions'].get('leaf',{}).get('pivot',[0,0,0])
    size=spec['size']
    if asset=='Extractor':size[2]=16.2
    body,door={
        'Cooker':(collision([28,0,45],[56,60,90]),collision([-1.5,0,25.7],[3,59.6,51.4])),
        'Microwave':(collision([16,0,14.5],[32,48,29]),collision([-.5,17.5,.5],[3,35.6,26.8])),
        'Extractor':(collision([23,0,8],[46,60,16]),None)}[asset]
    meshes={'':{'collision':[body]}}
    if door:meshes={'_Body':{'collision':[body]},'_Door':{'collision':[door]}}
    props=dict(id=name,content='Homes/Kitchen',family='HomeAppliances',sheet='..',size_cm=size,meshes=meshes,lod_screen=[1,.22,.075],pivot_cm=pivot)
    (folder/'prop.json').write_text(json.dumps(props,indent=2))
    studies=[o for o in b.context.scene.objects if o.type=='MESH']
    mat=b.data.materials.new('M_HomeAppliances')
    stats={}
    for suffix in meshes:
        moving=suffix=='_Door'
        for lod in range(3):
            points=[];faces=[];uvs=[]
            def face(positions,coords,k):
                x,y,w,h=tiles[k]
                faces.append(list(range(len(points),len(points)+len(positions)))[::-1])
                for p in positions:
                    a,c,z=p-(Vector(pivot)/100 if moving else Vector())
                    points.append((a,-c,z))
                uvs.extend([((x+w*u)/2048,1-(y+h*(1-v))/2048) for u,v in reversed(coords)])
            for o in studies:
                if bool(o.parent)!=moving:continue
                k=o.data.materials[0].name
                l,w,h=[round(v*100,3) for v in o.dimensions]
                x,y,z=[round(v*100,3) for v in o.matrix_world.translation]
                if lod and (max(l,w,h)<2.8 or (asset=='Cooker' and k=='Steel' and z<65 and (lod==2 or abs(y)>24 or (w<1 and round(y)%6!=1))) or (asset=='Microwave' and k=='Liner') or (asset=='Extractor' and k=='Steel' and z<.1)):continue
                if lod==2 and (k in ('Pearl','Key','Handle','Rubber') and max(l,w,h)<10 or k=='Liner' and max(l,w,h)<10 or k=='Iron' and z>89 or k=='Steel' and z==79):continue
                if lod and asset=='Cooker' and (z==79 and k=='Steel' or z==88.6 or z==72.1 or lod==1 and k=='Iron' and z>89):continue
                if lod and asset=='Microwave' and k in ('Steel','Liner'):continue
                if len(o.data.vertices)>8:
                    n=(10,6,5)[lod]
                    axis=0 if abs(h-w)<.001 and abs(l-w)>.001 else 2
                    axes=(1,2) if axis==0 else (0,1)
                    center=o.matrix_world.translation
                    radius=w/200
                    rings=[]
                    for side in (-1,1):
                        ring=[];coords=[]
                        for i in range(n):
                            a=i*math.tau/n;u=math.cos(a);v=math.sin(a);p=center.copy()
                            p[axis]+=side*(l if axis==0 else h)/200;p[axes[0]]+=radius*u;p[axes[1]]+=radius*v
                            ring.append(p);coords.append((.5+.49*u,.5+.49*v))
                        rings.append(ring)
                        if side==1 or (k=='Rubber' and not lod):face(ring[::side],coords[::side],k)
                    for i in range(n):
                        j=(i+1)%n
                        face([rings[0][i],rings[0][j],rings[1][j],rings[1][i]],[(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)],k)
                    continue
                for f in o.data.polygons:
                    normal=f.normal
                    if asset=='Cooker' and k=='Steel' and z<65 and not moving and abs(normal.z)<.9:continue
                    if asset=='Cooker' and k=='Iron' and z>89 and normal.z<.9:continue
                    if k=='Liner' and min(l,w,h)<.5 and max(l,w,h)<10 and normal[0 if l<w else 1]<.9:continue
                    if k=='Steel' and asset=='Extractor' and z<.1 and normal.z>-.9:continue
                    if lod and not moving and normal.x<-.9 and x<5:continue
                    if lod==2 and not moving and normal.z<-.9 and asset!='Extractor':continue
                    face([o.matrix_world@o.data.vertices[i].co for i in f.vertices],[o.data.uv_layers.active.data[i].uv[:] for i in f.loop_indices],o.data.materials[f.material_index].name)
            code=f'SM_{name}{suffix}_L{lod}'
            mesh=b.data.meshes.new(code);mesh.from_pydata(points,[],faces);mesh.materials.append(mat)
            uv=mesh.uv_layers.new()
            for a,v in zip(uv.data,uvs):a.uv=v
            ob=b.data.objects.new(code,mesh);b.context.scene.collection.objects.link(ob)
            b.ops.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
            b.ops.export_scene.fbx(filepath=str(folder/'fbx'/f'{code}.fbx'),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
            stats[code]=sum(len(p)-2 for p in faces)
    print(stats)
    (folder/'fbx/triangles.json').write_text(json.dumps(stats,indent=2))

