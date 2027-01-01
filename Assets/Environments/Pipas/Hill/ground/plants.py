"""Reproduce the live planting stream, then override by draw index after consuming the RNG."""
from audit import *
import struct

VIS = ROOT / "Source/Pryors/Visuals"
def stream():
    anchors = np.array(re.findall(r'-?\d+',(VIS/'PryorsMiradouroTrees.inl').read_text()),float).reshape(-1,3)/100
    seed = 27161
    def rand(a,b):
        nonlocal seed
        seed=(seed*196314165+907633515)&0xffffffff
        return float(np.float32(a)+np.float32(b-a)*np.float32((seed>>9)/8388608))
    n=0
    for i in range(3600):
        x,y=8+rand(-68,68),28+rand(-72,72)
        out=max(abs(x-8)-30,abs(y-28)-34)
        if out<-3.2 or (y<0 and abs(x-1.5)<4.5) or (y>54 and abs(x-32-max(0,y-66)*.36)<5):continue
        tree=out>12 and i%27==0
        if tree: mesh="LandPine" if i%4 else "LandCork"
        elif out>1 and i%6==0: mesh="LotShrub" if i%12 else "LandBroom"
        elif out<15: mesh="TuftFlowers" if i%11==0 else "TuftDry" if i%3 else "TuftGreen"
        else:continue
        size,turn=rand(.65,1.15),rand(0,360)
        a=math.atan2(x-8,y-28)
        az=math.degrees(a)
        if tree and (i%54 or abs(az-55)<17 or abs(az+40)<15 or abs(az-95)<13):continue
        anchor=None
        if tree and n<len(anchors):
            x,y,z=anchors[n]
            z-=.16
            anchor=n
            n+=1
        else:
            u=max(0,math.hypot(max(0,abs(x-8)-30),max(0,abs(y-28)-34))-13)
            z=-(41+21*math.cos(a-math.radians(35)))*(1-math.exp(-u/115))*u/(u+14)
            z+=(1.7*math.sin(3*a+.5)+1.1*math.sin(7*a+2))*smooth((u-5)/77)
        yield dict(draw=i,anchor=anchor,mesh="SM_"+mesh,scale=size,turn=turn,original=[float(x),float(y),float(z-.01)])

def forbidden(x,y,r):
    return dist_box(x,y,pit["floor"])<bank+r or any(
        path(x,y,t)[0]<width+run+r for t,width,run in zip(tracks,radii,[shoulder,fight["width"],exit_way["width"]]))

def planting():
    items=list(stream())
    fixed = next(p for p in items if p["draw"]==2538)
    assert fixed["mesh"]=="SM_LandPine"
    occupied=[]
    changes=[]
    for p in items:
        x,y,z=p["original"]
        r=(2 if p["mesh"] in ("SM_LandPine","SM_LandCork") else .6 if "Tuft" not in p["mesh"] else .22)*p["scale"]
        explicit=any(f"({x:g},{y:g})" in s for s in zone["objects_to_move"])
        if forbidden(x,y,r) or explicit:
            changes.append((r,p))
        else:
            occupied.append((x,y,r))
    records=[]
    for r,p in sorted(changes,key=lambda pair:-pair[0]):
        x,y,z=p["original"]
        for i in range(1,5000):
            a=2.39996323*(i+p["draw"])
            d=math.sqrt(i)*.45
            u,v=x+d*math.cos(a),y+d*math.sin(a)
            if u<min(t[0] for t in approach) or forbidden(u,v,r):continue
            if u<x0 and v>axis:continue
            if any(math.hypot(u-c,v-e)<.8*(r+s) for c,e,s in occupied):continue
            h=height(u,v)
            slope=max(abs(h-height(u+.4,v)),abs(h-height(u,v+.4)))/.4
            if slope>.55:continue
            occupied.append((u,v,r))
            p["new"]=[u,v,h-(.16 if r>1 else .018)]
            records.append(p)
            break
        else:raise ValueError(p)
    return sorted(records,key=lambda p:p["draw"])

# A cone about a card normal is convex. Testing both ends against every vertex
# covers the full polygon and every point along the bottom, including concavities.
def clearance(ends):
    axis=ends[1]-ends[0]
    axis=axis/np.linalg.norm(axis)
    sight=np.asarray(zone["edge"])[:,None,:]-ends
    normal=det(sight,axis)
    if normal.min()<=0<=normal.max():return 0.
    return float(np.degrees(np.arctan2(np.abs(normal),np.abs(sight@axis))).min())

