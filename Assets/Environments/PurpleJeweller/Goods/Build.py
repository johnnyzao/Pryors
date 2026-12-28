"""Blender 4.5 metric source. Local coordinates in cm with -Y facing the customer."""
import bpy
import bmesh
import json
import math
import sys
from pathlib import Path
from math import sin, cos, pi, tau
from mathutils import Vector as V, Matrix

D=Path(__file__).resolve().parent
R=D.parents[3]
OUT=R/'output/PurpleJeweller/Goods'
REGIONS=json.loads((D/'regions.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
sc.unit_settings.scale_length=1
FAMILY='JewellerGoods'
PREFIX='SM_PJ_'

def make_material():
    m=bpy.data.materials.new('M_'+FAMILY)
    m.use_nodes=True
    m.use_backface_culling=True
    nt=m.node_tree
    b=nt.nodes['Principled BSDF']
    def tex(tag,x,y):
        t=nt.nodes.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(str(D/('T_'+FAMILY+'_'+tag+'.png')))
        t.image.colorspace_settings.name='sRGB' if tag=='BaseColor' else 'Non-Color'
        t.location=(x,y)
        return t.outputs[0]
    nt.links.new(tex('BaseColor',-750,500),b.inputs['Base Color'])
    s=nt.nodes.new('ShaderNodeSeparateColor')
    s.location=(-430,180)
    nt.links.new(tex('ORM',-750,180),s.inputs[0])
    nt.links.new(s.outputs[1],b.inputs['Roughness'])
    nt.links.new(s.outputs[2],b.inputs['Metallic'])
    n=nt.nodes.new('ShaderNodeNormalMap')
    n.location=(-430,-280)
    nt.links.new(tex('Normal',-750,-170),n.inputs['Color'])
    nt.links.new(n.outputs[0],b.inputs['Normal'])
    g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    gn=nt.nodes.new('ShaderNodeGroup')
    gn.node_tree=g
    gn.location=(-230,-500)
    nt.links.new(s.outputs[0],gn.inputs[0])
    return m

mat=make_material()
IDENTITY=Matrix.Identity(4)
def shift(p):
    return Matrix.Translation(V(p))
def rotate(degrees,axis='Z'):
    return Matrix.Rotation(math.radians(degrees),4,axis)
def rect(a=0,b=0,c=1,d=1):
    return [(a,b),(c,b),(c,d),(a,d)]

class Part:
    def __init__(self,lod):
        self.lod=lod
        self.faces=[]
        self.t=IDENTITY
    def add(self,part,p,yaw=0,scale=1,swap=None):
        mat=shift(p)@rotate(yaw)@Matrix.Scale(scale,4)
        for pts,reg,uv,smooth in part.faces:
            self.faces.append(([mat@q for q in pts],(swap or {}).get(reg,reg),uv,smooth))
    def face(self,points,reg,uv=None,smooth=False):
        if uv is None:
            uv=rect()[:len(points)]
        assert len(uv)==len(points)
        self.faces.append(([self.t@V(p) for p in points],reg,uv,smooth))
    def obj(self,name,fbx=False):
        verts,polys,coords,idx,flags=[],[],[],{},[]
        for pts,reg,uv,smooth in self.faces:
            x,y,w,h=REGIONS[reg]
            face=[]
            for q,(u,v) in zip(pts[::-1] if fbx else pts,uv[::-1] if fbx else uv):
                point=(q.x*.01,q.y*(-.01 if fbx else .01),q.z*.01)
                key=tuple(round(a,7) for a in point)
                if key not in idx:
                    idx[key]=len(verts)
                    verts.append(point)
                face.append(idx[key])
                coords.append(((x+u*w)/1024,1-(y+(1-v)*h)/1024))
            polys.append(face)
            flags.append(smooth)
        me=bpy.data.meshes.new(name)
        me.from_pydata(verts,[],polys)
        me.materials.append(mat)
        l=me.uv_layers.new(name='UVMap')
        for loop,coord in zip(l.data,coords):
            loop.uv=coord
        for p,s in zip(me.polygons,flags):
            p.use_smooth=s
        for e in me.edges:
            e.use_edge_sharp=False
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        assert not me.validate(verbose=True),name
        ob=bpy.data.objects.new(name,me)
        sc.collection.objects.link(ob)
        return ob

def circle(rx,ry,z,n):
    return [(rx*cos(tau*i/n),ry*sin(tau*i/n),z) for i in range(n)]
def octagon(x,y,c,z):
    return [(-x+c,-y,z),(x-c,-y,z),(x,-y+c,z),(x,y-c,z),
            (x-c,y,z),(-x+c,y,z),(-x,y-c,z),(-x,-y+c,z)]
def panel(m,ring,reg,up=True,smooth=False):
    a,b,c,d=min(p[0] for p in ring),min(p[1] for p in ring),max(p[0] for p in ring),max(p[1] for p in ring)
    ordered=ring if up else ring[::-1]
    m.face(ordered,reg,[((x-a)/(c-a),(y-b)/(d-b)) for x,y,z in ordered],smooth)
def sides(m,lo,hi,reg,smooth=False,v0=0,v1=1,wrap=True):
    n=len(lo)
    for i in range(n):
        j=(i+1)%n
        k=reg[i%len(reg)] if isinstance(reg,list) else reg
        uv=rect(i/n,v0,(i+1)/n,v1) if wrap else rect(0,v0,1,v1)
        m.face([lo[i],lo[j],hi[j],hi[i]],k,uv,smooth)
def cylinder(m,r,z0,z1,reg,n,cap=True):
    lo,hi=circle(r,r,z0,n),circle(r,r,z1,n)
    sides(m,lo,hi,reg,True)
    if cap:
        panel(m,hi,reg)
        panel(m,lo,reg,False)

def slab(m,w,d,z,h,reg,cut=.35,bevel=.12,top=None,bottom=True):
    r=[]
    for shrink,height in ([(bevel,0),(0,bevel),(0,h-bevel),(bevel,h)] if m.lod==0 and bevel>0 else [(0,0),(0,h)]):
        a,b=w/2-shrink,d/2-shrink
        ring=octagon(a,b,cut,height+z) if cut and m.lod==0 else [(x*a,y*b,height+z) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        if r:
            v0=(r[-1][0][2]-z)/h
            sides(m,r[-1],ring,reg,False,v0,height/h,False)
        r.append(ring)
    panel(m,r[-1],top or reg)
    if bottom and m.lod<2: panel(m,r[0],reg,False)

def base(m,w,d,h):
    slab(m,w,d,0,h,'walnut',.48,.18)
    if m.lod<2:
        a=m.t
        lo=h-.52
        for z in [lo]:
            if m.lod==0:
                inner=octagon(w/2+.03,d/2+.03,.5,z)
            else:
                inner=[(x*(w/2+.03),y*(d/2+.03),z) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            sides(m,inner,[(x,y,h-.34) for x,y,_ in inner],'gold')
        m.t=a

def watch(level):
    stand,m=Part(level),Part(level)
    n=(20,12,8)[level]
    base(stand,18,16,2.4)
    cylinder(stand,.82,2.38,6.46,'gold',(12,8,6)[level],False)
    if not level: cylinder(stand,1.08,2.4,2.68,'gold',12)
    z=10.4
    stand.t=shift((0,0,z))@rotate(90,'Y')
    r=4.15
    profile=[(-7.82,3.54),(-7.57,3.98),(-7.1,4.12),(-6.86,4.03),(-6.62,r),(6.62,r),(6.86,4.03),(7.1,4.12),(7.57,3.98),(7.82,3.54)]
    if level: profile=[(-7.82,3.68),(-7.35,r),(7.35,r),(7.82,3.68)] if level==1 else [(-7.82,r),(7.82,r)]
    rings=[circle(b,b,a,n) for a,b in profile]
    for i,(l,h) in enumerate(zip(rings,rings[1:])):
        sides(stand,l,h,'cream',True,(profile[i][0]+8)/16,(profile[i+1][0]+8)/16)
    panel(stand,rings[0],'cream',False)
    panel(stand,rings[-1],'cream')
    # Split the strap to either side of the foot and fit its ends into the case lugs.
    m.t=shift((0,0,z))@rotate(65,'X')
    def edge(a):
        return [(x,r*sin(a),r*cos(a)) for x,r in [(-1.30,4.06),(-1.30,4.47),(1.30,4.47),(1.30,4.06)]]
    for start,end in ((-1.72,-.44),(.44,tau-2.27)):
        steps=max(2,round((end-start)/tau*n))
        for i in range(steps):
            a=start+(end-start)*i/steps
            b=start+(end-start)*(i+1)/steps
            l,h=edge(a),edge(b)
            for k in ([0,1,2] if level<2 else [1]):
                # Repeat the embossing twice around the cuff.
                m.face([l[k],l[k+1],h[k+1],h[k]],'strap' if k==1 else 'walnut',rect(0,i/steps,1,(i+1)/steps),True)
    if not level: n=28
    rings=[circle(r,r,h,n) for r,h in ([(2.29,3.84),(2.62,4.24),(2.62,4.96),(2.45,5.13),(2.24,5.13),(2.18,5.03)] if level==0 else [(2.54,3.9),(2.54,5.08),(2.17,5.08)])]
    for i,(l,h) in enumerate(zip(rings,rings[1:])):
        sides(m,l,h,'gold',i==1 and not level)
    panel(m,rings[-1],'dial')
    panel(m,rings[0],'gold',False)
    origin=m.t
    if level<2:
        for x in (-1.47,1.47):
            for y in (-2.06,2.06):
                m.t=origin@shift((x,y,0))
                slab(m,.34,1.65,3.39,.95,'gold',.08,0)
        m.t=origin@shift((2.42,0,4.62))@rotate(90,'Y')
        cylinder(m,.38,0,.61,'gold',(12,6)[level])
    return stand,m

def necklace(level):
    stand,m=Part(level),Part(level)
    n=(20,16,8)[level]
    base(stand,21,19,2.4)
    profile=[(2.36,6.65,5.3),(2.72,7.23,5.9),(5.5,8.35,6.35),(17.2,13.2,7.3),
             (20.,14.,7.1),(22.1,13.45,6.74),(23.55,11.38,6.24),(25.3,8.05,5.75),
             (26.45,6.71,5.25),(28.2,6.05,4.95),(29.45,5.88,4.84),(30.,5.35,4.43)]
    if level:
        profile=[profile[i] for i in ([0,3,4,5,7,8,11] if level==1 else [0,4,5,7,11])]
    rings=[circle(x,y,z,n) for z,x,y in profile]
    for i,(l,h) in enumerate(zip(rings,rings[1:])):
        sides(stand,l,h,'velvet',True,profile[i][0]/30,profile[i+1][0]/30)
    panel(stand,rings[-1],'velvet')
    def dims(z):
        for (z1,x1,y1),(z2,x2,y2) in zip(profile,profile[1:]):
            if z1<=z<=z2:
                p=(z-z1)/(z2-z1)
                return x1+p*(x2-x1),y1+p*(y2-y1)
        raise ValueError(z)
    def link(z,angle):
        w,d=dims(z)
        a=math.radians(angle)
        return V(((w+.29)*sin(a),-(d+.29)*cos(a),z))
    # Front fall follows the velvet. The chain goes round the collar below its lip.
    fall=[(14,0),(14.55,5),(16.,12),(18.75,19),(21.5,25),(23.55,34),(24.65,46),
          (25.3,57),(25.72,72),(25.9,90),(25.96,110),(25.97,132),(25.98,155),(26.,180)]
    if level: fall=[fall[i] for i in ([0,2,4,5,7,8,9,11,13] if level==1 else [0,4,5,7,9,11,13])]
    path=[link(z,a) for z,a in fall]+[link(z,-a) for z,a in fall[-2:0:-1]]
    k=(7,5,3)[level]
    rope=[]
    for i,p in enumerate(path):
        direction=(path[(i+1)%len(path)]-path[i-1]).normalized()
        across=direction.cross(V((0,-1,.35))).normalized()
        up=direction.cross(across)
        rope.append([p+.375*(across*cos(tau*j/k)+up*sin(tau*j/k)) for j in range(k)])
    for i,l in enumerate(rope): sides(m,l,rope[(i+1)%len(rope)],'braid',True)
    m.t=shift((0,-7.08,10.05))@rotate(94,'X')
    def bezel(f,z): return octagon(f*2.08,f*2.67,f*.81,z)
    forms=[bezel(.96,-.41),bezel(1,.03),bezel(.95,.36),bezel(.80,.36),bezel(.715,.71),bezel(.5,.91)]
    for i,(l,h) in enumerate(zip(forms,forms[1:])):
        sides(m,l,h,['gold','gold','bead','emerald','emerald'][i],False,wrap=i!=2)
    panel(m,forms[0],'gold',False)
    panel(m,forms[-1],'emerald')
    # A tapered hanging bail captures the chain.
    l=[(-.25,2.5,-.05),(.25,2.5,-.05),(.25,2.5,.4),(-.25,2.5,.4)]
    h=[(-.57,4.43,-.65),(.57,4.43,-.65),(.57,4.43,.56),(-.57,4.43,.56)]
    sides(m,h,l,'gold')
    m.face(h[::-1],'gold')
    return stand,m

def stone(m,r,level):
    n=(12,8,6)[level]
    a=circle(r,r,0,n)
    b=[(r*.59*cos(tau*(i+.5)/n),r*.59*sin(tau*(i+.5)/n),r*.39) for i in range(n)]
    for i in range(n):
        j=(i+1)%n
        m.face([a[i],a[j],b[i]],'diamond',[(0,0),(1,0),(.5,1)])
        m.face([a[j],b[j],b[i]],'pearl' if i%2 else 'silver',[(.5,0),(1,1),(0,1)])
        if level<2:
            m.face([a[j],a[i],(0,0,-r*.55)],'diamond')
    panel(m,b,'diamond')

def diamonds(level):
    stand,m=Part(level),Part(level)
    base(stand,18,16,2.4)
    # Pitch by 24 degrees. The velvet slopes from 2.98 cm to 9.24 cm.
    dx,dy=8.35,7.1
    ring=octagon(dx,dy,.31,2.37)
    slope=math.tan(math.radians(24))
    surface=[(x,y,6.1+y*slope) for x,y,z in ring]
    sides(stand,ring,surface,'velvet',False,wrap=False)
    panel(stand,surface,'seats')
    for x,y,r in ((.22,.29,1.05),(.5,.29,1.53),(.78,.29,1.05),(.33,.69,1.05),(.67,.69,1.05)):
        Y=(1-2*y)*dy
        m.t=shift(((2*x-1)*dx,Y,6.1+Y*slope+.15))@rotate(24,'X')
        stone(m,r,level)
    return stand,m

def ringbox(level):
    stand,m=Part(level),Part(level)
    base(stand,10,9,2.7)
    if not level:
        slab(stand,9.23,7.94,2.695,.16,'gold',.43,0,bottom=False)
    for y in (-1.88,1.88):
        stand.t=shift((0,y,2.62))
        slab(stand,8.9,3.55,0,1.35,'velvet',.36,.42)
    a=shift((0,3.65,2.55))@rotate(73,'X')
    stand.t=a@shift((0,4.5,-.95))
    slab(stand,9.86,9,0,1.8,'walnut',.58,.22)
    slab(stand,8.8,7.8,1.79,.58,'cream',.45,.24)
    m.t=shift((0,0,3.5))@rotate(90,'X')
    n=(14,9,6)[level]
    band=[]
    for i in range(n+1):
        a=pi*i/n
        band.append([(r*cos(a),r*sin(a),h) for r,h in [(1.74,-.21),(1.74,.21),(1.45,.21),(1.45,-.21)]])
    for lo,hi in zip(band,band[1:]): sides(m,hi,lo,'gold',True)
    m.t=shift((0,0,5.3))@rotate(57,'X')
    cylinder(m,.54,-.27,.1,'gold',8)
    m.t=m.t@shift((0,0,.12))
    stone(m,.66,level)
    if not level:
        seat=m.t
        for i in range(4):
            m.t=seat@rotate(45+90*i)@shift((.58,0,0))
            cylinder(m,.079,-.18,.18,'gold',5)
    return stand,m

def make_tray(level,left,pairs):
    tray=Part(level)
    x=-175 if left else 175
    tray.t=shift((x,45,65.5))
    base(tray,101,39,2)
    slab(tray,99,37,2,.75,'cream',.3,.14,bottom=False)
    for i,kind in enumerate(('Watch','Ring') if left else ('Necklace','Diamonds')):
        for p in pairs[kind]:
            tray.add(p,(x+(-22 if not i else 22),45+(2 if not i else -2),68.25),
                     5 if i==0 else -6,.86 if kind=='Necklace' else 1)
    return tray

def window_goods(lod):
    # The shopfront and the wall displays face out through sealed panes. All share one material.
    m=Part(lod)
    def bust():
        p=Part(lod)
        n=(12,8,5)[lod]
        slab(p,21,17,0,2,'walnut',0,0,'gold')
        rings=[circle(x,y,z,n) for z,x,y in [(2,7,5.4),(19,14,7),(22,13,6.6),(25,7,5.9),(29,5.6,4.6)]]
        for lo,hi in zip(rings,rings[1:]): sides(p,lo,hi,'velvet',True)
        panel(p,rings[-1],'velvet')
        for s in (-1,1):
            t=[(.43*s,-7.4,11),(5.5*s,-6.8,19),(8*s,-5.7,23),(6.1*s,-3.9,25.9)]
            if lod==2: t=[t[0],t[2],t[3]]
            for a,b in zip(t,t[1:]):
                q=[(x+i,y,z) for (x,y,z),i in zip((a,a,b,b),(-.42,.42,.42,-.42))]
                p.face(q,'braid' if lod==0 else 'gold')
        p.t=shift((0,-7.13,10))@rotate(90,'X')
        slab(p,4.2,5.7,0,.54,'gold',.75,0)
        slab(p,3.55,4.9,.54,.35,'emerald',.62,0,bottom=False)
        return p
    def bracelets():
        p=Part(lod)
        slab(p,28,12,0,1.8,'walnut',0,0,'gold')
        cylinder(p,1.,1.8,6.9,'gold',6,False)
        p.t=shift((0,0,9))@rotate(90,'Y')
        cylinder(p,3.86,-13.5,13.5,'cream',(10,8,6)[lod])
        for j in ((-9,-5,4,8) if lod<2 else (-8,7)):
            cylinder(p,4.1,j,j+1.6,'gold' if j!=-5 else 'silver',(10,8,6)[lod],False)
        return p
    def cases():
        p=Part(lod)
        slab(p,31,16,0,2.1,'walnut',0,0,'cream')
        for x in (-9,0,9):
            p.t=shift((x,0,2.1))
            slab(p,8.35,8.3,0,4.7,'velvet',.36,0,'velvet')
            if lod<2: slab(p,8.42,8.37,2.7,.25,'gold',.36,0)
        return p
    forms=[bust(),bracelets(),cases()]
    for side in (-1,1):
        for wall in (False,True):
            # Two-sided composition. Clear of the central slider and counter paths.
            C=shift((401*side,-95,84) if wall else (247*side,-419,76))@rotate(-90*side if wall else 0)
            for i,kind in enumerate(([2,0,1,0,2,1,0,1,2] if wall else [1,0,2,0,1,0,2])):
                k=i-(4 if wall else 3)
                off=k*(42 if wall else 39)
                g=(i+(1 if side<0 else 0)+int(wall))%4
                swap=({'emerald':'garnet','cream':'velvet','velvet':'cream'},{'emerald':'sapphire','gold':'silver'},
                      {'emerald':'pearl','velvet':'cream'},{})[g]
                y=(2 if wall else 7) if kind==0 else -3
                h=(3,8,13,6)[g] if wall else (2,9,17,10)[g]
                if not wall and not i%2: h=2
                m.t=C@shift((off,y,0))
                slab(m,35,23,0,h,'walnut',0,0,'cream' if side>0 else 'velvet')
                m.t=IDENTITY
                m.add(forms[kind],C@V((off,y,h)),(-90*side if wall else 0)-k*2,1,swap)
    return m

positions={'Watch':(-60,369,99),'Necklace':(0,378,99),'Diamonds':(60,369,99)}
report={}
def export(part,key,lod,where):
    name=PREFIX+key
    ref=name+'_L'+str(lod)
    obj=part.obj(ref+'_UE',True)
    pts=[v.co for v in obj.data.vertices]
    report[ref]=dict(tris=sum(len(p.vertices)-2 for p in obj.data.polygons),
                     lo=[round(min(v[i]*(100 if i!=1 else -100) for v in pts),4) for i in range(3)],
                     hi=[round(max(v[i]*(100 if i!=1 else -100) for v in pts),4) for i in range(3)])
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(D/'fbx'/(ref+'.fbx')),use_selection=True,object_types={'MESH'},
                             use_tspace=False,add_leaf_bones=False,mesh_smooth_type='OFF',
                             bake_anim=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE')
    bpy.data.objects.remove(obj,do_unlink=True)
    obj=part.obj(name+'_LOD'+str(lod))
    obj.location=V(where)*.01
    return obj

def build():
    (D/'fbx').mkdir(exist_ok=True)
    for lod in range(3):
        pairs={key:fn(lod) for key,fn in zip(['Watch','Necklace','Diamonds','Ring'],[watch,necklace,diamonds,ringbox])}
        obs=[]
        for key,p in positions.items():
            for kind,part in zip(('Stand',''),pairs[key]):
                obs.append(export(part,key+kind,lod,p))
        for left,tip in zip((True,False),('LeftTray','RightTray')):
            obs.append(export(make_tray(lod,left,pairs),tip,lod,(0,0,0)))
        obs.append(export(window_goods(lod),'Dressing',lod,(0,0,0)))
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active=obs[0]
        bpy.ops.export_scene.gltf(filepath=str(D/f'SM_PJ_LOD{lod}.glb'),use_selection=True,export_tangents=True,export_image_format='AUTO')
        for o in obs:
            o.hide_render=lod>0
            o.hide_set(lod>0)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(D/'Goods.blend'))
    (D/'fbx/geometry.json').write_text(json.dumps(report,indent=2))
    bounds=[]
    for key,f in report.items():
        if not key.endswith('_L0'): continue
        where=positions.get(key[len(PREFIX):-3].removesuffix('Stand'),(0,0,0))
        bounds.append([[x+p for x,p in zip(f[k],where)] for k in ('lo','hi')])
    (D/'prop.json').write_text(json.dumps(dict(id='PJ',family=FAMILY,content='PurpleJeweller/Goods',
        size_cm=[round(max(b[1][i] for b in bounds)-min(b[0][i] for b in bounds),3) for i in [1,0,2]],
        mount='counter',budget=16500),indent=2))
    print('GOODS TOTALS',[(k,v['tris']) for k,v in report.items()])

if __name__=='__main__': build()
