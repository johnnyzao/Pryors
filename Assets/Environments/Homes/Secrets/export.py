"""Blender 4.5. Build the runtime meshes in centimetres, +X front, +Y right."""
from pathlib import Path
import math,json,bpy
from math import cos,sin,tau
D=Path(__file__).parent
def face(key,pts,uv=None):
    if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
    x,y,w,h=regions[key]
    faces.append(list(range(len(vs),len(vs)+len(pts))))
    vs.extend((a/100,-b/100,c/100) for a,b,c in reversed(pts))
    uvs.extend(((x+4+u*(w-8))/1024,1-(y+4+(1-v)*(h-8))/1024) for u,v in reversed(uv))
def card(key,x,y,z,w,h,ang=0,d=0):
    a=math.radians(ang)
    def p(i,j,t=0):return (x-t,y+i*cos(a)+j*sin(a),z+j*cos(a)-i*sin(a))
    q=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    front=[p(i,j) for i,j in q];face(key,front)
    if d:
        back=[p(i,j,d) for i,j in q]
        face(key,back[::-1])
        for i in range(4):face(key,[front[i-1],back[i-1],back[i],front[i]])
def lathe(key,profile,n):
    for j,((r,z),(r2,z2)) in enumerate(zip(profile,profile[1:])):
        def pt(i,r,z):return r*cos(tau*i/n),r*sin(tau*i/n),z
        for i in range(n):
            pts=[pt(i,r,z),pt(i+1,r,z),pt(i+1,r2,z2),pt(i,r2,z2)]
            if r==0 or r2==0:
                del pts[1 if not r else 2]
                uv=[(.5+.49*p[0]/max(r,r2),.5+.49*p[1]/max(r,r2)) for p in pts]
            else:
                def v(t):return (t-profile[0][1])/max(.01,max(a[1] for a in profile)-profile[0][1])
                uv=[(i/n,v(z)),((i+1)/n,v(z)),((i+1)/n,v(z2)),(i/n,v(z2))]
                if z==z2:uv=[(.5+.49*p[0]/max(r,r2),.5+.49*p[1]/max(r,r2)) for p in pts]
            face(key,pts,uv)
def build(part,l):
    if part=='Board':
        card('Cork',1.5,0,50,146,96,0,4.5)
        for k in (-1,1):
            card('Rail',3,k*73,50,100,4,90,6)
            card('Rail',3,0,50+k*48,142,4,0,6)
        for i,(y,z,a) in enumerate([(-52,72,-7),(-53,32,5),(52,68,6),(51,31,-9)]):
            card('Paper',1.66,y,z,24,28,a)
            card('Print'+str(i),1.81,y,z+1,20,18,a)
            if l<2:card('Steel',1.97,y,z+12,1.35,1.35,0,.32 if not l else 0)
        card('Plan',1.75,0,55,64,52)
        for y,z,w,h in [(-25,55,1,39),(25,55,1,39),(0,74,51,1),(0,36,51,1),(-6,63,1,22),(8,46,1,20),(-15,52,20,1),(17,57,16,1),(1,66,14,1)]:
            card('Ink',2.03 if w>h else 1.94,y,z,w,h)
        for y,z in [(-18,65),(15,45),(14,64)]:card('Cap' if 'Cap' in regions else 'Ink',2.25,y,z,2.4,2.4,45,.4 if not l else 0)
        for y in (-26,26):card('Ink',3,y,76.5,3,2,0,.55 if not l else 0)
    elif part=='Cover':
        card('Fold',0,0,-22.5,57,45,0,.12 if not l else 0)
    elif part=='Pleat':
        card('Paper',0,0,5.5,57,11,0,.14 if not l else 0)
        for z in [2.5,5.5,8.5]:card('Tape',.09,0,z,57,.35)
    elif part=='Jar':
        n=(20,12,8)[l]
        lathe('Glaze',[(0,0),(5,0),(5.5,.65),(5.5,13.2),(4.85,14.4),(4.85,16),(4.39,16),(4.39,14),(0,14)],n)
        lathe('Label',[(5.54,3.9),(5.54,11.7)],n)
        if l==0:
            for z in [14.75,15.37]:lathe('Glaze',[(4.85,z),(4.99,z+.12),(4.85,z+.24)],n)
        card('Wrap',2.1,0,15,6,1.7,0,4.2)
        card('Tape',2.16,0,15,1,1.7)
        for y,w,k in [(0,1,'Tape'),(-2.7,.45,'Paper'),(2.7,.45,'Paper')]:
            face('Wrap' if k=='Paper' else k,[(-2.1,y-w/2,15.91),(2.1,y-w/2,15.91),(2.1,y+w/2,15.91),(-2.1,y+w/2,15.91)])
    else:
        n=(24,12,8)[l]
        lathe('Cap',[(0,0),(5.9,0),(5.9,2.38),(5.68,2.6),(0,2.6)],n)
        if not l:lathe('Steel',[(5.91,.17),(5.91,.28)],n)
for name,parts,size in [('MissionBoard',['Board','Cover','Pleat'],[150,6,100]),('PantryJar',['Jar','Lid'],[11.8,11.8,18.6])]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dest=D/name;(dest/'fbx').mkdir(exist_ok=True)
    regions=json.loads((dest/'regions.json').read_text())
    mat=bpy.data.materials.new('M_Home'+name)
    spec=dict(id='Home'+name,family='Home'+name,content='Interiors/HomeSecrets',size_cm=size,meshes={})
    tris={}
    for part in parts:
        suffix='_'+part;meshname='SM_Home'+name+suffix
        boxes={'Board':([0,0,50],[6,150,100]),'Jar':([0,0,8],[11,11,16]),'Lid':([0,0,1.3],[11.8,11.8,2.6])}
        spec['meshes'][suffix]=dict(collision=[dict(centre_cm=boxes[part][0],size_cm=boxes[part][1])] if part in boxes else [])
        for l in range(3):
            vs=[];faces=[];uvs=[];build(part,l)
            tag=meshname+'_L'+str(l);m=bpy.data.meshes.new(tag);m.from_pydata(vs,[],faces);m.materials.append(mat)
            uv=m.uv_layers.new()
            for i,v in enumerate(uvs):uv.data[i].uv=v
            ob=bpy.data.objects.new(tag,m);bpy.context.scene.collection.objects.link(ob)
            bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
            bpy.ops.export_scene.fbx(filepath=str(dest/'fbx'/(tag+'.fbx')),use_selection=True,object_types={'MESH'},mesh_smooth_type='OFF',bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
            tris[tag]=sum(len(f)-2 for f in faces)
    (dest/'fbx/triangles.json').write_text(json.dumps(tris,indent=2))
    (dest/'prop.json').write_text(json.dumps(spec,indent=2))
    print(tris)
