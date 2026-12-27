"""Blender 4.5. Shop centred at floor level in metres. The street is at -Y."""
from pathlib import Path
import math, sys, json, collections, gzip
import bpy
from mathutils import Vector, Matrix
from math import sin, cos, pi

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RUN=ROOT/'output/pharmacy-gaia-01'
DATA=HERE if (HERE/'surfaces').is_dir() else RUN
sys.dont_write_bytecode=True
sys.path[:0]=[str(DATA/'surfaces'),str(DATA/'inside'),str(HERE)]
from surfaces import mat, span
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
control='control' in args
parts=collections.defaultdict(lambda:[[],[],[]])
boxes=[]
group='Street'
def poly(m,vs,lod=2,uv=None):
    v,f,t=parts[group,m,lod]
    start=len(v)
    v.extend(vs)
    f.append(tuple(range(start,len(v))))
    if uv is None:
        normal=(Vector(vs[1])-Vector(vs[0])).cross(Vector(vs[2])-Vector(vs[0]))
        axis=max(range(3),key=lambda j:abs(normal[j]))
        a,b=((1,2),(0,2),(0,1))[axis]
        w,h=span(m)
        u0=2.76 if m=='fascia' else 0
        uv=[(p[a]/w,(p[b]-(u0 if b==2 else 0))/h) for p in vs]
    t.extend(uv)

def collide(x,y,z,w,d,h):
    boxes.append([x-w/2,y-d/2,z-h/2,x+w/2,y+d/2,z+h/2])

