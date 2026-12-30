"""V3 relief source kit in metres, outward normal +Y. See install_depth for placement."""
from pathlib import Path
import math
import gzip
import json

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
PG = ROOT/'Assets/Maps/PortoGaia'
FRONT = PG/'StreetLinks/fronts.json.gz'
MATERIAL = '/Game/Pryors/Art/Foz/M_Street'
ART = '/Game/Pryors/Art/Town/PortoV3/'
PALETTE = {
    'pale':'DBD3C3', 'stone':'B5ADA1', 'lip':'847E74', 'edge':'C3BBAB', 'soot':'443E38',
    'iron':'353537', 'rail':'25282A', 'stain':'686158', 'zinc':'575C5D', 'paint':'EEE6D7',
    'moss':'666F60', 'green':'555F53', 'glass':'707D79', 'shade':'474E4A', 'dark':'272928',
    'clay':'BB6042', 'burnt':'8D513B', 'warm':'D87350', 'oak':'766455'
}

class Part:
    def __init__(self):
        self.tri = []

    def face(self, name, *points):
        r,g,b = (round(q*31/255) for q in bytes.fromhex(PALETTE[name]))
        for i in range(1,len(points)-1):
            self.tri.append(((points[0],points[i],points[i+1]),(r*32+g,b)))

    def box(self, x, y, z, w, d, h, name, fall=0, back=False, soffit=None):
        # Same winding as the original V3 kit. Back faces remain open only
        # where the attached piece terminates against masonry.
        corners=[(x+i*w/2,y+j*d/2,z+k+j*fall/2)
                 for k in (0,h) for i,j in ((-1,-1),(-1,1),(1,1),(1,-1))]
        for n,ids in enumerate(((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))):
            if n==5 and not back:
                continue
            self.face(soffit if n==0 and soffit else name,*(corners[i] for i in ids))

    def pipe(self, x, y, z, r, h, name, offset=0, segments=8):
        ring=[(x+r*math.cos(2*math.pi*j/segments),y+r*math.sin(2*math.pi*j/segments))
              for j in range(segments)]
        for i,(a,b) in enumerate(ring):
            c,d=ring[(i+1)%segments]
            self.face(name,(a,b,z),(a,b+offset,z+h),(c,d+offset,z+h),(c,d,z))