def scenery(lod):
    v,f=load(lod)
    t=v[f]
    grad=plane(t)
    left,right=t[:,:,:2].min(1),t[:,:,:2].max(1)
    def seat(a,b):
        direction=b-a
        knots=[]
        for j in np.flatnonzero(((left<=np.maximum(a,b))&(right>=np.minimum(a,b))).all(1)):
            lo,hi=0.,1.
            for p,q in zip(t[j,:,:2],t[j,[1,2,0],:2]):
                w=det(q-p,a-p)
                d=det(q-p,direction)
                if d>1e-10:lo=max(lo,-w/d)
                elif d< -1e-10:hi=min(hi,-w/d)
                elif w<0:hi=-1
            if hi-lo>1e-8:
                for s in (lo,hi):knots.append((s,float(grad[j,:2]@(a+direction*s)+grad[j,2])))
        out=[]
        for k,h in sorted(knots):
            if out and k-out[-1][0]<1e-7:continue
            out.append((k,h))
        assert out and out[0][0]<1e-6 and out[-1][0]>1-1e-6
        return out

    ids=np.asarray(layout["index"]).reshape(-1,3)
    cards=np.asarray(layout["cards"]).reshape(-1,8)
    ends=ids[1:].min(1)[ids[1:].min(1)>np.maximum.accumulate(ids.max(1))[:-1]]
    atlas=json.loads((SRC/"out/atlas.json").read_text())
    vv,ff,records=[],[],[]
    for idx,c in enumerate(np.split(cards,ends)):
        start=len(vv)
        j=0 if idx==0 else ends[idx-1]
        faces=ids[(ids.min(1)>=j)&(ids.max(1)<j+len(c))]-j
        if len(c)!=4:
            vv.extend(c.tolist())
            ff.extend((faces+start).tolist())
            continue
        name=min(atlas,key=lambda key:abs(atlas[key]["u0"]-c[:,3].min())+abs(atlas[key]["v0"]-c[:,4].min()))
        a,b=c[:2,:2].copy()
        before=(a+b)/2
        angle=clearance(np.array([a,b]))
        origin=np.asarray(zone["ring"]["centre"])
        edge=np.array(zone["edge"])
        centre=edge.mean(0)
        size=math.dist(a,b)
        reason="seat"
        if angle<22.5 or forbidden(*before,size/2) or np.linalg.norm(before-origin)<bank*4:
            reason="move and face yard"
            direction=(before-centre)/np.linalg.norm(before-centre)
            normal=np.array([-direction[1],direction[0]])
            if normal@(b-a)<0:normal=-normal
            distance=max(np.linalg.norm(before-centre),((edge-centre)@direction).max()+bank*3)
            for _ in range(80):
                loc=centre+distance*direction
                a,b=loc-normal*size/2,loc+normal*size/2
                if clearance(np.array([a,b]))>=25 and not forbidden(*loc,size/2):break
                distance+=bank
        new_angle=clearance(np.array([a,b]))
        assert new_angle>=22.49
        knots=seat(a,b)
        # Exact intersections at every terrain crease. Keep the top straight.
        top=max(h for _,h in knots)+np.ptp(c[:,2])
        for k,h in knots:
            for lo,hi,z in [(0,1,top),(2,3,h)]:
                p=c[lo]+k*(c[hi]-c[lo])
                p[:2]=a+k*(b-a)
                p[2]=z
                vv.append(p.tolist())
        for n in range(len(knots)-1):
            ff.extend((np.array([0,2,1,3])[faces]+start+2*n).tolist())
        records.append(dict(card=idx,atlas=name,action=reason,original=c[2:,:3].mean(0).tolist(),
            new_xy=((a+b)/2).tolist(),before_deg=angle,min_deg=new_angle,base_knots=len(knots),
            replacement={"pine":"SM_Pine","pines":"SM_Pine","oaks":"SM_Oak","gums":"SM_Birch",
                          "broom":"SM_Shrub","cypress":"SM_Pine"}.get(name,"keep distant atlas")))
    return vv,ff,records
