"""Bolhão hall at district scale. Architectural coordinates remain local metres.
Retail goods and stair risers use real dimensions independently of the shell.
Adapted from the project Bolhao/build.py workshop.
"""
import bpy, math, random
from math import sin, cos, pi, tau
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parent
project = next(parent for parent in root.parents if (parent/'Pryors.uproject').is_file())
assets = project/'Assets'
source = assets/'Maps/PortoGaia/Bolhao'
sx,sy,sz=2.24,2.14,1.72
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
rng = random.Random(2507)
import json, sys
C,L,G,P,I,S,W,H,T,A,R,V,O,B = range(14)
bindings=json.loads((source/'materials.json').read_bytes())
names=list(bindings)
materials=[]
for name,base,tint in zip(names,'wall ivory stone stone lamp gate glass glass ochre ivory wall wall wall steel'.split(),
    [(.95,.83,.62),(.96,.93,.84),(.62,.60,.56),(.83,.82,.78),(.32,.33,.31),(.23,.27,.31),(.4,.6,.7),(.85,.96,1),(.48,.28,.14),(.95,.94,.9),(.62,.037,.018),(.16,.3,.046),(.9,.35,.03),(.69,.45,.17)]):
    mat = bpy.data.materials.new(name)
    materials.append(mat)
    mat.diffuse_color = (*tint,1)
    mat.use_nodes = True
    nodes,link = mat.node_tree.nodes,mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    if name=='Canopy':
        shader.inputs['Transmission Weight'].default_value=.88
        shader.inputs['IOR'].default_value=1.47
    def tex(channel,y):
        node=nodes.new('ShaderNodeTexImage')
        path=assets/'Shared'/'Materials'/'Dock07'/base/f'{base}_{channel}.png'
        node.image=bpy.data.images.load(str(path),check_existing=True)
        if channel!='basecolor': node.image.colorspace_settings.name='Non-Color'
        node.location=(-900,y)
        return node.outputs[0]
    mix=nodes.new('ShaderNodeMixRGB')
    mix.location=(-400,350)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(*tint,1)
    link(tex('basecolor',350),mix.inputs[1])
    link(mix.outputs[0],shader.inputs['Base Color'])
    normal=nodes.new('ShaderNodeNormalMap')
    normal.location=(-400,-300)
    link(tex('normal',-300),normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])
    split=nodes.new('ShaderNodeSeparateColor')
    split.location=(-400,0)
    link(tex('orm',0),split.inputs[0])
    link(split.outputs[1],shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])
    if name=='Canopy':
        # The glass base is opaque by design. Thin sheets admit daylight.
        transparent=nodes.new('ShaderNodeBsdfTransparent')
        transparent.location=(20,-450)
        transparent.inputs['Color'].default_value=(.94,.97,.99,1)
        glazing=nodes.new('ShaderNodeMixShader')
        glazing.location=(375,140)
        glazing.inputs[0].default_value=.86
        link(shader.outputs[0],glazing.inputs[1])
        link(transparent.outputs[0],glazing.inputs[2])
        link(glazing.outputs[0],nodes['Material Output'].inputs['Surface'])

verts,faces,slots,hulls=[],[],[],[]
frame=None
def part(m,v,f):
    if frame is not None:
        tx,ty,tz=frame
        v=[(tx+x/sx,ty+y/sy,tz+z/sz) for x,y,z in v]
    if m is None:
        hulls.append((v,f))
        return
    offset=len(verts)
    verts.extend(v)
    faces.extend(tuple(offset+i for i in face) for face in f)
    slots.extend([m]*len(f))
def loft(m,rings):
    n=len(rings[0])
    f=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    for j in range(len(rings)-1):
        for i in range(n):
            a,b=j*n+i,j*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    part(m,sum(rings,[]),f)
def slab(m,xy,z,h):
    loft(m,[[(x,y,k) for x,y in xy] for k in (z,h)])
