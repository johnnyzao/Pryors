"""Large reading hall. Author in fitted metres, export in the site's pre-fit units."""
import bpy,bmesh,json,sys,gzip,math,hashlib
from math import sin,cos,pi
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import *

source=BASE/'build.py'
raw=source.read_text(encoding='utf8')
head,mark,_=raw.partition('# The main shop')
assert mark and 'save_as_mainfile' not in head and 'export_scene' not in head
old=dict(__file__=str(source))
exec(compile(head,str(source),'exec'),old)
face,block,box,beam,arch,ring,panel=[old[k] for k in ('face','block','box','beam','arch','ring','print_panel')]
for slot in json.loads((BASE/'materials.json').read_bytes()):
    old['material'](slot[4:])
mats=old['materials']
paths=old['paths']
trim=gzip.decompress((PG/'LiteraryDetail/Literary.json.gz').read_bytes())
fronts=json.loads(trim)['Bookshop']
with bpy.data.libraries.load(str(PG/'LiteraryDetail/Literary.blend')) as (names,data):
    data.materials=['Quoin','Iron','Bronze']
for k,m,path in zip(('Quoin','Iron','Bronze'),data.materials,('LandmarkFinishes/M_Landmark_Quoin','Iron','LandmarkFinishes/M_Landmark_Cast')):
    assert m
    mats[k]=m
    paths[m.name]='/Game/Pryors/Art/PortoGaia/'+path if path!='Iron' else '/Game/Pryors/Environments/PortoBridge/M_Bridge_Iron'
assert list(mats)[-3:]==['Quoin','Iron','Bronze']
atlas=mats['Atlas'].node_tree
bs=next(n for n in atlas.nodes if n.type=='BSDF_PRINCIPLED')
orm=next(n for n in atlas.nodes if n.type=='SEPARATE_COLOR')
rev=atlas.nodes.new('ShaderNodeMath')
rev.operation='SUBTRACT'
rev.inputs[0].default_value=1
atlas.links.new(orm.outputs[0],rev.inputs[1])
gain=atlas.nodes.new('ShaderNodeMath')
gain.operation='MULTIPLY'
gain.inputs[1].default_value=1.6
atlas.links.new(rev.outputs[0],gain.inputs[0])
atlas.links.new(gain.outputs[0],bs.inputs['Emission Strength'])
atlas.links.new(bs.inputs['Base Color'].links[0].from_socket,bs.inputs['Emission Color'])
def solid(role,x,y,z,w,d,h):
    assert min(w,d,h)>0
    contacts.append([role,*local((x,y,z)),round(w/SX,6),round(d/SY,6),round(h/SZ,6)])
def cube(k,x,y,z,w,d,h,role=None):
    if role:solid(role,x,y,z,w,d,h)
    box(k,100*x,100*y,100*z,100*w,100*d,100*h)
def beam_m(k,a,b,width,n=4):
    if math.dist(a,b)<.00001:return
    beam(k,[100*t for t in a],[100*t for t in b],width*100,sides=n)
def arc(x,y,z,r,h,t,side=False):
    arch('wood',x*100,y*100,z*100,r*100,h*100,t*100,side)
def remap(u):
    if u<-660:return -660+(u+660)*(-100*L-660)/827.5
    if u>660:return 660+(u-660)*(R*100-660)/1252.5
    return u
def front_point(p):
    u,y,z=p
    return remap(u),FRONT*100+y-950,z*1.15
