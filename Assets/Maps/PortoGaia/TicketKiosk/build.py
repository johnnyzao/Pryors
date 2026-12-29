"""Blender 4.5. Eight bays, shared trims, handcrafted reduction levels. Dimensions in cm."""
import bpy as b
from math import sin,cos,pi,hypot,atan2
from pathlib import Path
here=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
mat=b.data.materials.new('Kiosk')
mat.use_nodes=True
nodes=mat.node_tree.nodes
bs=nodes.get('Principled BSDF')
def link(a,k,c,i):
    mat.node_tree.links.new(a.outputs[k],c.inputs[i])
for j,key in enumerate(('Color','Normal','ORM')):
    t=nodes.new('ShaderNodeTexImage'); t.location=(-800,-j*300)
    t.image=b.data.images.load(str(here/f'T_Kiosk_{key}.png'))
    if j:t.image.colorspace_settings.name='Non-Color'
    if j==0:link(t,0,bs,'Base Color')
    if j==1:
        n=nodes.new('ShaderNodeNormalMap');n.location=(-380,-280)
        link(t,0,n,'Color');link(n,0,bs,'Normal')
    if j==2:
        n=nodes.new('ShaderNodeSeparateColor');n.location=(-380,-600)
        link(t,0,n,0);link(n,1,bs,'Roughness');link(n,2,bs,'Metallic')
