"""Fit street sections to the active city plan and the measured walking surface."""
from pathlib import Path
import math,sys,gzip,json,zlib
from collections import defaultdict, Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import relief as r
sys.path[:0]=[str(r.PG/'Districts'),str(r.ROOT/'Tools'),str(r.ROOT)]
import plan,skyline

INPUT=HERE/'Survey'
sites=json.loads((INPUT/'sites.json').read_bytes())
sites.extend(json.loads((INPUT/'courts.json').read_bytes()))
river=set(map(tuple,json.loads((INPUT/'river.json').read_bytes())['3']))
pipes=defaultdict(list)
shoes={(lot,side):(left,right) for lot,side,left,right in json.loads((INPUT/'shoes.json').read_bytes())}
for lot,side,u in json.loads((INPUT/'pipes.json').read_bytes()):
    pipes[lot,side].append(u)
fronts={e['lot']:e['parts'] for e in json.loads(gzip.decompress(r.depth.FRONT.read_bytes()))}
floors=skyline.select()
avoid=set(plan.outlines()).union(skyline.facades.RUNTIME_SITES)
variants=Counter()
observed=Counter()


def fit(site):
    lot,side=site['lot'],site['side']
    row=plan.LOTS[lot]
    assert lot not in avoid,lot
    x,y,a=plan.axes(lot)
    a+=90*side
    co,si=math.cos(math.radians(a)),math.sin(math.radians(a))
    w,d,h=site['width'],site['depth'],site['top']
    assert abs(h-row['base']-3.35*floors.get(lot,row['floors'])-.55)<.002
    def put(k,u,z,sx=1,sy=1,sz=1,delta=0):
        v=d*.5+delta
        return k,(x+co*u-si*v,y+si*u+co*v,z,a,sx,sy,sz)
    if lot==401 and side==0:
        assert site['windows']==21 and site['doors']==[0] and not site['laundry']
        variants['401']+=1
        yield from r.detailed()
        return
    region=zlib.crc32(site['region'].encode('utf-8'))
    code=region+lot*79+side*13
    riverside=(lot,side) in river
    north=site['bank']=='Ribeira'
    formal=riverside or north and region%3!=0
    variants['River' if riverside else 'Upright' if formal else 'Plain']+=1
    original=[(k,*p) for g,k,p in skyline._pieces(lot,floors.get(lot,row['floors'])) if g=='Street']
    seen=[]
    for k,px,py,z,yaw,sx,sy,sz in original+fronts.get(lot,[]):
        if abs(math.remainder(yaw-a,360))>.025:continue
        pos=co*(px-x)+si*(py-y)
        v=-si*(px-x)+co*(py-y)-d/2
        if abs(v)>.11:continue
        seen.append((k,pos,z,sx,sz))
    windows=[v for v in seen if v[0].startswith('Window')]
    doors=[v for v in seen if v[0].startswith('Door')]
    rails=[v for v in seen if v[0]=='Balcony']
    observed['windows']+=len(windows)
    observed['doors']+=len(doors)
    observed['rails']+=len(rails)
    assert len(doors)==len(site['doors']), (lot,side,site['doors'],doors)
    assert len(windows)==site['windows'], (lot,side,len(windows),site['windows'])
    def blocked(pos,z):
        return any(abs(u-pos)<2.26 and abs(level-z)<1.81 for u,level in site['laundry'])
    def laundry_at(pos,lo,hi):
        return any(abs(u-pos)<2.26 and lo<=level+1.81 and hi>=level-1.81 for u,level in site['laundry'])
    def across(pos):
        g=site['ground']
        t=min(1.,abs(pos)/max(.4,w/2-.4))
        return g[1]*(1.-t)+g[0 if pos<0 else 2]*t
    def has_pipe(pos,radius):
        return any(abs(pos-u)<radius for u in pipes[lot,side])
    for name,p,z,sx,sz in doors:
        if abs(p)+1.23*sx>w/2 or sx>1.08 or has_pipe(p,1.29*sx):
            continue
        if laundry_at(p,z,z+3.03*sz):continue
        if any(abs(q-p)<1.18*sx and z<t<z+2.94*sz for _,q,t,_,_ in windows):continue
        yield put('Portal',p,z,sx,.98 if formal else .90,sz)
    candidates=[]
    for kind,p,z,sx,sz in windows:
        if abs(p)+.96*sx>w/2-.06 or has_pipe(p,1.*sx):continue
        if laundry_at(p,z-.27*sz,z+2.14*sz):continue
        if any(abs(p-q)<1.21 and t-.12<z<t+3.19 for _,q,t,_,_ in doors):continue
        # A V3 balcony already has its own bearing slab. Never double it.
        if any(abs(q-p)<1.81 and abs(z-t)<1.55 for _,q,t,_,_ in rails):continue
        if z+2.14*sz>h-.46:continue
        sy=1.03 if formal else .92
        trim='Shutters' if kind in ('Window0','Window4','Window5') else 'Return'
        yield put(trim,p,z,sx,sy,sz)
        if formal or z<across(p)+6.65:
            yield put('Fillet',p,z,sx,sy,sz)
        # One or two additional guards on tall street bays. Keep their
        # supports clear of the lower openings, side alleys and existing rails.
        if side%2 or sz>1.1 or not 3.66<z-across(p)<6.68:continue
        if abs(p)>w/2-2.01 or blocked(p,z):continue
        if any(abs(q-p)<4.03 for _,q,t,_,_ in rails):continue
        if any(abs(q-p)<2.20 and z-3.88<t<z for _,q,t,_,_ in doors):continue
        if any(abs(q-p)<1.29 and z-.85<t+2.15*scale and t<z-.1 for _,q,t,_,scale in windows):continue
        candidates.append((p,z))
    if candidates and (riverside or formal or code%3==0):
        count=2 if w>=23 and (riverside or code%3==1) else 1
        chosen=[]
        for i in range(count):
            wanted=(-1 if i==0 else 1)*w*.26 if count==2 else 0
            choices=[(abs(p-wanted),p,z) for p,z in candidates if all(abs(q-p)>5 for q in chosen)]
            if choices:
                _,p,z=min(choices)
                chosen.append(p)
                for k in ('Corbels','Rail'):
                    yield put(k,p,z-.177,.79 if formal else .727,.79 if riverside else .70)
    if side%2:return
    # Eaves on the two roof slopes only. The end gables have no level gutter.
    yield put('Crown',0,h,w+.28,.97)
    yield put('Gutter',0,h,w+.28,.97)
    n=max(1,round((w+.28)/1.92))
    for j in range(n):
        yield put('Tile',((j+.5)/n-.5)*(w+.28),h,(w+.28)/(n*1.92),.97)
    if formal or code%3==1:
        steps=max(2,round(w/(1.59 if formal else 2.26)))
        for j in range(steps):
            yield put('Modillion',((j+.5)/steps-.5)*w,h)
    for sign in (-1,1):
        p=sign*(w/2-.82)
        if (formal or code%4==0) and not has_pipe(p,.94):
            foot=across(p)-.38
            levels=max(1,round((h-.562-foot)/1.60))
            pitch=(h-.562-foot)/levels
            for j in range(levels):
                yield put('Corner',sign*(w/2-.262),h-.562-pitch*(j+1),1,1,pitch/1.6)
        if sign!=(-1 if code%2==0 else 1) and w<27:continue
        if has_pipe(p,2.) or h-across(p)<2.60: continue
        if laundry_at(p,across(p),h):continue
        if any(abs(q-p)<.99*size+.105 for _,q,z,size,_ in windows):continue
        if any(abs(q-p)<1.29*size+.113 for _,q,z,size,_ in doors):continue
        if any(abs(q-p)<1.9*size+.1 for _,q,z,size,_ in rails):continue
        feet=shoes.get((lot,side))
        foot=feet[int(sign>0)]-.07 if feet and feet[int(sign>0)] is not None else across(p)-.42
        if not 1.65<h-foot<60.:continue
        yield put('Drop',p,foot,1,.97,h-foot-1.11)
        yield put('Shoe',p,h,1,.97)


def main():
    report=[]
    for site in sites:
        parts=list(fit(site))
        if site.get('courtyard'):
            # These alleys have shorter views. Retain the masonry but keep the
            # original balcony lines, drainage and roof edges free of duplicates.
            parts=[q for q in parts if q[0] in ('Portal','Return','Shutters','Crown','Gutter','Fillet')]
        if not parts:continue
        item=dict(lot=site['lot'],side=site['side'],bank=site['bank'],
                  parts=[[k,*[round(x,6) for x in p]] for k,p in parts])
        report.append(item)
    print('Observed',observed,'Variants',variants)
    print('Results',len(report),'Lots',len({q['lot'] for q in report}))
    payload=json.dumps(report,ensure_ascii=True,separators=(',',':')).encode('utf-8')
    (HERE/'street.json.gz').write_bytes(gzip.compress(payload,compresslevel=8,mtime=0))
    return report


if __name__=='__main__':main()
