"""PRYORS pharmacy expansion. Adapted from the released 9 m pharmacy builder.
All coordinates and collision bounds are in Blender metres. The street is at -Y.
"""
from pathlib import Path
from math import sin, cos, pi, atan, hypot
import sys, collections
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
DATA = ROOT/'Assets/Environments/Pharmacy'
sys.dont_write_bytecode = True
sys.path.insert(0,str(DATA/'surfaces'))
from surfaces import mat, span

SIGN = (0., -13.70, 3.66)
CROSS = (-4.79, -14.55, 3.55)
BAYS = ((2.55,4.75),(5.25,9.75),(10.25,14.50))
WIDTH, DEPTH, CEILING = 30., 27., 4.
HINGE = 1.90
parts = collections.defaultdict(lambda:[[],[],[]])
boxes = []
group = 'Street'


def poly(m,vs,lod=2,uv=None):
    v,f,t = parts[group,m,lod]
    start = len(v)
    v.extend(vs)
    f.append(tuple(range(start,len(v))))
    if uv is None:
        normal = (Vector(vs[1])-Vector(vs[0])).cross(Vector(vs[2])-Vector(vs[0]))
        axis = max(range(3),key=lambda j:abs(normal[j]))
        a,b = ((1,2),(0,2),(0,1))[axis]
        w,h = span(m)
        offset = 3.36 if m=='fascia' and b==2 else 0
        uv = [(p[a]/w,(p[b]-offset)/h) for p in vs]
    t.extend(uv)


def collide(x,y,z,w,d,h):
    boxes.append([x-w/2,y-d/2,z-h/2,x+w/2,y+d/2,z+h/2])