def face(k,pts,uv=None):
    if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
    f.append(tuple(range(len(v),len(v)+len(pts))))
    v.extend(tuple(x*.01 for x in p) for p in pts)
    u.extend([((k%4+.022+.956*s)/4,1-(k//4+.978-.956*t)/4) for s,t in uv])
def ring(r,z):
    return [(r*cos(i*pi/4-pi/8)/cos(pi/8),r*sin(i*pi/4-pi/8)/cos(pi/8),z) for i in range(8)]
def shell(profile,k,close=False):
    for (r,z),(s,w) in zip(profile,profile[1:]):
        a=ring(r,z);g=ring(s,w)
        for i in range(8):
            j=(i+1)%8
            face(k,[a[i],a[j],g[j],g[i]],[(0,(z-profile[0][1])/max(1,profile[-1][1]-profile[0][1])),(1,(z-profile[0][1])/max(1,profile[-1][1]-profile[0][1])),(1,(w-profile[0][1])/max(1,profile[-1][1]-profile[0][1])),(0,(w-profile[0][1])/max(1,profile[-1][1]-profile[0][1]))])
    if close:
        for i in [0,-1]:
            pts=ring(*profile[i])
            if not i:pts.reverse()
            face(k,pts,[(.5+x/(2*profile[i][0]),.5+y/(2*profile[i][0])) for x,y,z in pts])
def point(r,x,z):
    return (r*cos(A)-x*sin(A),r*sin(A)+x*cos(A),z)
def block(k,r,x,z,w,h,d=2,a=0):
    q=[(x+i*cos(a)-j*sin(a),z+i*sin(a)+j*cos(a)) for i,j in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
    front=[point(r,*p) for p in q]
    back=[point(r-d,*p) for p in q]
    face(k,front)
    if d:
        for i in range(4):face(k if k<4 else 0,[back[i-1],back[i],front[i],front[i-1]])
        face(0,back[::-1])
def bar(k,r,x,z,y,w,t=3,d=3):
    block(k,r,(x+y)/2,(z+w)/2,hypot(y-x,w-z)+.35,t,d,atan2(w-z,y-x))
def frame(r,x,z,w,h,t=3,k=1):
    for s in (-1,1):
        block(k,r,x+s*w/2,z,t,h+t,3)
        block(k,r,x,z+s*h/2,w-t,t,3)
roof=[(147,278),(148,281),(146,284),(129,289),(104,301),(100,304),(100,332),(104,335),(104,339),(107,346),(109,357),(108,368),(105,379),(99,388),(90,396),(76,404),(58,411),(39,416),(32,421),(27,428),(26,435),(30,437),(37,443),(40,451),(40,458),(37,465),(31,470),(23,474),(23,478),(19,481),(15,482),(10,487),(7,495),(7,501),(10,503),(10,506),(6,509),(5,513),(.6,552)]
for lod in range(3):
    v=[];u=[];f=[]
    shell([(115,-9),(115,4),(113,7)],7,True)
    shell([(111,6),(111,97),(110,99),(110,246),(113,250),(115,278)],0,True)
    for z,r,h in [(8,114,4),(95,115,4),(99,116,3),(243,114,4),(272,119,5)]:
        shell([(r-5,z-2),(r,z),(r,z+h),(r-5,z+h+2)],1)
    profile=roof if lod==0 else [roof[j] for j in ([0,1,3,5,6,8,10,12,14,16,17,19,20,22,23,25,27,28,31,33,35,37,38] if lod==1 else [0,1,5,6,10,12,14,17,20,23,25,27,32,35,38])]
    shell(profile,6,True)
    for i in range(8):
        A=i*pi/4
        block(4+i%2,111.4,0,51,84,80,0)
        block(3,110.5,0,172,87,139,0)
        block(10+i%3,100.6,0,318,77,24,0)
        block(14,115.5,0,260,76,15,0)
        block(1,114,-45.5,174,6,143,6)
        block(1,113,-45.6,50,5,87,4)
        block(1,113,0,177,89,6,4)
        block(1,113,0,224,89,4,4)
        block(1,113,0,194,89,3,4)
        for s in (-1,1):
            block(1,113,s*23,211,4,60,4)
            bar(1,113,0,224,s*21,209)
            bar(1,113,0,194,s*21,209)
        service=i in (0,1,3,5,7)
        if service:
            block(15,111,0,138,39,66,0)
            block(13,111.5,0,137,32,44,0)
            block(1,127,0,105,66,4,18)
        else:
            block(13,111,0,139,44,58,0)
        if lod==2:continue
        frame(113,0,51,79,74,2.4)
        frame(113.5,0,42,64,47,2)
        block(1,114,0,76,76,4,4)
        frame(102,0,318,79,26,2)
        frame(118,0,260,78,17,2,0)
        for s in (-1,1):
            block(1,114,s*21,138,4,71,5)
            block(1,113,s*31.5,139,2,67,3)
            block(8,110.8,s*32,209,13,22,0)
            block(1,114,s*32,158,20,3,4)
            block(1,114,s*32,119,20,3,4)
            if service:
                block(13,114.4,s*32,137,12,23,0)
                block(2,115,s*32,159,15,1,1)
        for j in range(6):
            def arc(j):return (21*cos(j*pi/6),162+8*sin(j*pi/6))
            bar(1,114.5,*arc(j),*arc(j+1),3,5)
        for z,w in [(106,10),(234,10),(240,13)]:
            block(1,116,-45,z,w,4,8)
        if lod==0:
            for s in (-1,1):
                for z in [18,85]:block(2,114,s*37,z,1.3,1.3,1)
                block(2,114.1,s*24,210,.8,57,1)
                if service:bar(0,126,s*24,104,s*24,101,4,14)
            block(2,127.5,0,106,65,1,1)
            block(2,114,-45,174,1,117,1)
            block(1,115,-43,175,1.3,117,2)
            block(1,115,-47,175,1.3,117,2)
            A+=pi/8
            for (r,z),(s,w) in zip(roof[8:20],roof[9:21]):
                a=r/cos(pi/8);b1=s/cos(pi/8)
                for side in (-1,1):
                    q=[point(a,side*1.35,z),point(a+1.55,0,z),point(b1+1.55,0,w),point(b1,side*1.35,w)]
                    face(1,q if side<0 else q[::-1])
            for j in range(6):
                q=lambda j:point(121+23*sin(pi*j/12),1.9,248+31*(1-cos(pi*j/12)))
                p=lambda j:point(118+23*sin(pi*j/12),1.9,248+31*(1-cos(pi*j/12)))
                face(1,[p(j),p(j+1),q(j+1),q(j)])
                face(1,[(x+2.7*sin(A),y-2.7*cos(A),z) for x,y,z in [q(j),q(j+1),p(j+1),p(j)]])
            block(0,122,0,265,4,29,6)
    name='SM_TicketKiosk'+(f'_LOD{lod}' if lod else '')
    mesh=b.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update()
    assert len(mesh.loops)==len(u)
    uv=mesh.uv_layers.new(name='Trim')
    for loop,coord in zip(uv.data,u):loop.uv=coord
    obj=b.data.objects.new(name,mesh);b.context.collection.objects.link(obj)
    mesh.materials.append(mat)
    b.ops.object.select_all(action='DESELECT')
    obj.select_set(True);b.context.view_layer.objects.active=obj
    print(name,len(mesh.loop_triangles))
    b.ops.export_scene.fbx(filepath=str(here/(name+'.fbx')),use_selection=True,bake_anim=False,axis_forward='-Y',axis_up='Z',path_mode='RELATIVE')
    obj.hide_render=bool(lod);obj.hide_set(bool(lod))
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(here/'TicketKiosk.blend'),relative_remap=True)
