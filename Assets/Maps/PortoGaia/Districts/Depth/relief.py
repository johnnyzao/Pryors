"""Urban relief modules. Reuse V3 pigments, unscaled world projection and the existing openings."""
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache
import sys
import json
import math
import gzip

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
import depth

PG=depth.PG
ROOT=depth.ROOT
TAG='PortoStreetRelief'
ART='/Game/Pryors/Art/Town/PortoV3/Depth'
NEAR=60.
BASELINES={'Window1','Window3'}
PAINTED={'Rail','Drop','Shoe','Gutter'}
MASONRY={'Return','Shutters','Portal','Corbels','Crown','Modillion','Corner','Fillet'}
STOP={'Tile':54.,'Fillet':43.,'Modillion':48.,'Shoe':68.,'Corner':72.,'Gutter':105.,
      'Return':100.,'Shutters':100.,'Portal':110.,'Corbels':133.,'Crown':142.,
      'Rail':122.,'Drop':110.,'Window1':180.,'Window3':180.,'Shadow':NEAR}
KITS=json.loads((PG/'River/Facades/kit.json').read_bytes())

def family(key):
    if key in MASONRY:return 'Stone'
    if key in PAINTED:return 'Iron'
    if key=='Tile':return 'Tile'
    if key in BASELINES:return 'Foz'
    raise KeyError(key)

def _decode(name):
    r,g,b=(round(v*31/255) for v in bytes.fromhex(depth.PALETTE[name]))
    return (32*r+g,b)

def _decorate():
    """Split the first study by surface and visibility distance."""
    models=depth.kit()
    def part(key):
        p=depth.Part()
        models[key]=p.tri
        return p

    # Main profiles remain while the small returns and teeth stop drawing.
    for name in ('Return','Shutters'):
        m=part(name)
        if name=='Return':
            for s in (-1,1):
                # Three individually dressed courses, with the mortar behind them.
                left,right=sorted((s*.6645,s*.8355))
                m.face('lip',(left,.177,.075),(right,.177,.075),
                       (right,.177,1.897),(left,.177,1.897))
                for j,tone in enumerate(('edge','stone','edge')):
                    bottom=.075+j*.61
                    top=bottom+.602
                    front=.2885 if j!=1 else .282
                    m.face(tone,(left,front,bottom),(right,front,bottom),
                           (right,front,top),(left,front,top))
                    for x,y0,y1 in ((left,-.0145,front),(right,front,-.0145)):
                        m.face('stone',(x,y0,bottom),(x,y1,bottom),(x,y1,top),(x,y0,top))
        m.box(0,.122,1.846,1.702,.262,.157,'edge',soffit='stain')
        m.box(0,.164,2.003,1.923,.376,.13,'stone',fall=-.013,soffit='stain')
        m.box(0,.151,-.143,1.771,.338,.076,'stone',soffit='stain')
        m.box(0,.187,-.071,1.840,.388,.096,'pale',soffit='lip')

    m=part('Fillet')
    m.box(0,.164,2.007,1.922,.385,.055,'pale',soffit='lip')
    m.box(0,.147,.025,1.735,.307,.056,'edge',fall=-.009)
    for s in (-1,1):
        m.box(s*.618,.087,-.29,.156,.186,.15,'lip')
        m.box(s*.618,.113,-.223,.188,.239,.088,'stone')

    # Separate iron from stone, including the inherited thin V3 ironwork.
    metal={_decode(n) for n in ('iron','zinc','rail')}
    for name,dest in [('Crown','Gutter'),('Corbels','Rail')]:
        models[dest]=[t for t in models[name] if tuple(t[1]) in metal]
        models[name]=[t for t in models[name] if tuple(t[1]) not in metal]
    for tri,uv in KITS['Balcony']:
        vertices=[(.82*x,.92*y,z) for x,y,z in tri]
        name='Rail' if max(v[2] for v in vertices)>.142 else 'Corbels'
        models[name].append((vertices,tuple(uv)))
    # Faceted clay channels. The lip sits over the dark gutter.
    m=part('Tile')
    for j in range(8):
        u=(j-3.5)*.24
        c=('clay','warm','clay','burnt','clay','warm','clay','clay')[j]
        def edge(p,v):
            x,z=p
            return u+x,v,z-.096*v+.008
        curve=((-0.12,-.018),(-.055,-.025),(0.,.044),(.055,-.025),(.12,-.018))
        for a,b in zip(curve,curve[1:]):
            m.face(c,edge(a,.097),edge(a,.568),edge(b,.568),edge(b,.097))
        m.face('burnt',(u-.12,.568,-.066),(u-.12,.568,-.093),(u+.12,.568,-.093),(u+.12,.568,-.066))
        m.face('clay',(u-.055,.568,-.075),(u+.055,.568,-.075),(u,.568,-.003))
    return models

MODELS=_decorate()
COST={k:len(v) for k,v in MODELS.items()}
COST.update({k:len(KITS[k]) for k in BASELINES})
COST['Shadow']=12
assert set(COST)==set(STOP), set(COST)^set(STOP)

def detailed():
    """Reference composition for the 31 m downhill elevation of lot 401."""
    for k,p in depth.rows():
        if k=='Balcony': continue
        yield k,p
        if k=='Crown':yield 'Gutter',p
        if k=='Corbels':yield 'Rail',p
        if k in ('Return','Shutters'):yield 'Fillet',p

def shadows(rows):
    """Opaque proxy slabs only. No ironwork, lines, tile corrugations or frames."""
    for k,(x,y,z,a,w,d,h) in rows:
        def slab(u,v,q,sx,sy,sz):
            r=math.radians(a)
            return ('Shadow',(x+w*u*math.cos(r)-d*v*math.sin(r),y+w*u*math.sin(r)+d*v*math.cos(r),
                             z+q*h,a,sx*w,sy*d,sz*h))
        if k=='Corbels':
            yield slab(0,.417,.044,3.126,.809,.193)
        elif k=='Crown':
            yield slab(0,.273,-.139,1,.54,.238)
        elif k=='Portal':
            yield slab(0,.232,2.932,2.4,.455,.175)
            for s in (-1,1):
                yield slab(s*.94,.151,1.35,.245,.293,2.61)
        elif k in ('Return','Shutters'):
            yield slab(0,.171,2.019,1.912,.338,.185)
            yield slab(0,.183,-.052,1.827,.356,.137)