def facade():
    # Keep every portal reveal, mullion and ironwork position relative to its opening.
    def mapped(k,pts,uv=None):face(k,[front_point(p) for p in pts],uv)
    def fitted(x,y,z,w,d,h):
        X,Y,Z=front_point((x,y,z))
        solid('Front',X/100,Y/100,Z/100,w/100,d/100,1.15*h/100)
    old.update(face=mapped,block=fitted)
    try:
        bay=raw.split('# Open, recessed entrance.')[1].split('\n',1)[1].split('# Two galleries')[0]
        exec(compile(bay,str(source),'exec'),old)
        wing=raw.split('    for sy in (-1,1):')[1].split('# Open, recessed')[0]
        wing='for sy in (1,):'+wing
        wing=wing.split('    for j in range(3):\n        box(\'granite\',x,961')[0]
        for s in (-1,1):
            lo,hi=(-1487.5,-660) if s<0 else (660,1912.5)
            top=1120 if s<0 else 1260
            x,w=(lo+hi)/2,hi-lo
            old.update(lo=lo,hi=hi,top=top,x=x,w=w)
            exec(compile(wing,str(source),'exec'),old)
            for j in range(3):box('granite',x,961,j*340+335,w,26,15)
            # Hollow wings enclose both floor plates, leaving the full interior navigable.
            a,b=remap(lo)/100,remap(hi)/100
            old.update(face=face,block=block)
            cube('render',(a+b)/2,FRONT-.17,top*.00575,b-a,.34,top*.0115,'Front')
            old.update(face=mapped,block=fitted)
    finally:
        old.update(face=face,block=block)
    for k,data in fronts[lod].items():
        for i in range(0,len(data),24):
            tri=[data[i+j:i+j+8] for j in (0,8,16)]
            face(k,[front_point((x-CX*100,y,z)) for x,y,z,*rest in tri],[(v[6],1-v[7]) for v in tri])
    # Seal the opaque band behind the crest above the second floor.
    cube('plaster',0,FRONT-.19,9.96,13.2,.27,1.08,'Front')
def slab(x0,x1,y0,y1,z):
    if min(x1-x0,y1-y0)<.0001:return
    cube('boards',(x1+x0)*.5,(y1+y0)*.5,z-.15,x1-x0,y1-y0,.30,'Floor')
def shell():
    facade()
    # Continuous floor and straight thresholds. No convex hull bridges the exits.
    slab(L,R,BACK-.17,FRONT+.36,0.)
    cuts=[(-OPEN,OPEN,CUT,TOP)]
    cuts.extend((x-STAIR/2-.14,x+STAIR/2+.14,-HALF,HALF) for x,s in SIDE_BAYS)
    left=L
    for a,b,c,d in sorted(cuts):
        slab(left,a,BACK+.1,FRONT-.24,DECK)
        slab(a,b,BACK+.1,c,DECK)
        slab(a,b,d,FRONT-.24,DECK)
        left=b
    slab(left,R,BACK+.1,FRONT-.24,DECK)
    # Exterior wings terminate in a tiled roof with a recessed central monitor.
    for a,b,height in [(L,-6.6,12.88),(-6.6,6.6,10.38),(6.6,R,14.49)]:
        cube('roof',(a+b)/2,.12,height+.12,b-a,46.13,.24,'Roof')
        if a==-6.6:continue
        side=a if a==6.6 else b
        cube('render',side,.12,10.20+(height-10.2)*.5,.20,46.08,height-10.2,'Roof')
    for s,wall,height in [(-1,L,12.88),(1,R,14.49)]:
        x=wall-s*.31
        cube('render',x,.10,height*.5,.34,45.98,height,'Side')
        cube('granite',x+s*.186,.11,.44,.042,45.93,.88)
        for z in (4.72,9.5,height-.25):
            cube('plaster',x+s*.19,.12,z,.15,45.9,.2)
        for j in range(14):
            y=-21.15+j*3.25
            for z in (2.43,7.23,11.4):
                cube('granite',x+s*.187,y,z,.055,1.6,2.24)
                cube('blue',x+s*.224,y,z,.041,1.32,1.96)
                if lod<2:
                    cube('paint',x+s*.25,y,z+.245,.035,1.31,.064)
                    cube('paint',x+s*.25,y,z,.035,.063,1.96)
                    cube('granite',x+s*.216,y,z-1.10,.17,1.71,.14)
                    if (j+round(z))%3:cube('green',x+s*.269,y-.45,z,.055,.38,1.94)
    # Two independent openings to the rear lane. Raised lintels retain a clear view out.
    for a,b in [(L,-7.42),(-4.58,4.58),(7.42,R)]:
        cube('render',(a+b)/2,BACK,5.17,b-a,.34,10.34,'Rear')
        cube('granite',(a+b)/2,BACK-.19,.49,b-a,.068,.98)
    for x in REAR_DOORS:
        cube('render',x,BACK,6.89,2.84,.34,6.90,'Rear')
        cube('walnut',x,BACK,3.32,2.84,.39,.24,'Rear')
        for s in (-1,1):
            cube('wood',x+s*1.36,BACK,1.6,.12,.43,3.2,'Rear')
            cube('granite',x+s*1.54,BACK-.215,1.71,.25,.19,3.42)
            cube('walnut',x+s*1.38,BACK+.81,1.59,.12,1.32,3.18,'Rear')
            if lod<2:
                for z in (.23,1.3,2.85):cube('brass',x+s*1.302,BACK+.82,z,.04,1.26,.05)
        for z in (3.53,4.11):cube('granite',x,BACK-.24,z,3.66,.19,.16)
        cube('wood',x,BACK-.185,3.82,3.21,.06,.42)
    for a,b,z in [(L,-6.6,12.88),(6.6,R,14.49)]:
        cube('render',(a+b)/2,BACK,10.34+(z-10.34)*.5,b-a,.34,z-10.34,'Rear')
    for z in (4.72,9.55):cube('plaster',(L+R)/2,BACK-.211,z,WIDTH,.13,.2)
    for j in range(11):
        x=L+1.5+2.99*j
        for z in (2.31,7.12,11.4):
            if z<4 and min(abs(x-t) for t in REAR_DOORS)<2.62:continue
            if z>10 and abs(x)<7.46:continue
            cube('granite',x,BACK-.19,z,1.53,.06,2.24)
            cube('blue',x,BACK-.227,z,1.23,.04,1.91)
            if lod<2:
                cube('paint',x,BACK-.25,z,1.23,.045,.066)
                cube('paint',x,BACK-.25,z,.06,.045,1.9)
                cube('granite',x,BACK-.25,z-1.06,1.73,.16,.148)
    cube('walnut',(R+L)/2,.12,9.87,WIDTH-.82,45.58,.22,'Ceiling')