def kit():
    models = {}
    def part(key):
        q=Part()
        models[key]=q.tri
        return q

    # Window1 has 0.53 depth scaling on the street. The original sill,
    # shutter leaves, lip, panes and sash all stay in place.
    for name,posts in [('Return',(-1,1)), ('Shutters',())]:
        m=part(name)
        for s in posts:
            m.box(s*.743,.115,.08,.157,.247,1.81,'edge')
            m.box(s*.795,.137,.075,.081,.303,1.822,'pale')
            m.box(s*.676,.108,.089,.036,.23,1.753,'lip')
        m.box(0,.122,1.846,1.702,.262,.157,'edge',soffit='stain')
        m.box(0,.148,2.003,1.813,.315,.064,'pale',soffit='lip')
        m.box(0,.182,2.067,1.923,.376,.076,'stone',fall=-.013,soffit='stain')
        m.box(0,.151,-.143,1.771,.338,.076,'stone',soffit='stain')
        m.box(0,.187,-.071,1.840,.388,.096,'pale',soffit='lip')
        m.box(0,.147,.025,1.735,.307,.056,'edge',fall=-.009)
        for s in (-1,1):
            m.box(s*.618,.087,-.29,.156,.186,.15,'lip')
            m.box(s*.618,.113,-.223,.188,.239,.088,'stone')

    # Dedicated granite portal flanked by rusticated plinths. Keep the
    # centreline and original leaf clear, even at the high end of the slope.
    m=part('Portal')
    for s in (-1,1):
        m.box(s*.91,.15,-.31,.298,.318,3.015,'stone')
        m.box(s*1.029,.13,.302,.109,.274,2.293,'pale')
        m.box(s*.803,.189,.347,.069,.391,2.251,'edge',soffit='stain')
        for z,w,d,h,c in [(-.31,.425,.413,.596,'lip'),(.286,.462,.442,.119,'edge'),
                         (.405,.39,.394,.054,'pale'),(2.46,.372,.38,.102,'edge'),
                         (2.562,.442,.432,.114,'pale')]:
            m.box(s*.931,d*.5-.006,z,w,d,h,c,soffit='lip')
        for z in (.61,1.12,1.63,2.14):
            m.box(s*.91,.172,z,.147,.322,.027,'lip')
        m.box(s*.361,.235,.145,.538,.016,.083,'oak',back=True)
        for z in (.29,1.128):
            for x in (-.225,.225):
                m.box(s*.361+x,.239,z,.046,.032,.586,'green',back=True)
            for k in [0,.552]:
                m.box(s*.361,.237,z+k,.414,.028,.043,'moss',back=True)
    m.box(0,.16,2.677,2.203,.35,.177,'stone',soffit='lip')
    m.box(0,.206,2.854,2.335,.434,.084,'edge',soffit='lip')
    m.box(0,.248,2.938,2.464,.508,.095,'pale',soffit='lip')
    m.box(0,.216,2.604,.274,.464,.32,'edge',soffit='stain')
    m.box(0,.243,2.916,.339,.51,.069,'pale')
    for x in (-.339,.339):
        m.box(x,.193,2.223,.032,.026,.307,'dark',back=True)

    # A shallow iron-balconied door stands directly over the original entrance.
    # Side rails and the underside corbels give the reused V3 balcony its depth.
    m=part('Corbels')
    for s in (-1,1):
        x=s*1.213
        m.box(x,.11,-.442,.205,.235,.262,'stone',soffit='lip')
        m.box(x,.16,-.317,.24,.335,.16,'edge')
        m.box(x,.259,-.216,.255,.533,.123,'stone',soffit='stain')
        m.box(x,.352,-.103,.315,.722,.104,'pale',soffit='lip')
        for j in range(1,5):
            m.box(s*1.476,.151*j,.166,.031,.034,.89,'rail',back=True)
        m.box(s*1.476,.799,.13,.079,.081,.975,'rail',back=True)
        m.box(s*1.476,.799,1.099,.116,.116,.075,'iron',back=True)
    m.box(0,.418,-.066,3.155,.85,.076,'edge',soffit='lip')
    m.box(0,.433,.083,3.177,.884,.061,'pale',soffit='lip')
    m.box(0,.809,.951,2.925,.035,.038,'rail',back=True)
    for j in (-7,-5,-3,-1,1,3,5,7):
        m.box(j*.164,.802,.534,.074,.052,.09,'iron',back=True)

    # Extruded upper cornice and a gutter below the outward-sloping tiles.
    # The V3 trim survives between the two deeper stone courses.
    m=part('Crown')
    m.box(0,.117,-.562,1,.244,.079,'edge',soffit='lip')
    m.box(0,.139,-.483,1,.289,.099,'pale',soffit='lip')
    m.box(0,.165,-.384,1,.343,.142,'stone',soffit='stain')
    m.box(0,.201,-.242,1,.42,.092,'edge',soffit='lip')
    m.box(0,.259,-.15,1,.537,.098,'paint',soffit='stone')
    m.box(0,.542,-.187,1,.146,.094,'zinc',back=True,soffit='iron')
    m.box(0,.551,-.093,1,.173,.035,'iron',back=True)
    m=part('Modillion')
    m.box(0,.08,-.846,.172,.181,.272,'stone',soffit='lip')
    m.box(0,.102,-.733,.196,.222,.124,'edge',soffit='lip')
    m.box(0,.116,-.615,.229,.244,.058,'pale',soffit='lip')

    # Low polygon curved channels and shaded pans, eight tiles per module.
    m=part('Tile')
    for j in range(8):
        u=(j-3.5)*.24
        c=('clay','warm','clay','burnt','clay','warm','clay','clay')[j]
        profile=((-0.12,-.018),(-.066,-.025),(-.052,.013),(0.,.044),(.052,.013),(.066,-.025),(.12,-.018))
        def edge(p,v):
            x,z=p
            return u+x,v,z-.096*v+.008
        for a,b in zip(profile,profile[1:]):
            m.face(c,edge(a,.097),edge(a,.568),edge(b,.568),edge(b,.097))
            m.face('burnt',edge(a,.568),(u+a[0],.568,-.11),(u+b[0],.568,-.11),edge(b,.568))
    m=part('Drop')
    m.pipe(0,.117,0,.065,1,'zinc')
    for z in (.03,.227,.461,.689,.921):
        m.pipe(0,.117,z,.081,.007,'iron')
        m.box(0,.038,z+.001,.17,.091,.004,'iron')
    m.pipe(0,.117,0,.073,.099,'iron')
    m=part('Shoe')
    m.pipe(0,.117,-1.114,.07,.217,'zinc')
    m.pipe(0,.117,-.897,.07,.425,'zinc',.426)
    m.pipe(0,.543,-.472,.07,.283,'zinc')
    m.pipe(0,.543,-.379,.102,.127,'iron')
    m.pipe(0,.543,-.252,.133,.079,'zinc')
    m.pipe(0,.117,-.977,.085,.064,'iron')
    m=part('Corner')
    for z in range(4):
        w=.524 if z%2 else .374
        m.box(0,.051,z*.40,w,.113,.392,'stone' if z in (0,3) else 'edge',soffit='lip')
    return models

