"""Shared electronics display meshes for Blender 4.5. Import and call place()."""
import bpy
import json
from pathlib import Path
from math import sin, cos, radians, pi
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
REGIONS=json.loads((HERE/'regions.json').read_text())
SIZES={
    'camera':(.15,.118,.10), 'speaker':(.24,.25,.40), 'receiver':(.43,.30,.13),
    'headphones':(.205,.145,.255), 'laptop':(.345,.285,.214), 'phone':(.09,.105,.18),
    'box':(.20,.11,.245), 'box2':(.16,.10,.19), 'box3':(.105,.06,.175),
    'console':(.255,.135,.135),'tower':(.30,.32,.68),
    'amplifier':(.43,.30,.13),'deck':(.43,.30,.13)}
def material():
    name='M_ElectronicsStock'
    if m:=bpy.data.materials.get(name):return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.use_backface_culling=True
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    def node(t,x,y):
        n=nodes.new('ShaderNode'+t)
        n.location=x,y
        return n
    def image(channel,y):
        n=node('TexImage',-840,y)
        n.image=bpy.data.images.load(str(HERE/f'T_Stock_{channel}.png'),check_existing=True)
        n.image.colorspace_settings.name='sRGB' if channel=='BaseColor' else 'Non-Color'
        return n.outputs[0]
    bs=nodes['Principled BSDF']
    link(image('BaseColor',370),bs.inputs['Base Color'])
    normal=node('NormalMap',-470,-300)
    link(image('Normal',-300),normal.inputs['Color'])
    link(normal.outputs[0],bs.inputs['Normal'])
    channels=node('SeparateColor',-475,40)
    link(image('ORM',40),channels.inputs[0])
    link(channels.outputs[1],bs.inputs['Roughness'])
    link(channels.outputs[2],bs.inputs['Metallic'])
    out=bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    if not out.interface.items_tree.get('Occlusion'):
        out.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    group=node('Group',-180,-460);group.node_tree=out
    link(channels.outputs[0],group.inputs['Occlusion'])
    return m