def balustrade(a,b,base,role='Guard',height=1.04):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    length=math.hypot(dx,dy)
    if length<.08:return
    assert min(abs(dx),abs(dy))<.00001
    solid(role,x+dx/2,y+dy/2,base+height*.5,.087+abs(dx),.087+abs(dy),height)
    for z,t in ((.09,.135),(height-.095,.062),(height,.115)):
        if lod==2 and z<height:continue
        cube('walnut',x+dx/2,y+dy/2,base+z,t+abs(dx),t+abs(dy),t)
    n=math.ceil(length/(.255 if lod==0 else .44 if lod==1 else .94))
    for j in range(1,n+1):
        radius=.124 if j==n or j%5==0 else .067
        px,py=x+dx*j/n,y+dy*j/n
        cube('wood',px,py,base+.5*height,radius,radius,height)
        if lod==0 and radius>.1:
            for z in (.19,.87):cube('brass',px,py,base+z,.147,.147,.051)

def flight(steps,tag):
    # Sloped rails follow discrete full-depth treads with consistent risers.
    sides={-1:[],1:[]}
    for i,(x,y,z,w) in enumerate(steps):
        cube('walnut',x,y,z-.117,w,RUN,.192,'Tread')
        cube('red',x,y,z-.0105,w-.105,RUN,.021,'Carpet')
        lip=1 if steps[-1][1]<steps[0][1] else -1
        if lod<2:cube('brass',x,y+lip*.157,z+.0008,w-.146,.018,.004)
        for s in (-1,1):
            u=x+s*(w/2-.055)
            solid('Rail',u,y,z+.426,.104,RUN,1.05)
            sides[s].append((u,y,z))
            if lod==0 or i%2==0 or i==len(steps)-1:
                cube('wood',u,y,z+.47,.089,.092,.97)
                if lod==0:cube('brass',u,y,z+.8,.102,.107,.041)
    for s,posts in sides.items():
        a,b=posts[0],posts[-1]
        for x,y,z in (a,b):
            cube('wood',x,y,z+.51,.155,.145,1.12)
            if lod<2:cube('brass',x,y,z+1.061,.188,.18,.079)
        for offset,t,k in [(1.0,.144,'walnut'),(.80,.075,'wood'),(-.13,.207,'wood')]:
            if lod==2 and offset==.80:continue
            base=[(x,y,z+offset) for x,y,z in posts]
            for p,q in zip(base,base[1:]):beam_m(k,p,q,t,6 if lod==0 else 4)
    if tag=='secondary':
        x,y,z,w=steps[0]
        # Solid storage below the descending soffit prevents head traps.
        for j in range(0,len(steps),4):
            q=steps[j:j+4]
            top=q[0][2]-.16
            if top<.10:continue
            cube('walnut',x,(q[0][1]+q[-1][1])*.5,top*.5,w-.065,len(q)*RUN,top,'UnderStair')