def rows():
    """Only attach to the downhill frontage of the current surveyed 401."""
    f, = [r for r in json.loads(gzip.decompress(FRONT.read_bytes())) if r['lot']==401]
    x,y,a,w,d,h=f['wall']
    assert abs(w-31)<.01 and abs(h-45.937)<.01
    u,v=math.cos(math.radians(a)),math.sin(math.radians(a))
    def put(name,x0,z,sx=1,sy=1,sz=1,at=0):
        q=d/2+at
        return name,(x+u*x0-v*q,y+v*x0+u*q,z,a,sx,sy,sz)
    step=w/7
    # The upper row was retained by skyline. The lower rows are installed
    # by StreetLinks. Match them independently so no sash is repeated.
    windows=[]
    for name,*p in f['parts']:
        if not name.startswith('Window') or abs(p[3]-a)>.01:continue
        pos=(p[0]-x)*u+(p[1]-y)*v
        windows.append((name,pos,p[2],p[4],p[6]))
    assert len(windows)==15
    for j,n in zip((-3,-2,-1,1,2,3),(1,3,5,0,1,0)):
        windows.append((f'Window{n}',j*step,42.907,1,1))
    # Half-height lower lights track the stepped pavement. Existing left
    # light and the original door remain untouched.
    for j,ground in [(-2,32.57),(-1,32.80),(1,33.18),(2,33.34),(3,33.47)]:
        z=max(33.57,ground+.59)
        scale=(35.355-z)/2
        n=3 if j in (-1,2) else 1
        yield put(f'Window{n}',step*j,z,.98,.54,scale,.025)
        windows.append((f'Window{n}',step*j,z,.98,scale))
    yield put('Window1',0,36.093,1.17,.54,1.203,.025)
    windows.append(('Window1',0,36.093,1.17,1.203))
    assert len(windows)==27
    for kind,pos,z,sx,sz in windows:
        key='Shutters' if kind in ('Window0','Window4','Window5') else 'Return'
        yield put(key,pos,z,sx,1.08 if 36<=z<39 else 1.,sz)
    yield put('Portal',0,32.86)
    for pos,z,sx,sy in [(0,35.917,1.119,1.15),(-2*step,36.031,.773,.74),(2*step,36.031,.773,.74)]:
        yield put('Balcony',pos,z,.82*sx,.92*sy,1.)
        yield put('Corbels',pos,z,sx,sy,1.)
    yield put('Crown',0,h,w+.28)
    for j in range(22):
        yield put('Modillion',((j+.5)/22-.5)*w,h)
    for j in range(16):
        yield put('Tile',((j+.5)/16-.5)*(w+.28),h,(w+.28)/(16*1.92))
    for sign,base in ((-1,32.181),(1,33.396)):
        px=sign*(w/2-.843)
        yield put('Drop',px,base,1,1,h-base-1.11)
        yield put('Shoe',px,h)
        for j in range(8):
            yield put('Corner',sign*(w/2-.26),h-.562-1.60*(j+1))


def _load(ue,path):
    item=ue.EditorAssetLibrary.load_asset(path)
    if not item or item.get_path_name().split('.')[0]!=path:
        raise RuntimeError(f'Missing V3 relief input {path}')
    return item


def _anchor(ue,actors):
    """Refuse the pre-skyline state or a central door that has moved."""
    needed={'Trim_cloud':(46.437,307.8575,45.697),'Door0':(48.387,294.448,32.86)}
    for actor in actors.get_all_level_actors():
        if not actor.actor_has_tag('PortoStreetV3'):
            continue
        label=actor.get_actor_label().split()
        if len(label)<2 or label[1] not in needed:
            continue
        key=label[1]
        c=actor.get_editor_property('pieces')
        for i in range(c.get_instance_count()):
            q=c.get_instance_transform(i,world_space=True).translation
            if math.dist((q.x/100,q.y/100,q.z/100),needed[key])<.025:
                del needed[key]
                break
        if not needed:
            return
    raise RuntimeError(f"Lot 401 requires the current skyline and entrance {tuple(needed)}")