# Coordinates in millimetres. Each stock type produces just one mesh and one material.
Q=[(0,1),(1,1),(1,0),(0,0)]
class Part:
    def __init__(self,lod):
        self.lod=lod
        self.v=[];self.f=[];self.uv=[];self.n=[]
        self.transform=Matrix.Identity(4)
    def face(self,points,key,uv=Q,normals=None):
        if len(points)>4:
            for i in range(1,len(points)-1):
                triangle=(0,i,i+1)
                self.face([points[j] for j in triangle],key,[uv[j] for j in triangle])
            return
        pts=[self.transform@Vector(p) for p in points]
        if normals is None:
            n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
            normals=[n]*len(pts)
        else:
            normals=[(self.transform.to_3x3()@Vector(n)).normalized() for n in normals]
            # A lathed wall can return towards the camera body. Keep its radial normals facing out.
            if (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(normals[0])<0:
                pts.reverse()
                normals.reverse()
                uv=list(reversed(uv))
        x,y,w,h=REGIONS[key]
        self.f.append(list(range(len(self.v),len(self.v)+len(pts))))
        self.v.extend(pts);self.n.extend(normals)
        self.uv.extend([((x+a*w)/1024,1-(y+b*h)/1024) for a,b in uv])
    def box(self,x,y,z,w,d,h,key,front=None,top=None,back=None,c=0,taper=1):
        # Front and rear caps, chamfer in the XZ outline.
        a,b=w/2,h/2
        if self.lod:c=0
        if c:
            poly=[(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
        else:poly=[(-a,-b),(a,-b),(a,b),(-a,b)]
        def v(i,j):
            u,v=poly[i]
            return x+u*(taper if v>0 else 1),y+d*j/2,z+v
        uv=[(.5+u/w,.5-v/h) for u,v in poly]
        if (front or key)=='wood':uv=[(v,1-u) for u,v in uv]
        self.face([v(i,-1) for i in range(len(poly))],front or key,uv)
        self.face([v(i,1) for i in reversed(range(len(poly)))],back or key,[(1-a,b) for a,b in reversed(uv)])
        for i in range(len(poly)):
            up=poly[i][1]==b and poly[i-1][1]==b
            if up:
                self.face([v(i,-1),v(i-1,-1),v(i-1,1),v(i,1)],top or key)
            else:
                self.face([v(i-1,-1),v(i-1,1),v(i,1),v(i,-1)],key)
    def spin(self,x,y,z,rings,cap='black',n=16,axis='Y',bottom=None,stretch=1):
        # Each ring is (radius, displacement outwards, wall material to the next ring).
        def xyz(u,v,w):
            return {'Y':(u,-w,v),'Z':(u,v,w),'X':(w,u,v),'L':(-w,-u,v)}[axis]
        def point(r,t,i):
            a=2*pi*i/n
            p=xyz(r*cos(a),r*sin(a)*stretch,t)
            return x+p[0],y+p[1],z+p[2]
        def radial(i):
            return xyz(cos(i*pi*2/n),sin(i*pi*2/n)/stretch,0)
        def uv(i,r=1):
            return .5+.5*r*cos(i*pi*2/n),.5-.5*r*sin(i*pi*2/n)
        for (r,t,k),(R,T,_) in zip(rings,rings[1:]):
            for i in range(n):
                pts=(point(r,t,i),point(r,t,i+1),point(R,T,i+1),point(R,T,i))
                if abs(t-T)<.001 or k=='cone':
                    radius= rings[0][0] if k=='cone' else max(r,R)
                    self.face(pts,k,[uv(j,q/radius) for j,q in ((i,r),(i+1,r),(i+1,R),(i,R))])
                else:
                    self.face(pts,k,[(i/n,1),((i+1)/n,1),((i+1)/n,0),(i/n,0)],
                              [radial(i),radial(i+1),radial(i+1),radial(i)])
        for (first,mat) in ((False,cap),(True,bottom)):
            if not mat:continue
            r,t,_=rings[0 if first else -1]
            indices=list(reversed(range(n))) if first else range(n)
            ratio=r/rings[0][0] if mat=='cone' else 1
            self.face([point(r,t,i) for i in indices],mat,[uv(i,ratio) for i in indices])
    def cyl(self,x,y,z,r,d,key,cap=None,n=12,axis='Y',bottom=None):
        self.spin(x,y,z,[(r,0,key),(r,d,None)],cap or key,n,axis,bottom)
    def tilt(self,y,z,deg):
        self.transform=Matrix.Translation((0,y,z))@Matrix.Rotation(radians(deg),4,'X')
    def finish(self,name,kind):
        mesh=bpy.data.meshes.new(name)
        lo=Vector([min(p[k] for p in self.v) for k in range(3)])
        hi=Vector([max(p[k] for p in self.v) for k in range(3)])
        origin=Vector(((hi.x+lo.x)/2,(hi.y+lo.y)/2,lo.z))
        scale=[SIZES[kind][k]/(hi[k]-lo[k]) for k in range(3)]
        mesh.from_pydata([tuple((p[k]-origin[k])*scale[k] for k in range(3)) for p in self.v],[],self.f)
        mesh.materials.append(material())
        layer=mesh.uv_layers.new(name='UVMap')
        for i,uv in enumerate(self.uv):layer.data[i].uv=uv
        for p in mesh.polygons:p.use_smooth=True
        mesh.normals_split_custom_set(self.n)
        mesh.update()
        return mesh

def camera(p,L):
    b=p.box
    b(0,30,40,146,54,70,'leather',c=6)
    b(0,30,4,147,55,8,'silver',c=2)
    b(0,30,72,148,55,16,'silver',c=3)
    b(0,25,88,54,50,21,'silver',taper=.51)
    b(0,30,99,20,20,2,'black')
    if not L:
        b(0,54,82,29,10,16,'black',back='glass',c=3)
        b(0,53,36,117,10,49,'black',back='leather',c=2)
        b(0,0,42,63,7,67,'black',c=5)
        for sign in (-1,1):
            b(sign*74,13,62,4,9,7,'silver')
        p.cyl(50,13,80,6,5,'ink','turned',10,'Z')
        p.cyl(-44,3,44,5,4,'silver','rim',8)
    if L<2:
        for x in (-52,46):
            p.cyl(x,36,80,13,9,'rib','dial' if x<0 else 'turned',12 if not L else 8,'Z')
    if not L:
        rings=[(34,0,'silver'),(34,7,'turned'),(30,7,'barrel'),(30,24,'silver'),
               (32,24,'rib'),(32,43,'black'),(29,43,'black'),(29,56,'silver'),(28,57,'rim'),(24,57,'ink'),(22,54,None)]
    elif L==1:
        rings=[(34,0,'silver'),(34,8,'barrel'),(31,43,'black'),(29,57,None)]
    else:rings=[(32,0,'barrel'),(29,57,None)]
    p.spin(0,3,41,rings,'lens',(20,14,10)[L])
def tower(p,L):
    p.box(0,12,342,300,292,676,'wood',c=4)
    p.box(0,-138,342,297,12,673,'wood',c=3)
    p.box(0,6,3,278,273,6,'ink')
    for r,z in ((138,248),(73,465),(55,599)):
        if not L:profile=[(1,0,'black'),(1,8,'cone'),(.87,8,'cone'),(.78,14,'cone'),(.68,10,'cone'),(.29,2,'cone'),(.19,9,None)]
        elif L==1:profile=[(1,0,'black'),(1,8,'cone'),(.29,2,None)]
        else:profile=[(1,0,'black'),(1,8,None)]
        p.spin(0,-143,z,[(r*a,t,k) for a,t,k in profile],'cone',(22,16,10)[L])
def speaker(p,L):
    p.box(0,12,201,240,226,398,'wood',c=3)
    p.box(0,-105,201,225,12,383,'mesh',c=4)
    p.box(0,7,3,216,215,6,'ink')
    if not L:
        p.box(0,126,78,87,4,52,'dark',back='rear')
        p.box(0,-112,26,47,3,11,'bronze',front='silver')
    for radius,z in ((96,147),(52,315)):
        if L==0:
            rings=[(1,0,'rim'),(1,13,'cone'),(.9,13,'cone'),(.8,17,'cone'),(.69,12,'cone'),(.32,3,'cone'),(.23,10,None)]
        elif L==1:rings=[(1,0,'rim'),(1,13,'cone'),(.33,4,None)]
        else:rings=[(1,0,'rim'),(1,13,None)]
        p.spin(0,-110,z,[(radius*r,t,k) for r,t,k in rings],'cone',(22,16,10)[L])
def amplifier(p,L):
    receiver(p,L,'amplifier')
def deck(p,L):
    receiver(p,L,'deck')
def receiver(p,L,kind='receiver'):
    p.box(0,13,69,421,274,119,'dark',top='vent',back='rear',c=3)
    p.box(0,-129,69,430,12,122,'silver',front='tuner' if kind=='receiver' else 'silver',c=2)
    if L:
        p.box(0,12,5,380,230,10,'ink')
    else:
        for x in (-182,182):
            for y in (-97,112):p.cyl(x,y,0,19,11,'black','ink',8,'Z','rubber')
    if kind=='deck':
        p.box(-102,-137,72,178,6,86,'dark',front='silver',c=2)
        p.box(50,-137,74,136,6,68,'ink',front='glass',c=2)
        p.cyl(163,-134,72,24,16,'rib','turned',14 if not L else 18)
        if L<2:
            p.box(-102,-141,88,143,4,11,'ink')
            p.box(50,-141,58,120,4,7,'dark')
            for x in range(-164,-50,20):p.box(x,-142,44,12,7,8,'rim')
        return
    if kind=='amplifier':
        for i,x in enumerate((-138,-67,3,69,147)):
            if L==2 and i%2:continue
            p.cyl(x,-134,78,27 if i in (0,4) else 19,16,'silver','dial' if i in (0,4) else 'turned',16 if not L else 10)
            if L<2:p.cyl(x,-134,34,6,7,'rim','ink',8)
        return
    for i,u in enumerate((50,111,172,233,294,416)):
        if L==2 and i!=5:continue
        r=24 if i==5 else 13
        p.cyl((u/502-.5)*430,-134,35,r,17 if i==5 else 12,'silver','dial' if i==5 else 'turned',(16,10,8)[L])
    if L<2:p.cyl(159,-134,93,26,15,'rib','turned',16 if not L else 10)
def headphones(p,L):
    b=p.box
    b(0,0,5,124,145,10,'dark',c=4)
    b(0,30,121,13,13,226,'silver')
    b(0,1,234,43,76,10,'black',c=4)
    # Padded headband, extending downwards over both adjustment rails.
    steps=(16,10,6)[L]
    def band(i,o,s):
        t=i*pi/steps
        return (84+o)*cos(t),s*17,151+(95+o)*sin(t)
    for i in range(steps):
        j=i+1
        for s in (-1,1):
            verts=[band(i,-8,s),band(i,8,s),band(j,8,s),band(j,-8,s)]
            p.face(verts if s<0 else verts[::-1],'black')
            verts=[band(i,s*8,-1),band(i,s*8,1),band(j,s*8,1),band(j,s*8,-1)]
            p.face(verts if s>0 else verts[::-1],'leather')
    for s in (-1,1):
        b(84*s,0,136,15,34,41,'rib')
        if not L:b(84*s,0,131,12,37,8,'silver')
        if not L:
            rings=[(31,0,'leather'),(42,8,'leather'),(42,23,'black'),(39,26,'silver'),(39,30,'dark'),(34,42,'rim'),(26,46,None)]
        elif L==1:rings=[(34,0,'leather'),(41,19,'silver'),(40,23,'black'),(33,46,None)]
        else:rings=[(36,0,'leather'),(39,21,'black'),(33,46,None)]
        p.spin(s*56,0,83,rings,'rim',(16,10,8)[L],'X' if s>0 else 'L','mesh',1.22)
def laptop(p,L):
    p.box(0,-31,7,345,223,14,'dark',top='keys',c=3)
    if L<2:
        for s in (-1,1):
            p.box(s*114,73,15,54,15,8,'rim')
            if not L:
                p.box(s*172.5,26,7,1,46,5,'ink')
                p.box(s*172.5,-18,7,1,16,5,'ink')
    p.tilt(74,12,-18)
    p.box(0,0,105,344,8,210,'black',back='dark',c=5)
    p.box(0,-4,107,330,1.5,188,'glass',c=2)
    if not L:p.cyl(0,-3.9,205,2,1.3,'rim','lens',8)
def small(p,L,console):
    b=p.box
    b(0,0,4,130 if console else 90,135 if console else 105,8,'dark',c=3)
    b(0,5,29,61,23,46,'black',c=4)
    p.tilt(-26,12,-14)
    b(0,-1,-1,96 if console else 65,34,9,'dark',c=2)
    b(0,-16,5,56,5,14,'silver')
    if console:
        b(0,0,58,255,24,112,'dark',c=23)
        b(0,-12,58,175,3,108,'ink',c=5)
        b(0,-14,58,165,1.5,94,'glass',c=3)
        for s in (-1,1):
            p.cyl(105*s,-11,58-21*s,13,7,'ink','rim',12)
            if L<2:
                for dx,dz in ((0,9),(0,-9),(9,0),(-9,0)):
                    p.cyl(105*s+dx,-11,58+21*s+dz,4,4,'ink','pearl',8)
    else:
        b(0,0,82,78,10,161,'rim',c=9)
        b(0,-5,82,74,1.4,156,'glass',c=7)
        if L<2:
            b(0,-6,156,22,1,5,'ink',c=2)
            b(-20,6,140,28,4,34,'black',c=5)
            if not L:
                for z in (133,147):p.cyl(-23,9,z,5,2,'rim','lens',10)
def place(kind,x,y,z,yaw=0,lod=0):
    """Return one linked mesh object, base at xyz in metres. Front faces -Y, positive yaw CCW."""
    name='SM_Stock_'+kind.title()+'_LOD'+str(lod)
    mesh=bpy.data.meshes.get(name)
    if not mesh:
        p=Part(lod)
        if kind.startswith('box'):
            i=('box','box2','box3').index(kind)
            w,d,h=(1000*t for t in SIZES[kind])
            p.box(0,0,h/2,w,d,h,('paper','blue','green')[i],front='carton'+str(i),top='paper',c=1.5)
        elif kind in ('phone','console'):small(p,lod,kind=='console')
        else:{'speaker':speaker,'camera':camera,'laptop':laptop,'receiver':receiver,'headphones':headphones,
              'tower':tower,'deck':deck,'amplifier':amplifier}[kind](p,lod)
        mesh=p.finish(name,kind)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location=x,y,z
    obj.rotation_euler.z=radians(yaw)
    return obj