def stairs():
    for s in (0,-1,1):flight([tread(s,i) for i in range(14)],'grand')
    z=DECK*.5
    cube('wood',0,(END+LAND)*.5,z-.127,8.52,LAND-END,.23,'Landing')
    cube('red',0,(END+LAND)*.5,z-.006,8.52,LAND-END,.012,'Carpet')
    balustrade((-4.18,END+.07),(4.18,END+.07),z)
    for s in (-1,1):
        x=s*4.18
        balustrade((x,END+.07),(x,LAND-.035),z)
        balustrade((s*OPEN,CUT),(s*OPEN,TOP),DECK)
        balustrade((s*OPEN,TOP),(s*4.18,TOP),DECK)
        for y in (END+.25,LAND-.20):
            cube('wood',s*3.94,y,1.08,.29,.29,2.16,'Pier')
        # Half-height closed riser at the riskiest low soffit, with two passable flanks.
        cube('walnut',s*2.83,LAND+.71,.81,2.44,1.42,1.62,'Case')
    balustrade((-OPEN,CUT),(OPEN,CUT),DECK)
    balustrade((-1.63,TOP),(1.63,TOP),DECK)
    for x,s in SIDE_BAYS:
        flight([side_step(x,s,i) for i in range(28)],'secondary')
        t=STAIR*.5+.14
        for u in (x-t,x+t):
            balustrade((u,-HALF),(u,HALF),DECK)
            cube('wood',u,0,DECK-.27,.17,2*HALF,.24)
        balustrade((x-t,-s*HALF),(x+t,-s*HALF),DECK)
        for u in (x-t,x+t):
            for y in (-HALF,0.,HALF):post(u,y,.28)
    for s in (-1,1):
        x=OPEN*s
        cube('walnut',x,(CUT+TOP)/2,DECK-.364,.29,TOP-CUT,.27)
        for y in [CUT,-2.74,.44,3.55,TOP]:post(x,y,.304)
    for y in (TOP,CUT):cube('wood',0,y,DECK-.367,2*OPEN,.23,.22)

def post(x,y,w):
    cube('walnut',x,y,2.25,w,w,4.5,'Pier')
    for z,t in ((.18,w+.16),(.38,w+.08),(4.14,w+.17),(4.32,w+.31)):
        cube('wood',x,y,z,t,t,.2)
    if lod==0:
        for z in (.32,4.0):cube('brass',x,y,z,w+.068,w+.068,.032)
        for s in (-1,1):
            beam_m('wood',(x,y,3.68),(x,y+s*.72,4.43),.122)

def stack(x,y,z,length,along_y=False,rows=7,double=False,role='Shelf',direction=1):
    # The book spines are the original Porto11 atlas at its authored shelf intervals.
    width=.56 if double else .42
    height=.27+.39*rows+.12
    def board(k,u,v,t,w,d,h):
        if along_y:cube(k,x+v,y+u,z+t,d,w,h)
        else:cube(k,x+u,y+v,z+t,w,d,h)
    solid(role,x,y,z+height/2,width+.12 if along_y else length,length if along_y else width+.12,height)
    board('walnut',0,0,height*.5,length,width,height)
    board('wood',0,0,.11,length+.04,width+.112,.21)
    board('wood',0,0,height-.051,length+.055,width+.14,.105)
    bays=max(1,round(length/1.76))
    size=length/bays
    for j in range(bays):
        a,b=-length*.5+j*size,-length*.5+(j+1)*size
        for side in ((-1,1) if double else (direction,)):
            def xyz(u,v,t):
                if along_y:return (100*(x+v),100*(y+u),100*(z+t))
                return (100*(x+u),100*(y+v),100*(z+t))
            d=side*(width*.5+.017)
            u1,u2=a+.05,b-.05
            if side*(1 if along_y else -1)<0:u1,u2=u2,u1
            variation=round(101*x+23*y+117*z+j*79)
            for k in range(rows):
                bottom=.26+.39*k
                top=bottom+.36
                panel([xyz(u1,d,bottom),xyz(u2,d,bottom),xyz(u2,d,top),xyz(u1,d,top)],
                    ((variation+53*k)%490,512+128*((variation+3*j+k)%3),520,127))
                if lod==0 or lod==1 and k%2==0:
                    board('wood',(a+b)/2,d,bottom-.017,size-.056,.085,.043)
        if lod<2:
            board('wood',a+.041,0,height*.5,.086,width+.134,height)
            if j==bays-1:board('wood',b-.041,0,height*.5,.086,width+.134,height)
        if lod==0:
            board('brass',(a+b)/2,0,height-.141,.17,width+.046,.041)