def box(m,x,y,z,w,d,h,lod=2,rot=0,solid=False):
    if solid: collide(x,y,z,w,d,h)
    pts=[(x+i*w*.5,y+j*d*.5,z+k*h*.5) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    if rot:
        pts=[(px,y+(py-y)*cos(rot)-(pz-z)*sin(rot),z+(pz-z)*cos(rot)+(py-y)*sin(rot)) for px,py,pz in pts]
    for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        poly(m,[pts[i] for i in face],lod)

def rod(m,a,b,r,lod=1,n=8):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()*r
    v=axis.cross(u)
    ring=[u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
    for i,dr in enumerate(ring):
        ds=ring[(i+1)%n]
        poly(m,[a+dr,a+ds,b+ds,b+dr],lod)
    poly(m,[a+p for p in reversed(ring)],lod)
    poly(m,[b+p for p in ring],lod)

def loop(x,y,z,w,h):
    # A folded flat iron ring. Sixteen faces, shared trim finish.
    def p(i,s):
        return (x+(w+s)*cos(i*pi/6),y,z+(h+s)*sin(i*pi/6))
    for j in range(12):
        pts=[p(j,.007),p(j+1,.007),p(j+1,-.007),p(j,-.007)]
        poly('iron',pts,0)
        poly('iron',pts[::-1],0)

def street():
    global group
    group='Footpath'
    box('sidewalk',0,-5.405,.009,9,1.81,.046)
    for i in range(9): box('plinth',i-4,-6.397,.006,.996,.173,.060)
    box('iron',2.93,-6.10,.035,.43,.28,.009,1)
    for i in range(12): box('steel',2.734+i*.0355,-6.10,.041,.013,.26,.008,0)
    # No road in Unreal. Keep the existing avenue surface and driving collision.
    group='Offline'
    box('asphalt',0,-10.51,-.055,24,8.05,.10)
    group='Shell'
    # Fit the 20 cm town party walls. Ceiling slab carries the non-enterable top floor.
    box('floor',0,0,-.013,8.62,8.62,.074)
    box('plaster',0,4.40,1.6,8.60,.20,3.2,solid=True)
    box('plaster',0,0,3.28,9,9,.16,solid=True)
    box('green',0,4.286,.084,8.60,.022,.14,1)
    for side in (-1,1):
        box('plaster',side*4.4,0,1.6,.2,9,3.2,solid=True)
        box('green',side*4.286,0,.084,.022,8.60,.14,1)
        box('render',side*4.502,0,1.65,.006,8.998,3.3)
    box('render',0,4.505,1.65,8.62,.012,3.3)
    box('granite',0,-4.43,3.085,8.61,.26,.67,solid=True)
    group='Montras'
    for s in (-1,1):
        # Stone bed joints and recessed window. Each jamb has its own cap and foot.
        for c,w in ((1.40,.56),(4.245,.49)):
            x=s*c
            box('plinth',x,-4.459,.277,w+.032,.318,.55)
            box('render',x,-4.437,1.63,w-.022,.269,2.2)
            for i in range(3): box('granite',x,-4.45,.901+i*.7,w,.30,.695)
            box('granite',x,-4.46,2.684,w+.054,.332,.125)
            box('granite',x,-4.48,2.755,w+.082,.342,.035,1)
        # One continuous collision plane at each side of the door. Front leaves stay inside.
        collide(s*2.675,-4.421,1.39,3.25,.236,2.78)
        box('plinth',s*2.84,-4.436,.275,2.32,.275,.55)
        box('granite',s*2.84,-4.453,.545,2.32,.3,.052,1)
        for z in (.604,2.71):
            box('green',s*2.84,-4.44,z,2.32,.136,.075)
            box('rubber',s*2.84,-4.45,z+(.041 if z<1 else -.041),2.22,.04,.019,1)
        for x in (1.715,3.965): box('green',s*x,-4.446,1.656,.068,.11,2.053)
        box('glass',s*2.84,-4.452,1.658,2.195,.008,2.05)
        # Threshold chip silhouettes: different fractures at opposing jambs.
        x=s*1.308
        pts=[(-.09,.025),(.056,.026),(.035,.118),(-.003,.139),(-.041,.096)] if s==1 else [(-.024,.059),(.003,.051),(.032,.076),(.026,.109),(-.006,.095)]
        poly('render',[(x+dx,-4.619,z) for dx,z in pts],0)
    group='Door'
    box('granite',0,-4.45,.018,2.22,.46,.046)
    for x in (-1.069,1.069):
        box('green',x,-4.38,1.393,.10,.176,2.747)
    box('green',0,-4.38,2.728,2.07,.15,.065)
    box('green',0,-4.38,2.333,2.07,.143,.066)
    box('green',0,-4.38,2.534,.038,.077,.337,1)
    box('glass',0,-4.38,2.534,2.05,.01,.329)
    collide(0,-4.38,2.53,2.05,.136,.46)
    for s in (-1,1):
        group='Open leaf '+str(s)
        x=s*1.054
        for z,h in ((.133,.170),(2.259,.073)): box('green',x,-3.882,z,.062,1.007,h,1)
        for y in (-4.362,-3.411): box('green',x,y,1.22,.066,.059,2.013,1)
        box('glass',x,-3.882,1.219,.009,.901,2.013,1)
        collide(x,-3.88,1.17,.071,1,2.25)
        for sign in (-1,1):
            a=x+sign*.083
            rod('steel',(a,-3.406,.861),(a,-3.406,1.291),.014,1)
            for z in (.882,1.27):
                rod('steel',(x,-3.406,z),(a,-3.406,z),.012,0)
    group='Night service'
    box('iron',1.415,-4.607,1.226,.344,.028,.44,1)
    box('steel',1.415,-4.626,1.226,.317,.025,.418,1)
    box('iron',1.415,-4.642,1.226,.273,.012,.361,1)
    box('steel',1.415,-4.658,1.226,.263,.032,.346,1)
    box('rubber',1.415,-4.676,1.116,.18,.012,.026,1)
    box('steel',1.415,-4.693,1.095,.197,.047,.012,0)
    box('iron',1.181,-4.614,1.303,.086,.036,.232,1)
    for x,z,r in [(1.181,1.355,.032),(1.181,1.262,.017),(1.513,1.27,.012)]:
        rod('steel',(x,-4.634,z),(x,-4.69,z),r,0,12)
        rod('rubber',(x,-4.691,z),(x,-4.694,z),r*.48,0,10)
    group='Enamel'
    box('fascia',0,-4.565,3.06,8.34,.19,.60)
    for z in (2.766,3.351): box('green',0,-4.663,z,8.36,.043,.023,1)
    # X is mirrored when converted to Unreal. The lettering is rendered by PryorsText::Sign.
    group='Offline'
    font=bpy.data.curves.new('Shop legend','FONT')
    font.font=bpy.data.fonts.load(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
    font.body='PHARMACY'
    font.space_character=1.48
    font.align_x='CENTER'
    font.align_y='CENTER'
    font.size=.697
    font.extrude=.021
    obj=bpy.data.objects.new('Lettering reference',font)
    sc.collection.objects.link(obj)
    obj.location=(0,-4.694,3.072)
    obj.rotation_euler[0]=pi/2
    obj.scale.x=1.18
    obj.data.materials.append(mat('paint'))
    obj['offline']=True
    group='Cross'
    box('iron',-4.224,-4.623,3.024,.214,.091,.368,1)
    box('iron',-4.224,-4.87,3.024,.123,.56,.117)
    for z in (2.89,3.15):
        for x in (-4.29,-4.158): rod('steel',(x,-4.65,z),(x,-4.69,z),.015,0)
    for width,height,depth in [(1.08,.354,0),(.354,.357,.3555),(.354,.357,-.3555)]:
        box('green',-4.224,-5.551,3.024+depth,.176,width,height)
    for z in (2.498,3.55): box('iron',-4.224,-5.551,z,.184,.356,.014,0)

def upstairs():
    global group
    group='Apartment'
    box('render',0,0,5.029,9,9,3.338,solid=True)
    box('azulejo',0,-4.512,5.086,8.81,.036,3.11)
    for z,h,d in [(3.431,.14,.35),(3.59,.18,.95),(3.699,.044,1.02),(6.606,.125,.366),(6.72,.123,.55)]:
        box('granite',0,-4.41-d*.27,z,8.95,d,h)
    # Balcony carried on corbels.
    for i in range(7):
        x=-3.93+i*1.31
        box('granite',x,-4.713,3.514,.212,.476,.135,1)
        box('granite',x,-4.644,3.44,.155,.325,.103,1)
    for x in (-2.72,0,2.72):
        for s in (-1,1):
            box('granite',x+s*.764,-4.565,4.954,.145,.146,2.463)
        box('granite',x,-4.565,6.212,1.697,.195,.162)
        box('granite',x,-4.578,6.308,1.804,.242,.043,1)
        box('iron',x,-4.553,4.92,1.39,.065,2.42)
        for s in (-1,1):
            a=x+s*.342
            box('paint',a,-4.585,4.917,.665,.064,2.36)
            for dx in (-.29,.29): box('paint',a+dx,-4.635,4.917,.066,.065,2.36,1)
            for z in (3.81,4.83,6.03): box('paint',a,-4.637,z,.52,.066,.091,1)
            for j in range(35):
                if abs(3.895+j*.061-4.83)>.057:
                    box('paint',a,-4.637,3.895+j*.061,.528,.043,.058,0,-.40)
            for z in (4.11,5.75): box('iron',a+s*.299,-4.674,z,.035,.01,.122,0)
    group='Balcony'
    for z in (3.789,3.924,4.575,4.709):
        box('iron',0,-5.102,z,8.4,.046 if z>4.6 else .023,.034 if z>4.6 else .018)
        for s in (-1,1): box('iron',s*4.19,-4.827,z,.025,.565,.025,1)
    for i in range(43):
        x=-4.19+i*8.38/42
        box('iron',x,-5.102,4.217,.018 if i%7 else .034,.026,.978,2 if not i%2 else 1)
        if i<42:
            for z in (3.856,4.642): loop(x+.099,-5.107,z,.088,.064)
        if i%2==0: box('iron',x,-5.102,4.509,.036,.039,.061,0)
    for s in (-1,1):
        for y in (-4.7,-4.893): box('iron',s*4.19,y,4.21,.021,.022,.976,1)
    group='Rainwater'
    for x in (-4.413,4.413):
        rod('steel',(x,-4.718,.01),(x,-4.718,6.85),.059,2,10)
        for z in (.751,2.196,3.357,4.627,6.14):
            rod('iron',(x,-4.718,z),(x,-4.718,z+.035),.069,1)
            box('iron',x,-4.62,z+.017,.032,.19,.042,1)
        rod('steel',(x,-4.718,6.73),(x,-4.91,6.89),.061,1)
    for i in range(18):
        x=-4.5+i*.5
        a=lambda t:3.47-.089*abs(sin(t*pi/4.5))
        rod('rubber',(x,-4.722,a(x)),(x+.5,-4.722,a(x+.5)),.014,0,5)
    group='Roof'
    for s in (-1,1):
        box('roof',0,s*2.368,7.364,9.03,4.909,.12,2,-s*.257)
        x=s*4.50
        vs=[(x,-4.49,6.698),(x,4.49,6.698),(x,0,7.972)]
        poly('render',vs if x>0 else vs[::-1])
        # A service elevation facing the lane behind the high street.
        rod('iron',(s*4.24,4.594,.08),(s*4.24,4.594,6.734),.066,1)
        for z in (.55,3.35,5.58): box('iron',s*4.24,4.531,z,.165,.117,.057,1)
        for a in (1.1,3.05):
            x=a*s
            box('granite',x,4.55,5.02,1.33,.102,1.76)
            box('iron',x,4.613,5.02,1.12,.032,1.55)
            for dx in (-.273,.273):
                box('paint',x+dx,4.645,5.02,.52,.057,1.51)
                for j in range(16):
                    box('paint',x+dx,4.693,4.38+j*.085,.44,.052,.075,0,.4)
            box('granite',x,4.609,4.162,1.48,.29,.097,1)
        box('steel',s*2.9,4.551,2.38,1.32,.095,.46,1)
        for i in range(7): box('iron',s*2.9,4.61,2.22+i*.053,1.22,.065,.028,1,.26)
    box('granite',0,4.56,3.41,9,.175,.176)
    box('plinth',0,4.533,.277,9,.065,.55)
    rod('roof',(-4.52,0,7.99),(4.52,0,7.99),.102,2,10)
    box('iron',0,-4.777,6.711,9,.118,.098,1)
    box('render',3.56,1,7.63,.65,.51,1.18)
    box('granite',3.56,1,8.231,.74,.61,.082)
    for x in (3.43,3.69): rod('roof',(x,1,8.27),(x,1,8.6),.097,1,9)

def make():
    for (name,key,level),(verts,faces,uvs) in parts.items():
        mesh=bpy.data.meshes.new(name+' '+key)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        mesh.materials.append(mat(key))
        uv=mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',[c for pair in uvs for c in pair])
        ob=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(ob)
        ob['lod']=level
        if name=='Offline': ob['offline']=True
        if name.startswith('Open leaf'):
            pivot=Vector((1.054 if name.endswith(' 1') else -1.054,-4.362,.045))
            mesh.transform(Matrix.Translation(-pivot))
            ob.location=pivot
    bpy.context.view_layer.update()

street()
upstairs()
make()
if not control:
    import inside
    inside.build()
    bpy.context.view_layer.update()
    boxes.extend(json.loads((DATA/'inside/boxes.json').read_text()))
from export_shop import deliver
deliver(sc,boxes,control,HERE,RUN,args)
