"""Hill variant of the approved U. Local X runs away from the open end, cm.
Run in Blender from the project root with -- <study directory>. Keep the flat asset.
"""
import json
import sys
import os
import hashlib
from pathlib import Path
from math import ceil
from mathutils import Vector
sys.dont_write_bytecode = True

root = Path.cwd()
study = Path(sys.argv[sys.argv.index('--')+1]).resolve()
here = study/'model'
zone_file = study.parent/'zone.json'
raw = zone_file.read_bytes()
zone = json.loads(raw)
sys.path.append(str(root/'Assets/Environments/Shared/SteelProps'))
from steel import Steel
import bpy
boxes, kinds = [], []
spec = dict(id='FightHillStand', family='BettingTable',
            sheet=Path(os.path.relpath(root/'Assets/Environments/Pipas/Tables', here)).as_posix(),
            content='Pipas/Tables', atlas=2048, budget=10500, moves={}, mount='floor',
            meshes={'': dict(collision=boxes)}, zone_sha256=hashlib.sha256(raw).hexdigest())
(here/'prop.json').write_text(json.dumps(spec))
kit = Steel(here/'build.py')
bpy.context.preferences.filepaths.save_version = 0

ring = zone['ring']
assert ring['turn_degrees'] == 0, 'Reproject the yard rectangles for a rotated ring'
cx,cy = ring['centre']
X = lambda x: round((x-cx)*100,5)
Y = lambda y: round((y-cy)*100,5)
Z = lambda z: round((z-ring['height'])*100,5)
cm = lambda v: round(v*100,5)
rect = lambda r: (X(r[0]),Y(r[1]),X(r[2]),Y(r[3]))
lower,upper = [zone['rows'][k] for k in ('lower','upper')]
L,H = Z(lower['height']),Z(upper['height'])
sides = sorted(map(rect,lower['rectangles']),key=lambda r:r[0])
rear = sides.pop()
ux,uy,vx,vy = rect(upper['rectangles'][0])
stairs = {a['name']:a for a in zone['stairs']}
landing = {a['name']:a for a in zone['landings']}
way = zone['way_up']
west,east = map(X,[way['bridge_start'],way['bridge_end']])
mid = Y(way['centreline'][-1][1])
half = cm(way['bridge_width'])/2
assert east == ux and uy <= mid-half < mid+half <= vy
feet = []
ground_file = study.parent/'ground/sample.py'
sys.path.insert(0,str(ground_file.parent))
from sample import height, exported
spec['ground'] = 'surface.json' if exported() else 'analytic grade'