def desk(x,y,z,s=1):
    # Wooden circulation desks provide low cover with full-depth returns.
    cube('walnut',x,y,z+.52,3.32,.82,1.04,'Desk')
    cube('wood',x,y,z+1.083,3.5,.95,.09,'Desk')
    cube('brass',x,y,z+.972,3.35,.86,.036)
    cube('wood',x+s*1.35,y+.91,z+.55,.62,1.,1.10,'Desk')
    if lod==2:return
    for j in (-1,0,1):
        for a in (-1,1):
            cube('wood',x+j*1.04,y+a*.419,z+.53,.96,.04,.74)
            cube('walnut',x+j*1.04,y+a*.446,z+.53,.84,.03,.62)
            if lod==0:cube('brass',x+j*1.04,y+a*.477,z+.69,.21,.048,.045)
    if lod==0:
        for i,k in enumerate(['green','walnut','blue','red']):
            cube(k,x+s*.84+i*.021,y,z+1.157+i*.064,.316,.231,.058)

def library():
    for level in (0.,DECK):
        for s,wall in [(-1,L),(1,R)]:
            for j in range(5):stack(wall-s*.76,-17.36+j*8.75,level,8.4,True,direction=-s)
            # Full height reading cases beneath the rear lights.
            for x,length in [(L+3.45,5.),(R-5.58,9.),(0,7.74)]:
                if s<0:stack(x,BACK+.45,level,length)
            if s<0:stack(-10.14,FRONT-.68,level,6.26,direction=-1)
            if s==1:stack(12.41,FRONT-.68,level,10.43,direction=-1)
            # Stagger the tall screens, retaining two sight lines to each escape.
            stack(s*3.26,13.07+s*.95,level,3.54,True,5,True,'Case')
            stack(s*3.17,-12.49+s*.86,level,3.7,True,6,True,'Case')
            stack(s*8.12,11.38,level,3.27,False,4,True,'Case')
            stack(s*8.0,-11.32,level,2.93,False,4,True,'Case')
            if not level:post(s*4.45,10.31,.325)
            if not level:
                for y in (-18.75,-9.6,16.53):post(s*4.37,y,.32)
        # Cases beside the stair drums create tall lateral cover.
        stack(9.4,-3.45,level,3.37,True,5,True,'Case')
        stack(9.4,3.15,level,3.88,True,6,True,'Case')
        stack(-7.37,-2.12,level,2.72,True,4,True,'Case')
        stack(-7.37,3.44,level,2.7,True,4,True,'Case')
        desk(.13,-15.58,level,-1)
        desk(14.03,-16.10,level,1)
        desk(12.34,11.48,level,-1)
        if level:desk(.18,15.2,level)
        else:desk(-9.49,-18.05,level,-1)