def box(m,x,y,z,w,d,h,lod=2,rot=0,solid=False):
    if solid: collide(x,y,z,w,d,h)
    pts = [(x+i*w*.5,y+j*d*.5,z+k*h*.5) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    if rot:
        pts = [(px,y+(py-y)*cos(rot)-(pz-z)*sin(rot),z+(pz-z)*cos(rot)+(py-y)*sin(rot)) for px,py,pz in pts]
    for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        corners=[pts[i] for i in face]
        if m=='roof' and rot and face[0] in (3,4) and face[1] in (2,5):
            # Keep rows parallel to the eave and V running uphill on either slope.
            uv=[(px/2,(py-y)/(2*cos(rot))*(1 if rot>0 else -1)) for px,py,pz in corners]
        else:
            uv=None
        poly(m,corners,lod,uv)


def rod(m,a,b,r,lod=1,n=8):
    a,b = Vector(a),Vector(b)
    axis = (b-a).normalized()
    u = axis.orthogonal().normalized()*r
    v = axis.cross(u)
    ring = [u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
    for i,dr in enumerate(ring):
        ds = ring[(i+1)%n]
        poly(m,[a+dr,a+ds,b+ds,b+dr],lod)
    poly(m,[a+p for p in reversed(ring)],lod)
    poly(m,[b+p for p in ring],lod)


def loop(x,y,z,w,h):
    def p(i,s): return (x+(w+s)*cos(i*pi/5),y,z+(h+s)*sin(i*pi/5))
    for j in range(10):
        pts=[p(j,.007),p(j+1,.007),p(j+1,-.007),p(j,-.007)]
        poly('iron',pts,0)
        poly('iron',pts[::-1],0)


def room():
    global group
    group='Footpath'
    box('sidewalk',0,-14.405,.009,30,1.81,.046)
    for i in range(30): box('granite',i-14.5,-15.397,.006,.996,.173,.060)
    for x in (-8.30,3.54,12.12):
        box('iron',x,-15.10,.035,.43,.28,.009,1)
        for i in range(12): box('steel',x-.195+i*.0355,-15.10,.041,.013,.26,.008,0)
    group='Offline'
    box('asphalt',0,-24.48,-.055,64,18,.10)
    group='Shell'
    # Keep the original tiled height and collision convention. The town supplies the walking plane.
    box('floor',0,0,-.013,29.61,26.61,.074)
    box('plaster',0,13.4,2.,29.60,.20,4.,solid=True)
    box('plaster',0,0,4.08,30,27,.16,solid=True)
    box('green',0,13.289,.094,29.60,.022,.14,1)
    for side in (-1,1):
        box('plaster',side*14.9,0,2.,.20,27,4.,solid=True)
        box('green',side*14.789,0,.094,.022,26.60,.14,1)
        box('render',side*15.003,0,2.1,.008,27,4.2)
        box('plinth',side*15.018,0,.275,.032,27,.55)
    box('render',0,13.505,2.08,30,.012,4.16)
    box('granite',0,-13.40,3.68,29.60,.20,.64,solid=True)
    # Shopfront pier, plinth, top rail and central mullion collisions leave the 10 breakable glass bays open.
    for side in (-1,1):
        for c,w in ((2.25,.60),(5.,.50),(10.,.50),(14.75,.50)):
            collide(side*c,-13.40,1.68,w,.30,3.36)
        for lo,hi in BAYS:
            x,w=side*(lo+hi)/2,hi-lo
            collide(x,-13.40,.325,w,.28,.65)
            collide(x,-13.40,3.32,w,.20,.08)
            if w>3:
                collide(x,-13.40,1.965,.06,.14,2.63)


def shopfront():
    global group
    group='Shopfront'
    for s in (-1,1):
        for c,w in ((2.25,.60),(5.,.50),(10.,.50),(14.75,.50)):
            x=s*c
            box('plinth',x,-13.459,.275,w+.026,.318,.55)
            box('render',x,-13.437,1.9,w-.018,.269,2.7)
            for i in range(4): box('granite',x,-13.45,.885+i*.668,w,.30,.662)
            box('granite',x,-13.46,3.279,w+.054,.332,.116)
            box('granite',x,-13.48,3.346,w+.082,.342,.032,1)
        for lo,hi in BAYS:
            x,w=s*(lo+hi)/2,hi-lo
            box('plinth',x,-13.433,.275,w,.262,.55)
            box('granite',x,-13.453,.545,w,.304,.052)
            for z in (.610,3.32):
                box('green',x,-13.401,z,w,.16,.080)
                box('rubber',x,-13.45,z+(.044 if z<1 else -.044),w-.12,.04,.019,1)
            for x1 in (lo+.034,hi-.034):
                box('green',s*x1,-13.412,1.966,.068,.142,2.645)
            # Ground-floor shopfront glass panes are spawned at runtime by APryorsShopGlass so they can shatter and open.
            if w>3:
                box('green',x,-13.407,1.965,.059,.127,2.64)
                box('rubber',x,-13.476,1.965,.023,.013,2.63,1)
        x=s*2.15
        pts=[(-.09,.025),(.056,.026),(.035,.118),(-.003,.139),(-.041,.096)] if s==1 else [(-.024,.059),(.003,.051),(.032,.076),(.026,.109),(-.006,.095)]
        poly('render',[(x+dx,-13.619,z) for dx,z in pts],0)
    group='Door'
    box('granite',0,-13.45,.018,3.90,.46,.046)
    for x in (-HINGE,HINGE):
        box('green',x,-13.40,1.693,.12,.176,3.347)
    for z in (2.80,3.32): box('green',0,-13.40,z,3.69,.16,.08)
    box('glass',0,-13.40,3.06,3.69,.01,.444)
    for x in (-.922,0,.922): box('green',x,-13.40,3.06,.049,.093,.44,1)
    collide(0,-13.40,3.06,3.68,.17,.60)
    for s in (-1,1):
        group='Open leaf '+str(s)
        x=s*HINGE
        for z,h in ((.133,.170),(2.704,.092)):
            box('green',x,-12.46,z,.070,1.88,h)
            collide(x,-12.46,z,.08,1.88,h)
        for y in (-13.360,-11.56):
            box('green',x,y,1.437,.072,.080,2.442)
            collide(x,y,1.437,.08,.08,2.442)
        # Door leaf glass is spawned at runtime by APryorsShopGlass so it can shatter like the shopfront panes.
        for sign in (-1,1):
            a=x+sign*.083
            rod('steel',(a,-11.56,.861),(a,-11.56,1.391),.015,1)
            for z in (.882,1.37): rod('steel',(x,-11.56,z),(a,-11.56,z),.012,0)
        for z in (.32,1.38,2.47):
            rod('steel',(x,-13.286,z),(x,-13.286,z+.142),.041,0)


def night_service():
    global group
    group='Night service'
    for m,y,w,d,h in [('iron',-13.607,.344,.028,.44),('steel',-13.626,.317,.025,.418),
                      ('iron',-13.642,.273,.012,.361),('steel',-13.658,.263,.032,.346)]:
        box(m,2.25,y,1.226,w,d,h,1)
    box('rubber',2.25,-13.676,1.116,.18,.012,.026,1)
    box('steel',2.25,-13.693,1.095,.197,.047,.012,0)
    box('iron',2.024,-13.614,1.303,.086,.036,.232,1)
    for x,z,r in [(2.024,1.355,.032),(2.024,1.262,.017),(2.348,1.27,.012)]:
        rod('steel',(x,-13.634,z),(x,-13.69,z),r,0,12)
        rod('rubber',(x,-13.691,z),(x,-13.694,z),r*.48,0,10)
    for x in (2.115,2.385):
        for z in (1.053,1.398):
            rod('iron',(x,-13.639,z),(x,-13.648,z),.007,0,6)


def sign():
    global group
    group='Enamel'
    box('fascia',0,-13.565,3.66,29.0,.19,.60)
    for z in (3.366,3.951): box('green',0,-13.663,z,29.02,.043,.023,1)
    for x in (-10,-5,5,10): box('green',x,-13.668,3.66,.018,.02,.56,1)
    # Only the offline exchange file gets lettering. PryorsText::Sign supplies the native legend.
    font=bpy.data.curves.new('Shop legend','FONT')
    font.font=bpy.data.fonts.load(str(ROOT/'Assets/Interface/Fonts/BarlowCondensed-Bold.ttf'))
    font.body='PHARMACY'
    font.space_character=1.48
    font.align_x='CENTER'
    font.align_y='CENTER'
    font.size=.697
    font.extrude=.021
    obj=bpy.data.objects.new('Lettering reference',font)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=SIGN
    obj.rotation_euler[0]=pi/2
    obj.scale.x=1.18
    obj.data.materials.append(mat('paint'))
    obj['offline']=True
    group='Cross'
    x,y,z=CROSS
    box('iron',x,-13.686,z,.214,.091,.368,1)
    box('iron',x,-13.929,z,.123,.56,.117)
    for dz in (-.13,.13):
        for dx in (-.066,.066):
            rod('steel',(x+dx,-13.73,z+dz),(x+dx,-13.77,z+dz),.015,0)
    for width,height,depth in [(1.08,.354,0),(.354,.357,.3555),(.354,.357,-.3555)]:
        box('green',x,y,z+depth,.176,width,height)
    for dz in (-.526,.526): box('iron',x,y,z+dz,.184,.356,.014,0)

def shutters(x,z,balcony):
    """The individual folded blades only need an exposed face and a lower return."""
    sill = 4.32 if balcony else 4.93
    top = 6.775+z
    h=top-sill
    mid=(sill+top)/2
    for s in (-1,1):
        box('granite',x+s*.764,-13.565,mid,.145,.146,h+.03)
    box('granite',x,-13.565,top+.077,1.697,.195,.162)
    box('granite',x,-13.578,top+.173,1.804,.242,.043,1)
    if not balcony:
        box('granite',x,-13.578,sill-.05,1.84,.29,.12)
        box('granite',x,-13.644,sill+.022,1.905,.264,.04,1)
    box('iron',x,-13.553,mid,1.39,.065,h)
    for s in (-1,1):
        a=x+s*.342
        box('paint',a,-13.585,mid,.665,.064,h-.05)
        for dx in (-.29,.29): box('paint',a+dx,-13.643,mid,.066,.065,h-.05,1)
        for dz in (sill+.081,mid,top-.081): box('paint',a,-13.643,dz,.52,.066,.091,1)
        count=round((h*.5-.17)/.064)
        pitch=(h*.5-.17)/count
        for lower in (sill+.126,mid+.045):
            for j in range(count):
                bottom=lower+j*pitch
                p=[(a-.258,-13.675,bottom),(a+.258,-13.675,bottom),
                   (a+.258,-13.627,bottom+pitch-.004),(a-.258,-13.627,bottom+pitch-.004)]
                poly('paint',p,0)
                poly('paint',[p[1],p[0],(a-.258,-13.675,bottom+.01),(a+.258,-13.675,bottom+.01)],0)
        for dz in (sill+.38,top-.38): box('iron',a+s*.299,-13.68,dz,.035,.01,.122,0)


def balcony(c,w,deep):
    global group
    group='Balcony'
    edge=-14.10 if deep else -13.91
    d=-13.50-edge
    for height,z,extend in [(.167,4.217,.04),(.042,4.316,.072)]:
        box('granite',c,-13.50-d/2,z,w+.44,d+2*extend,height)
    qty=round(w/1.26)+1
    for i in range(qty):
        x=c+(i/(qty-1)-.5)*(w-.27)
        box('granite',x,-13.713,4.101,.212,.476,.135,1)
        box('granite',x,-13.644,4.036,.155,.325,.103,1)
    for z in (4.39,4.525,5.175,5.31):
        box('iron',c,edge,z,w,.046 if z>5.3 else .023,.034 if z>5.3 else .018)
        for s in (-1,1):
            box('iron',c+s*w*.5,edge+d*.5,z,.025,d,.025,1)
    count=int(round(w/.20/2))*2
    dx=w/count
    for i in range(count+1):
        x=c-w/2+i*dx
        thick = .034 if i%7==0 or i==count else .018
        box('iron',x,edge,4.814,thick,.026,.972,2 if not i%2 else 1)
        if i<count:
            for z in (4.458,5.243): loop(x+dx/2,edge-.005,z,dx/2-.012,.064)
        if i%2==0: box('iron',x,edge,5.107,.036,.039,.061,0)
    for s in (-1,1):
        for i in (1,2): box('iron',c+s*w*.5,edge+d*i/3,4.815,.021,.022,.976,1)


def rainwater():
    global group
    group='Rainwater'
    for x,high in ((-14.854,7.23),(-5.116,7.39),(5.10,7.57),(14.854,7.57)):
        y=-13.759
        rod('steel',(x,y,.01),(x,y,high),.059,2,10)
        for z in (.751,2.196,3.257,4.781,6.14,high-.35):
            rod('iron',(x,y,z),(x,y,z+.035),.069,1)
            box('iron',x,-13.625,z+.017,.032,.282,.042,1)
        rod('steel',(x,y,high-.045),(x,-13.858,high+.11),.061,1)
    for j in range(60):
        x=-15+j*.5
        a=lambda t:4.074-.081*abs(sin(t*pi/5))
        rod('rubber',(x,-13.727,a(x)),(x+.5,-13.727,a(x+.5)),.014,0,5)


def service(c,eave):
    global group
    group='Service elevation'
    for offset in (-3.35,-1.11,1.11,3.35):
        x=c+offset
        box('granite',x,13.55,5.83,1.33,.102,1.76)
        box('iron',x,13.613,5.83,1.12,.032,1.55)
        for dx in (-.273,.273):
            box('paint',x+dx,13.645,5.83,.52,.057,1.51)
            for i in range(16):
                z=5.19+i*.085
                poly('paint',[(x+dx+.22,13.72,z),(x+dx-.22,13.72,z),
                              (x+dx-.22,13.68,z+.076),(x+dx+.22,13.68,z+.076)],0)
        box('granite',x,13.609,4.972,1.48,.29,.097,1)
    for side in (-1,1):
        x=c+side*2.9
        box('steel',x,13.551,2.98,1.32,.095,.46,1)
        for i in range(7): box('iron',x,13.61,2.82+i*.053,1.22,.065,.028,1,.26)
    x=c+4.57
    rod('iron',(x,13.594,.08),(x,13.594,eave),.066,1)
    for z in (.55,3.35,5.58): box('iron',x,13.531,z,.165,.117,.057,1)
    box('granite',c,13.56,4.16,10,.175,.176)
    box('plinth',c,13.533,.275,10,.065,.55)


def roof(c,eave):
    global group
    group='Roof'
    # Three separately drained pitches cover the deep lot without a warehouse-scale ridge.
    slope=.28
    for y in (-9,0,9):
        for s in (-1,1):
            distance=4.82 if y*s>0 else 4.5
            z=eave+4.5*slope
            box('roof',c,y+s*distance/2,z-slope*distance/2,9.998,hypot(distance,slope*distance)+.017,.125,2,-s*atan(slope))
            x=c+s*4.997
            vs=[(x,y-4.50,eave),(x,y+4.50,eave),(x,y,z)]
            poly('render',vs if s>0 else vs[::-1])
        rod('roof',(c-4.995,y,z+.023),(c+4.995,y,z+.023),.102,2,10)
    for s in (-1,1): box('iron',c,s*13.822,eave-.126,9.997,.118,.098,1)
    x=c+(3.53 if c!=10 else -2.69)
    y=-8.0 if c!=0 else .92
    box('render',x,y,eave+1.079,.65,.51,1.18)
    box('granite',x,y,eave+1.709,.74,.61,.082)
    for dx in (-.13,.13): rod('roof',(x+dx,y,eave+1.75),(x+dx,y,eave+2.08),.097,1,9)


def side_walls():
    """Exposed ends of the standalone lot. Leave all service fittings outside the room."""
    global group
    group='Side services'
    for s,eave in ((-1,7.23),(1,7.57)):
        box('granite',s*15.026,0,4.03,.095,27,.163)
        box('granite',s*15.029,0,.565,.084,27,.059,1)
        for y in (-13.31,-4.5,4.5,13.31):
            x=s*15.042
            box('granite',x,y,eave/2,.095,.266,eave-.024)
            for i in range(1,12):
                box('granite',s*15.068,y,i*.585,.063,.272,.038,0)
        # Each roof valley drains into a collector at either end.
        for y in (-4.5,4.5):
            x=s*15.176
            rod('steel',(x,y,.046),(x,y,eave-.055),.063,2,9)
            box('iron',x,y,eave-.068,.215,.308,.21,1)
            box('steel',x,y,eave+.027,.23,.326,.038,1)
            for z in (.38,1.97,3.8,5.25,6.74):
                box('iron',s*15.115,y,z,.135,.054,.04,1)
                rod('iron',(x,y,z-.023),(x,y,z+.023),.073,1)
            rod('iron',(x,y,.045),(x,y,.291),.075,1)
        for ridge in (-9.,0.,9.):
            for d in (-1,1):
                rod('granite',(s*15.033,ridge,eave+1.23),
                    (s*15.033,ridge+d*4.50,eave-.026),.089,1,6)
            # Pairs of shuttered service windows on the upper floor.
            for off in (-1.88,1.88):
                y=ridge+off
                box('granite',s*15.038,y,5.83,.091,1.39,1.827)
                box('iron',s*15.09,y,5.83,.033,1.13,1.552)
                for dy in (-.271,.271):
                    a=y+dy
                    box('paint',s*15.121,a,5.83,.041,.508,1.504)
                    for j in range(16):
                        z=5.162+j*.085
                        pts=[(s*15.171,a-.218,z),(s*15.171,a+.218,z),
                             (s*15.147,a+.218,z+.072),(s*15.147,a-.218,z+.072)]
                        poly('paint',pts if s>0 else pts[::-1],0)
                    for dz in (-.573,.573):
                        box('iron',s*15.152,a+dy*.863,5.83+dz,.018,.021,.12,0)
                box('granite',s*15.082,y,4.90,.226,1.57,.108)
                box('granite',s*15.064,y,6.765,.164,1.49,.11,1)
            # High ventilation openings line up with the concealed side of the ceiling services.
            for off in (-1.04,1.04):
                y=ridge+off
                box('granite',s*15.029,y,3.06,.082,1.853,.718)
                box('iron',s*15.087,y,3.06,.056,1.704,.567)
                box('rubber',s*15.118,y,3.06,.019,1.633,.50,1)
                for j in range(8):
                    z=2.835+j*.063
                    pts=[(s*15.164,y-.818,z),(s*15.164,y+.818,z),
                         (s*15.124,y+.818,z+.057),(s*15.124,y-.818,z+.057)]
                    poly('steel',pts if s>0 else pts[::-1],1)
                for dy in (-.807,0,.807): box('iron',s*15.165,y+dy,3.06,.034,.029,.492,1)
        for a,b in ((-13.29,-4.51),(-4.49,4.49),(4.51,13.29)):
            rod('iron',(s*15.046,a,2.50),(s*15.046,b,2.50),.018,1,6)
            for y in (a+.33,(a+b)*.5,b-.33):
                box('iron',s*15.03,y,2.5,.081,.05,.052,0)



def upstairs():
    global group
    # Retain the tiled central building and vary the adjoining bays within the same frontage.
    for c,delta in [(-10,-.16),(0,0),(10,.18)]:
        group='Apartment'
        eave=7.39+delta
        box('render',c,0,(4.16+eave)/2,10,27,eave-4.16,solid=True)
        if c!=-10:
            box('azulejo',c,-13.512,(4.22+eave)/2,9.81,.036,eave-4.22)
        else:
            box('azulejo',c,-13.512,4.48,9.81,.036,.62)
        for z,h,d in [(4.034,.14,.35),(eave-.19,.125,.366),(eave-.077,.123,.55)]:
            box('granite',c,-13.41-d*.27,z,9.99,d,h)
        for s in (-1,1):
            box('granite',c+s*4.90,-13.534,(4.14+eave)/2,.183,.105,eave-4.14)
        if c==0:
            for x in (-3.03,0,3.03): shutters(x,delta,True)
            balcony(0,8.85,True)
        elif c<0:
            for i in (-1,0,1): shutters(c+3.06*i,delta,i!=0)
            for x in (c-3.06,c+3.06): balcony(x,2.29,False)
        else:
            for i in (-1.5,-.5,.5,1.5): shutters(c+2.33*i,delta,True)
            for x in (c-2.33,c+2.33): balcony(x,4.18,False)
        service(c,eave)
        roof(c,eave)
    rainwater()


def make():
    for (name,key,level),(verts,faces,uvs) in parts.items():
        mesh=bpy.data.meshes.new(name+' '+key)
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        mesh.materials.append(mat(key))
        uv=mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv',[c for pair in uvs for c in pair])
        ob=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob['lod']=level
        if name=='Offline': ob['offline']=True
        if name.startswith('Open leaf'):
            pivot=Vector((HINGE if name.endswith(' 1') else -HINGE,-13.36,.045))
            mesh.transform(Matrix.Translation(-pivot))
            ob.location=pivot
    bpy.context.view_layer.update()


def build():
    """Add the static architecture to the current scene and return Blender-space AABBs in metres."""
    parts.clear()
    boxes.clear()
    bpy.context.scene.unit_settings.system='METRIC'
    room()
    shopfront()
    night_service()
    sign()
    upstairs()
    side_walls()
    make()
    return [bounds[:] for bounds in boxes]