def box(m,x,y,z,a,b,c,bevel=0):
    def layer(k,d):
        return [(x+u*(a/2-d),y+v*(b/2-d),k) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    layers=[layer(z-c/2,0),layer(z+c/2-bevel,0)]
    if bevel: layers.append(layer(z+c/2,bevel))
    loft(m,layers)
def rod(m,a,b,r,n=8):
    axis=(Vector(b)-Vector(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    loft(m,[[tuple(Vector(p)+r*(cos(i*tau/n)*u+sin(i*tau/n)*v)) for i in range(n)] for p in (a,b)])
X=0
def ring(r,z,n=32,x=X,y=0):
    return [(x+r*cos((i+.5)*tau/n),y+r*sin((i+.5)*tau/n),z) for i in range(n)]
def turn(m,profile,n=32,x=X,y=0):
    loft(m,[ring(r,z,n,x,y) for z,r in profile])


# Building shell in local Unreal axes, +Y towards the street.
def solid(m,*dims):
    box(m,*dims)
    box(None,*dims)
def spandrel(x,y,z,r,d,top):
    for j in range(18):
        a,b=j*pi/18,(j+1)*pi/18
        def piece(m,ri,ro,depth):
            points=[(x+ri*cos(a),z+ri*sin(a)),(x+ri*cos(b),z+ri*sin(b))]
            points+=([(x+r*cos(b),top),(x+r*cos(a),top)] if ro is None else
                     [(x+ro*cos(b),z+ro*sin(b)),(x+ro*cos(a),z+ro*sin(a))])
            loft(m,[[(u,k,v) for u,v in points] for k in (y-depth/2,y+depth/2)])
        piece(C,r,None,d)
        piece(L,r-.012,r+.26,d+.25)
        piece(G,r+.25,r+.31,d+.17)
def rail(x,y,u,v,z,h=1.03,guard=True):
    h/=sz
    dx,dy=u-x,v-y
    length=math.hypot(dx,dy)
    count=round(length/.165)
    if guard: box(None,(x+u)/2,(y+v)/2,z+h/2,abs(dx)+.065,abs(dy)+.065,h)
    for k in (.09/sz,.77/sz,h):
        box(I,(x+u)/2,(y+v)/2,z+k,abs(dx)+.052,abs(dy)+.052,.052 if k==h else .028)
    for i in range(count+1):
        p,q=x+dx*i/count,y+dy*i/count
        r=.047 if i%7==0 else .019
        box(I,p,q,z+h/2,r,r,h)
        if i%7==0: box(B,p,q,z+h+.027,.067,.067,.055)
solid(P,0,0,-.09,31.8,18.65,.18)
for sign in (-1,1):
    y=sign*9.15
    for side in (-1,1):
        solid(C,side*9.05,y,3.575,13.7,.4,7.15)
    spandrel(0,y,2.77,2.2,.4,5.25)
    box(None,0,y,5.77,4.4,.4,4.75)
    rail(-2.2,sign*8.92,2.2,sign*8.92,3.6,.96,False)
    box(C,0,y,6.675,4.4,.4,2.85)
    # Rusticated entrance piers, cornice and parapet.
    for side in (-1,1):
        for j in range(9): box(G,side*2.39,y,.155+j*.31,.44,.68,.302,.018)
        for x in (2.83,3.47):
            box(L,side*x,y,4.06,.43,.81,8)
            for k,w,h in [(.42,.64,.84),(1,.57,.17),(6.72,.59,.22),(7.7,.64,.31)]:
                box(G if k<1 else L,side*x,y,k,w,.94,h,.023)
    for k,w,h in [(5.48,5.1,.17),(6.49,5.15,.12),(7.78,7.75,.2),(8.1,7.92,.17)]:
        box(L,0,y,k,w,.94,h,.025)
    box(L,0,y,5.98,4.98,.49,.87)
    for j in range(-9,10): box(L,j*.38,y,7.55,.19,.72,.24,.02)
    for side in (-1,1):
        rod(L,(0,y,8.93),(side*3.94,y,8.15),.17,8)
        rod(G,(0,y,8.73),(side*3.75,y,8),.07,6)
    loft(C,[[(-3.85,k,8.08),(0,k,8.88),(3.85,k,8.08)] for k in (y-.25,y+.25)])
    for k,r in [(8.49,.284),(8.51,.19)]:
        rod(G if r>.2 else L,(0,y-sign*.31,k),(0,y+sign*(.31 if r>.2 else .33),k),r,16)
    # Arcaded wings and side elevations.
    solid(C,sign*15.7,0,3.56,.4,17.92,7.12)
    for end in (False,True):
        def trim(m,x,d,z,w,b,h):
            if end: box(m,sign*(15.7+d),x,z,b,w,h)
            else: box(m,x,sign*(9.15+d),z,w,b,h)
        for s in ((0,) if end else (-1,1)):
            c,width=(0,18.34) if end else (s*9.05,13.69)
            for z,d,t,h,m in [(.35,.03,.52,.7,G),(.73,.03,.6,.11,L),(3.48,.04,.65,.27,L),
                               (3.72,.09,.62,.09,G),(6.65,.05,.6,.19,L),(7,.05,.77,.21,L),(7.18,.06,.86,.15,G)]:
                trim(m,c,d,z,width,t,h)
            for j in range(6):
                x=(j-2.5)*2.97 if end else s*(4.56+2.03*j)
                w=1.98 if end else 1.34
                for z,h in [(2,2.25),(5.14,2.21)]:
                    for side in (-1,1):
                        trim(W,x,side*.213,z,w,.048,h)
                        for i in (-1,1):
                            trim(L,x+i*(w/2+.065),side*.255,z,.14,.164,h+.2)
                            trim(L,x,side*.26,z+i*(h/2+.065),w+.38,.19,.15)
                            trim(I,x+i*w*.47,side*.25,z,.065,.09,h)
                        trim(I,x,side*.254,z,.065,.1,h)
                        for k in (-.88,.5,1.04): trim(I,x,side*.245,z+k,w,.09,.06)
                        trim(G,x,side*.29,z-h/2-.14,w+.44,.28,.11)
                    trim(L,x,.31,z+h/2+.12,.21,.23,.31)
                trim(L,x+w/2+.33,.226,3.56,.22,.21,6.43)
    # Four corner pavilions with curved slate hips and finials.
    for side in (-1,1):
        x,yc=side*14.15,sign*7.61
        box(C,x,yc,7.52,3.39,3.46,.8)
        box(L,x,yc,7.91,3.73,3.77,.23,.04)
        def hip(z,r):
            return [(x+u*r,yc+v*r,z) for u,v in [(-1,-.77),(-.77,-1),(.77,-1),(1,-.77),(1,.77),(.77,1),(-.77,1),(-1,.77)]]
        profile=[hip(z,r) for z,r in [(8,1.83),(8.22,1.58),(9.42,1.28),(9.93,.83),(10.05,.72)]]
        loft(S,profile)
        for a,b in zip(profile,profile[1:]):
            for p,q in zip(a,b): rod(I,p,q,.03,5)
        turn(B,[(10,.23),(10.15,.27),(10.24,.093),(10.48,.15),(10.61,.035)],8,x,yc)
        for k in (-1,1):
            box(L,x+k*1.41,sign*9.44,3.8,.34,.45,7.68)
            box(G,x+k*1.41,sign*9.46,.49,.47,.47,.98)
        box(L,x,sign*9.32,7.51,2.45,.19,.43)

# Continuous upper loop with a landing at each stair.
for s in (-1,1):
    solid(P,0,s*7.61,3.46,31.05,2.88,.28)
    solid(P,s*14.36,0,3.46,2.36,12.34,.28)
    solid(P,s*12.01,4.59,3.46,2.34,3.18,.28)
    box(L,0,s*6.17,3.43,31.1,.19,.3,.03)
    box(L,s*13.18,0,3.43,.2,12.34,.3,.025)
    rail(-10.84,s*6.16,10.84,s*6.16,3.6)
    if s<0:
        for t in (-1,1): rail(t*10.86,-6.16,t*13.18,-6.16,3.6)
    rail(s*10.84,3,s*10.84,6.16,3.6)
    rail(s*13.18,-6.16,s*13.18,3,3.6)
    for j in range(36):
        y=-3+(j+.5)/6
        box(G,s*12.01,y,.05*(j+1),2.34,1/6,.10*(j+1),.008)
        box(L,s*12.01,y-1/12,.10*(j+1)-.012,2.35,.023,.024)
        for t in (-1,1):
            box(I,s*12.01+t*1.12,y,.10*(j+1)+.25,.025,.025,.56)
    def wedge(x,w,offset):
        loft(None,[[(q,-3,0),(q,3,0),(q,3,offset+3.6),(q,-3,offset)] for q in (x-w/2,x+w/2)])
    wedge(s*12.01,2.34,.05)
    for t in (-1,1):
        x=s*12.01+t*1.12
        wedge(x,.05,1.02/sz)
        for k,r in [(.21,.024),(.87,.016),(1.04,.046)]: rod(I,(x,-3,k/sz),(x,3,k/sz+3.6),r/sz,6)
    for x in [-10.7,-7.2,-3.6,3.6,7.2,10.7]:
        y=s*6.35
        box(None,x,y,1.66,.35,.35,3.32)
        turn(I,[(0,.16),(.15,.16),(.23,.12),(.6,.12),(.67,.083),(2.93,.083),(3.12,.15),(3.33,.16)],8,x,y)
        for t in (-1,1): rod(I,(x,y,2.73),(x+t*.72,y,3.34),.043,5)
    for y in (-4.65,.03,4.65):
        box(None,s*13.55,y,1.66,.24,.24,3.32)
        rod(I,(s*13.55,y,0),(s*13.55,y,3.35),.12)
    loft(None,[[(x,0,8.48),(x,s*6.2,6.96),(x,s*6.2,7.11),(x,0,8.63)] for x in (-12.8*s,12.8*s)])
    box(None,0,s*7.62,6.98,31.34,3.02,.16)
    box(None,s*14.22,0,6.98,2.9,12.22,.16)
    for t in (-1,1):
        loft(None,[[(x+t*14.15,y+s*7.61,z) for x,y in [(-r,-r),(r,-r),(r,r),(-r,r)]] for z,r in [(7.07,1.77),(8,1.8),(9.42,1.28),(10.05,.72)]])
    box(S,0,s*7.62,6.98,31.34,3.02,.16)
    box(S,s*14.22,0,6.98,2.9,12.22,.16)
    for x in [-12.78,-9.6,-6.4,-3.2,0,3.2,6.4,9.6,12.78]:
        y=s*6.19
        rod(I,(x,y,3.6),(x,y,7.06),.077)
        for t in (-1,1): rod(I,(x,y,6.18),(x+t*.71,y,6.94),.038,6)
        rod(I,(x,y,7),(x,0,8.52),.084,6)
        for j in range(4):
            q=s*j*1.55
            r=s*(j+1)*1.55
            rod(I,(x,q,8.48-j*.37),(x,r,6.96),.029,5)
        if s==1:
            rod(I,(x,-6.2,6.96),(x,6.2,6.96),.055,6)
            rod(I,(x,0,6.96),(x,0,8.52),.04,6)
    for i in range(8):
        y0,y1=s*i*.775,s*(i+1)*.775
        z0,z1=8.61-i*.19,8.61-(i+1)*.19
        rod(I,(-12.8,y0,z0),(12.8,y0,z0),.035,5)
        loft(H,[[(x,y0,z0-.025),(x,y1,z1-.025),(x,y1,z1),(x,y0,z0)] for x in (-12.8*s,12.8*s)])
    for i in range(17):
        x=(i-8)*1.6
        rod(I,(x,0,8.63),(x,s*6.2,7.11),.034,5)
    loft(H,[[(x,-6.2,7),(x,6.2,7),(x,0,8.61)] for x in (s*12.79-.012,s*12.79+.012)])
    # Floor inlays and drains at the perimeter of the sales area.
    for x in (1.18,5.87,7.13,10.10):
        box(G,s*x,0,.002,.056,12.2,.004)
    for y in (-5.1,-3.39,-2.14,-.78,.78,2.14,3.39,5.1):
        box(G,s*5.64,y,.005,8.88,.047,.006)
    for y in (-4.94,4.94):
        box(I,s*6.42,y,.004,.47,.3,.008)
        for j in range(7): box(G,s*6.42+(j-3)*.06,y,.01,.021,.27,.012)

# Integrated tiled sales islands, stacked wooden trays and hanging braids.
smooth_faces=set()
def produce(m,x,y,z,r,aspect=1):
    start=len(faces)
    turn(m,[(z-r*aspect*.83,r*.48),(z,r),(z+r*aspect*.74,r*.64)],6,x,y)
    smooth_faces.update(range(start,len(faces)))
islands=[]
lights=[]
for row,px0 in enumerate((-8.66,-4.78,-2.15,2.15,4.78,8.66)):
    for lane,py0 in enumerate((-4.15,-1.45,1.45,4.15)):
        s=1 if py0>0 else -1
        shift=(.26 if lane in (1,2) else -.26)*(-1 if px0<0 else 1)
        frame=(px0+shift,py0,0.)
        x,y=0.,0.
        closed=(row,lane) in {(0,2),(2,0),(3,3),(5,1)}
        islands.append([*frame[:2],s,closed])
        if not closed and (row+lane)%2==0:
            lights.append([*frame[:2],2.37/sz])
        if closed:
            box(None,0,0,1.335,3,1.69,2.67)
            box(I,0,0,1.29,2.90,1.53,2.58)
            box(G,0,0,.15,3.01,1.69,.30,.015)
            box(L,0,0,2.48,3.01,1.69,.22,.022)
            box(V,0,0,2.63,3.08,1.69,.08,.019)
            for sign in (-1,1):
                box(S,0,sign*.77,1.34,2.84,.045,2.06)
                for step in range(16):
                    box(I,0,sign*.798,.39+step*.126,2.79,.041,.092,.008)
                for edge in (-1,1):
                    box(B,edge*1.425,sign*.786,1.35,.052,.09,2.11)
                box(B,0,sign*.82,.56,.27,.034,.06)
                box(A,sign*1.46,0,1.34,.08,1.42,2.03)
                for z in (.45,1.82,1.94,2.06,2.18):
                    box(I,sign*1.505,0,z,.016,1.11,.048)
            continue
        box(None,x,y,.575,3,1.69,1.15)
        box(None,x,y,2.59,3.08,1.69,.16)
        box(I,x,y,.09,2.8,1.46,.18)
        box(A,x,y,.51,2.91,1.56,.76,.024)
        box(L,x,y,.92,3,1.69,.105,.024)
        for t in (-1,1):
            for q in (-1,1):
                box(I,x+t*1.43,y+q*.72,1.73,.049,.049,1.74)
            box(I,x+t*1.43,y,2.57,.072,1.6,.083)
            box(I,x,y+t*.73,2.52,2.89,.054,.084)
            box(T,x,y+t*.79,.79,2.9,.05,.083)
        box(V if row%2 else T,x,y,2.63,3.08,1.69,.08,.019)
        box(L,x,y,2.58,2.92,1.53,.042)
        for t in (-1,1):
            box(I,x,y+t*.803,.24,2.915,.022,.038)
            box(B,x+t*1.436,y,.56,.052,1.6,.60)
            for k in (-1,1):
                box(T,x+t*1.47,y+k*.36,.51,.04,.68,.52)
                box(I,x+t*1.50,y+k*.15,.66,.05,.14,.026)
        for i in range(4):
            for t in (-1,1):
                xx,yy=x+(i-1.5)*.711,y+t*.39
                m=(R,V,O,C,V,O,R,V)[(i+row*2+s+t)%8]
                box(T,xx,yy,1,.69,.721,.055)
                for q in (-1,1):
                    box(T,xx+q*.327,yy,1.076,.034,.71,.145)
                    box(T,xx,yy+q*.34,1.076,.681,.03,.127)
                for j in range(3):
                    for k in range(3):
                        r=rng.uniform(.074,.096)
                        px,py=xx+(k-1)*.196+rng.uniform(-.012,.012),yy+(j-1)*.206+rng.uniform(-.011,.011)
                        produce(m,px,py,1.025+r*.83,r,1.19 if m==V else 1)
                for j in range(2): produce(m,xx+.092,yy+(j-.5)*.20,1.19,.079)
        for j in range(3+row%2):
            xx=x-1.2+j*.144
            yy=y-s*.73
            rod(T,(xx,yy,2.5),(xx,yy,1.86),.013,5)
            for k in range(7+j%3):
                produce(C,xx+(-1)**k*.034,yy+sin(k*2)*.034,1.86+k*.055,.053,1.18)
        # Hanging brass balance with shallow suspended pan.
        px,py=x+.97,y-s*.57
        rod(I,(px,py,2.59),(px,py,2.27),.015)
        rod(B,(px,py-.05,2.14),(px,py+.05,2.14),.143,16)
        rod(L,(px,py-.058,2.14),(px,py+.058,2.14),.123,16)
        for mark in range(-4,5):
            angle=mark*pi/6
            rod(I,(px+.09*sin(angle),py-s*.062,2.14+.09*cos(angle)),(px+.115*sin(angle),py-s*.062,2.14+.115*cos(angle)),.004,4)
        rod(I,(px,py-s*.064,2.14),(px-.054,py-s*.064,2.22),.008,5)
        for j in range(3):
            rod(I,(px,py,2.02),(px+.2*cos(j*tau/3),py+.2*sin(j*tau/3),1.69),.006,4)
        turn(B,[(1.63,.105),(1.69,.21),(1.71,.21)],12,px,py)

# Eight gallery service bays frame the outer wall and leave the player loop free.
for s in (-1,1):
    for x0 in (-11.6,-3.12,3.12,11.6):
        frame=(x0,s*8.55,3.6)
        box(None,0,0,1.42,4.02,1.58,2.84)
        box(G,0,0,.52,3.99,1.54,1.04,.024)
        box(L,0,-s*.01,1.04,4.02,1.57,.087,.019)
        box(I,0,0,1.92,3.76,1.18,1.70)
        for j in range(16):
            box(S,0,-s*.61,1.13+j*.094,3.74,.06,.062,.007)
        for k in (-1,1):
            box(T,k*1.89,0,1.94,.18,1.4,1.73,.02)
            box(B,k*1.89,-s*.715,1.93,.067,.027,1.64)
        box(V if x0*s<0 else T,0,0,2.73,4.06,1.62,.21,.022)
        box(B,0,-s*.81,2.65,4.05,.037,.033)
        box(B,0,-s*.66,1.33,.29,.097,.06)
frame=None

def make(name,v,f):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x,-y,z) for x,y,z in v],[],[tuple(reversed(p)) for p in f])
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj
# A separate package with the same leaf name preserves the finish pass.
name='SM_Bolhao'
model=make(name,verts,faces)
mesh=model.data
for mat in materials: mesh.materials.append(mat)
uv=mesh.uv_layers.new(name='Surface')
for poly,slot in zip(mesh.polygons,slots):
    poly.material_index=slot
    poly.use_smooth=poly.index in smooth_faces
    normal=Vector((poly.normal.x/sx,poly.normal.y/sy,poly.normal.z/sz)).normalized()
    u=Vector((1,0,0)) if abs(normal.z)>.99999 else Vector((-normal.y,normal.x,0)).normalized()
    v=normal.cross(u)
    for idx in poly.loop_indices:
        x,y,z=mesh.vertices[mesh.loops[idx].vertex_index].co
        p=Vector((x*sx,y*sy,z*sz))
        scale=[3,1.5,.8,2,1,1,1.6,1.6,1,1.5,1,1,1,1][slot]
        uv.data[idx].uv=(u.dot(p)/scale,v.dot(p)/scale)
assert not mesh.validate()
for i,(v,f) in enumerate(hulls):
    ob=make(f'UCX_{name}_{i:02}',v,f)
    ob.display_type='WIRE'
    ob.hide_render=True
(root/'large_collision.json').write_text(json.dumps([[[round(c,5) for c in v] for v in vs] for vs,_ in hulls],separators=(',',':'))+'\n')
bpy.context.view_layer.objects.active=model
bpy.context.view_layer.update()
print('Mesh',tuple(model.dimensions),'triangles',sum(len(p.vertices)-2 for p in mesh.polygons),'hulls',len(hulls))

report=dict(scale=[sx,sy,sz],mesh=name,lights=lights,islands=islands,materials=bindings,hulls=len(hulls),triangles=len(mesh.loop_triangles))
(root/'bolhao_large.json').write_text(json.dumps(report,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'BolhaoLarge.blend'),compress=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'BolhaoLarge.blend'),compress=True)
if '--source-only' not in sys.argv:
    bpy.ops.export_scene.fbx(filepath=str(root/(name+'.fbx')),axis_forward='-Y',axis_up='Z',
    apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP',use_triangles=True)