def ceiling():
    # Three repeated leaded panels keep the centre legible over the bifurcation.
    for y in (-13.4,0.,13.4):
        panel([(-315,100*y-610,939),(-315,100*y+610,939),(315,100*y+610,939),(315,100*y-610,939)],(1,1,1022,510))
        for s in (-1,1):
            cube('wood',s*3.23,y,9.43,.26,12.64,.4)
            cube('brass',s*3.087,y,9.31,.044,12.47,.051)
            cube('wood',0,y+s*6.15,9.43,6.42,.25,.4)
            cube('brass',0,y+s*6.,9.31,6.24,.045,.055)
        for t in range(-2,3):cube('iron',0,y+t*2.35,9.373,6.22,.047,.03)
    for x in (-11.,-7.15,-3.39,3.39,7.15,11.,15.2):
        cube('walnut',x,.04,9.60,.218,45.34,.34)
    for j in range(15):
        y=-20.51+j*2.93
        cube('wood',(L+R)/2,y,9.64,WIDTH-.95,.215,.194)
        for s in (-1,1):
            if j%2==0:
                x=s*7.0
                cube('wood',x,y,7.13,.263,.27,4.66,'Pier')
                cube('walnut',x,y,5.04,.38,.38,.42)
                cube('brass',x,y,5.26,.355,.355,.058)
                for side in (-1,1):
                    a,b=(x,y,8.0),(x+side*2.61,y,9.52)
                    if lod==0:
                        old['chain']('wood',[(100*x,100*y,800),(100*x+side*54,100*y,880),(100*x+side*137,100*y,928),(100*b[0],100*y,952)],19,6)
                        beam_m('brass',(x,y-.08,8.34),(x+side*1.25,y-.08,9.4),.065)
                    else:beam_m('wood',a,b,.19)
    if lod==2:return
    for level in (0.,DECK):
        for x in (-10.02,0.,11.1):
            for y in (-18.5,-11.68,12.55,18.55):
                z=level+3.91
                cube('iron',x,y,z+.25,.047,.047,.6)
                cube('brass',x,y,z,.51,.51,.052)
                cube('plaster',x,y,z-.154,.33,.33,.27)
                cube('iron',x,y,z-.303,.39,.39,.055)
                if lod==0:
                    for side in (-1,1):
                        for t in (-1,1):cube('iron',x+.171*side,y+.171*t,z-.158,.023,.023,.29)

def make_mesh():
    shell()
    stairs()
    library()
    ceiling()
    mesh=bpy.data.meshes.new(NAME+str(lod))
    mesh.from_pydata([(x/SX,y/SY,z/SZ) for x,y,z in old['V']],[],old['F'])
    for m in mats.values():mesh.materials.append(m)
    uv=mesh.uv_layers.new(name='Surface')
    for loop,p in zip(uv.data,old['U']):loop.uv=p
    for polygon,slot in zip(mesh.polygons,old['I']):polygon.material_index=slot
    assert len(mesh.loops)==len(old['U'])
    assert set(old['I'])==set(range(len(mats))),set(range(len(mats)))-set(old['I'])
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    assert min(q.calc_area() for q in bm.faces)>1e-10
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert not mesh.validate()
    obj=bpy.data.objects.new(NAME,mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    return obj

report=dict(materials=paths,screen=[1.,.51,.19],scale=SCALE,triangles=[],source=hashlib.sha256(source.read_bytes()).hexdigest())
for lod in range(3):
    old.update(V=[],F=[],U=[],I=[],blocks=[])
    contacts=[]
    obj=make_mesh()
    if not lod:
        bpy.ops.file.pack_all()
        assert all(m.packed_file for m in bpy.data.images if m.source=='FILE')
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'BookshopHall.blend'),compress=True)
        report['collision']=contacts
        report['bounds']=[[round(fn(p[i]*sign for p in obj.bound_box),6) for i,sign in enumerate((1,-1,1))] for fn in (min,max)]
        low,high=report['bounds']
        assert low[0]*SX>=-16.5 and high[0]*SX<=16.5
        assert low[1]*SY-11.8>=-35 and high[1]*SY-11.8<=12,report['bounds']
    assert contacts==report['collision']
    report['triangles'].append(len(obj.data.loop_triangles))
    print('HALL',lod,len(obj.data.loop_triangles),'triangles',len(contacts),'collision boxes',flush=True)
    bpy.ops.export_scene.fbx(filepath=str(HERE/f'{NAME}_L{lod}.fbx'),use_selection=True,object_types={'MESH'},
         mesh_smooth_type='OFF',use_tspace=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,
         apply_scale_options='FBX_SCALE_NONE',path_mode='STRIP')
    bpy.data.objects.remove(obj,do_unlink=True)
assert report['triangles'][0]>report['triangles'][1]>report['triangles'][2]
specs=spec()
lights=[local((x,y,z+3.32)) for z in (0.,DECK) for x in (-10.02,0.,11.1) for y in (-18.5,-11.68,12.55,18.55)]
for filename,content in [('hall',report),('interior',specs),('lights',lights)]:
    (HERE/(filename+'.json')).write_text(json.dumps(content,indent=2)+'\n',encoding='utf8')
print(report['bounds'],report['triangles'],len(contacts),flush=True)