def build(lod):
    m = kit.mesh()

    def solid(x,y,z,w,d,h,kind):
        if not lod:
            assert min(w,d,h)>0
            boxes.append(dict(centre_cm=[x,y,z],size_cm=[w,d,h]))
            kinds.append(kind)

    def block(x,y,z,w,d,h,skin='band',faces='fklrtb'):
        kit.bx(m, (x-w/2,y-d/2,z-h/2), (x+w/2,y+d/2,z+h/2),
               {''.join(a for a in 'fklr' if a in faces):skin,
                ''.join(a for a in 'tb' if a in faces):'deck' if skin=='band' else skin})

    def beam(a,b,r):
        a,b = Vector(a),Vector(b)
        u = (b-a).normalized()
        v = u.cross(Vector((0,0,1))).normalized()
        w = u.cross(v)
        for n,t in [(v,w),(-v,w),(w,v),(-w,v)]:
            kit.face(m,[p+r*(n+t*s) for p,s in [(a,-1),(a,1),(b,1),(b,-1)]],
                     tuple(n),'post',[(0,0),(0,1),(1,1),(1,0)])

    def floor(bounds,z,cuts):
        a,b,c,e = bounds
        x,y,w,d = (a+c)/2,(b+e)/2,c-a,e-b
        solid(x,y,z-4,w,d,8,'deck')
        nx,ny = cuts if not lod else (1,1)
        for i in range(nx):
            for j in range(ny):
                block(x+((i+.5)/nx-.5)*w,y+((j+.5)/ny-.5)*d,z-4,w/nx-.12,d/ny-.12,8,faces='fklrt' if 0<i<nx-1 and 0<j<ny-1 else 'fklrtb')
        block(x,y,z-15,w-2.6,d-2.6,14,faces='fklrb')

    posts = set()
    def rail(x,y,dx,dy,count,z,chain=False):
        assert (dx>0) != (dy>0) and min(dx,dy)==0
        # The top and middle bars share one player guard. Never extend beyond the posts.
        solid(x+dx/2,y+dy/2,z+50,abs(dx) or 6,abs(dy) or 6,100,'guard')
        for level in ([46,97] if lod<2 else [97]):
            kit.tube(m,(y if dx else x,z+level),0 if dx else 1,3,
                     x if dx else y,(x+dx) if dx else (y+dy),(8,4,4)[lod] if level==97 else (8,5,4)[lod],'bar')
        for i in range(count+1):
            if lod==2 and i%2 and i<count: continue
            a,b = x+dx*i/count,y+dy*i/count
            if (a,b,z) in posts: continue
            posts.add((a,b,z))
            kit.tube(m,(a,b),2,3.8,z-21,z+97,((8 if z==L and x>=sides[0][0] else 6),5,4)[lod],'post','plain')
            if not lod and (z==L and x>=sides[0][0] or i in (0,count)):
                kit.tube(m,(a,b),2,5,z+39,z+53,8 if z==L and x>=sides[0][0] else 5,'bar','plain','plain')
        if chain and (not lod or (z==L and x>=sides[0][0] and lod==1)):
            for i in range(count):
                def link(k):
                    t=(i+k/4)/count
                    return (x+dx*t,y+dy*t,z+42-16*(1-(k/2-1)**2))
                for j in range(4): beam(link(j),link(j+1),1.1+.2*(j%2))

    def leg(x,y,z):
        base = Z(float(height(cx+x/100,cy+y/100)))
        if not lod: feet.append([x,y,base,z])
        h = z-20-base
        assert h>4, (x,y,base,z)
        block(x,y,base+h/2,10,10,h,('post',(0,0,1,1),True),'fklr')
        if not lod:
            block(x,y,base+2,20,20,4,'foot')
        solid(x,y,base+h/2,10,10,h,'leg')

    # Approved U, including the eight bays of chain and the two paper ledges.
    a,b,c,d = rear
    floor(rear,L,(2,4))
    rail(a+4,b+8,0,d-b-16,6,L)
    lo,hi = min(r[1] for r in sides),max(r[3] for r in sides)
    rail(c-6,lo+17,0,hi-lo-34,8,L,True)
    for x in (a+11,c-12):
        for y in (b/2+10,0,d/2-10): leg(x,y,L)
        if lod<2:
            for s in (-1,1): beam((x,s*3,14),(x,(d/2-10)*s,L-22),3)
    for bounds in sides:
        x0,y0,x1,y1 = bounds
        s = 1 if y0>0 else -1
        inner,outer = (y0,y1) if s>0 else (y1,y0)
        name = 'north' if s>0 else 'south'
        pad = landing[name]
        px,py = X(pad['centre'][0]),Y(pad['centre'][1])
        w,g = map(cm,pad['size'])
        left,right = px-w/2,px+w/2
        assert L==Z(pad['centre'][2]) and outer==py-s*g/2
        floor(bounds,L,(4,2))
        floor((left,py-g/2,right,py+g/2),L,(1,1))
        rail(x0+6,inner+s*4,a-x0-10,0,5,L)
        rail(x0+6,outer-s*6,left-x0-9,0,2,L)
        rail(right+5,outer-s*6,x1-right-19,0,3,L)
        rail(left+4,py+s*(g/2-6),w-8,0,1,L)
        rail(right-5,min(outer,outer+s*(g-18))+s,0,g-20,1,L)
        for y in (inner+s*12,outer-s*12):
            cols = [x0+12,px-240,px-40,px+160,a+11,c-12]
            for x in cols: leg(x,y,L)
            if lod<2:
                for x in (cols[0],*cols[2:-1]): beam((x,y,12),(x+190,y,L-22),3)
        for x in (left+11,right-11): leg(x,py+s*(g/2-12),L)
        # Leave the end open only where the connecting flight meets this deck.
        flight = stairs['link_'+name]
        assert X(flight['foot'][0])==x0 and Y(flight['foot'][1])==(y0+y1)/2
        assert cm(flight['width']) == y1-y0
    for board in zone['paper_boards']:
        x,y,z = X(board[0]),Y(board[1]),Z(board[2])
        assert z==L+100
        back = abs(y)<abs(x)
        w,d = (126,184) if back else (184,126)
        block(x,y,z-3,w,d,6)
        solid(x,y,z-3,w,d,6,'shelf')
        for offset in (-75,75):
            s = 1 if y>0 else -1
            u,v = (x+45,y+offset) if back else (x+offset,y+s*45)
            block(u,v,L+42,7,7,106,'post')
            beam((u,v,L+26),(x-54 if back else u,v if back else y-s*54,L+94),3)


    # A gallery across the entrance. The two end bays alone carry the span.
    floor((ux,uy,vx,vy),H,(2,ceil((vy-uy)/245)))
    floor((west,mid-half,east,mid+half),H,(ceil((east-west)/230),2))
    link_lo,link_hi = sorted([s for s in stairs.values() if s['name'].startswith('link')],
                             key=lambda s:s['foot'][1])
    start = Y(link_lo['foot'][1])+cm(link_lo['width'])/2
    end = Y(link_hi['foot'][1])-cm(link_hi['width'])/2
    low = start-cm(link_lo['width'])
    high = end+cm(link_hi['width'])
    if low-uy>12: rail(vx-4,uy+6,0,low-uy-11,1,H)
    if vy-high>12: rail(vx-4,high+5,0,vy-high-11,1,H)
    rail(vx-4,start+5,0,end-start-10,ceil((end-start)/170),H)
    rail(ux+6,uy+6,0,mid-half-uy-1,ceil((mid-half-uy)/175),H,True)
    if vy-mid-half>12: rail(ux+6,mid+half-5,0,vy-mid-half-1,1,H)
    for s,y in ((1,vy),(-1,uy)):
        rail(ux+6,y-s*6,vx-ux-10,0,2,H)
        rail(west,mid+s*(half-5),east-west+6,0,ceil((east-west)/175),H)
    for x in (ux+12,vx-12):
        for y in (uy+12,low+12,start-12,end+12,high-12,vy-12): leg(x,y,H)
        if lod<2:
            for y,s in ((uy+12,1),(vy-12,-1)):
                beam((x,y,12),(x,y+s*(start-uy-24),H-22),3)
        # Riveted girders span above the fighter lane without a central stanchion.
        block(x,(end+start)/2,H-35,12,end-start+24,26)
    for y in (mid-half+14,mid+half-14):
        leg((west+east)/2,y,H)

    for name,f in stairs.items():
        x,y,z = X(f['foot'][0]),Y(f['foot'][1]),Z(f['foot'][2])
        sign,dy = f['direction']
        assert not dy and abs(sign)==1
        n,r,t,w = f['steps'],cm(f['rise']),cm(f['tread']),cm(f['width'])
        run,rise = n*t,n*r
        tip = x+sign*run
        old = name.startswith('original')
        earth = name.startswith('approach')
        if earth:
            pad = landing[name]
            p,q,u,v = rect(pad['rect'])
            assert (tip,y,z+rise,w)==(p,(q+v)/2,Z(pad['height']),v-q)
            # Earth is the walking surface between flights. Only the guards continue.
            for s in (-1,1):
                rail(p+4,y+s*(w/2-5),u-p-8,0,ceil((u-p)/200),z+rise)
        elif old:
            pad = landing[name.split('_')[1]]
            assert tip==X(pad['centre'][0])-cm(pad['size'][0])/2 and z+rise==L
        else:
            assert tip==vx and z+rise==H and z==L
        for i in range(n):
            a,h = x+sign*t*(i+.5),z+(i+1)*r
            block(a,y,h-3,t-.1,w-1.6,6,faces='fklrtb' if not lod else ('ftb' if sign>0 else 'ktb'))
            if not lod:
                block(a-sign*(t/2-2),y,h-6-(r-6)/2,4,w-6,r-6.2,'post')
        for s in (-1,1):
            b = y+s*(w/2-5)
            beam((x,b,z+7),(tip,b,z+rise-10),5)
            beam((x,b,z+96),(tip,b,z+rise+96),3)
            count = max(1,round(run/118))
            for i in range(count+1):
                dx = 4+(run-10)*i/count
                a,h = x+sign*dx,z+dx*r/t
                block(a,b,h+49,6,7,94,'bar')
            # The physical steps and both sloped guards share the stair surface.
    return {'Frame': (m,(0,0,0))}


kit.finish(build)
report = json.loads((here/'report.json').read_text())
spec['size_cm'] = [report['LOD0']['size_cm'][i] for i in (1,0,2)]
sys.path.insert(0,str(study))
from collision import compile_contacts
compile_contacts(spec,dict(kinds=kinds,feet=feet))
assert raw==zone_file.read_bytes(), 'Layout changed during generation'


