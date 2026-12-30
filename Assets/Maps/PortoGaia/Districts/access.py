"""Verify the rotated and enlarged sites with the original player capsule.

The route fixtures retain the local axes and centimetres of the individual
Porto installers. Collision heights are sampled on the loaded map.
"""
import json
import math
import plan

NAMES = {
    2:'SerraPilar', 3:'Clerigos', 4:'Cathedral', 5:'SaoBento',
    9:'Hall', 10:'Market', 11:'Bookshop', 12:'Palace', 13:'Church',
    14:'Chapel', 18:'BeiraRio', 22:'CasaDaMusica'
}
WALKS = {
    2:[[(-1940,y,0),(1940,y,0)] for y in (-1160,1170)],
    3:[[(-1480,y,0),(1480,y,0)] for y in (-855,855)],
    4:[[(-1450,-810,0),(-1450,810,0)],[(1330,-810,0),(1330,810,0)]],
    5:[[(-1700,y,0),(1700,y,0)] for y in (1080,1180)]+
      [[(x,1150,0),(x,730,0)] for x in (-760,0,219,760)],
    9:[[(0,1100,0),(700,1100,0)]],
    12:[[(-1600,y,0),(1600,y,0)] for y in (1080,1160)],
    13:[[(-1700,0,0),(-1700,1180,0),(1550,1180,0)]],
    14:[[(-1450,-600,0),(-1450,760,0),(1300,760,0)]],
    18:[[(0,-960,-305),(0,-899,-298),(0,-568,0),(0,667,0),(0,899,-56),(0,960,-47)],
        [(-2050,0,-106),(-1999,0,-108),(-1825,0,0),(-1580,0,0),(-1580,-220,0)],
        [(-1580,-220,0),(1580,-220,0)],[(-1580,230,0),(1580,230,0)]],
    22:[[(1100,1250,0),(1100,-1600,0),(0,-1600,0)]]
}
STAIRS = {
    3:[(1301+32*j,0,128-16*j) for j in range(8)],
    4:[(-94*(13.76-.34*j-.17),-80,15.04*(j+1)) for j in range(5)],
    9:[(0,960-35*j,10*(j+1)) for j in range(7)],
    13:[(-1500,0,15),(-1450,0,30),(-1390,0,45)]
}


def verify(world):
    import unreal as ue
    from placement import tagged, v, TRACE
    import porto10
    # The bookshop module tests both floors and both directions, including stairs.
    routes = {**WALKS,10:list(porto10.routes()),11:[]}
    counts = {}
    failed = []
    for site, name in NAMES.items():
        label = f'Porto{site:02}_{name}'
        actor, = [a for a in tagged(f'Porto{site:02}') if a.get_actor_label()==label]
        lot, sx, sy, sz, dx, dy = plan.SITES[site]
        x, y, angle = plan.axes(lot)
        z = plan.LOTS[lot]['base']
        if site == 14:
            dx -= .5
            dy += 3.4
        u,w = plan.offset(angle,dx,dy)
        x,y = x+u,y+w
        if site == 9:
            angle += 180.
        if site == 18:
            z = 8.1
        if site == 22:
            x,y,z,angle = plan.MUSIC
        if site in plan.MOVED:
            x,y,z,angle=plan.MOVED[site]
        if site == 11:
            z += .07*sz  # The bookshop fixture starts on the raised shop floor.
        assert (actor.get_actor_location()-v(x,y,z)).length()<1.,label
        rot = actor.get_actor_rotation().yaw
        assert abs((rot-angle+180)%360-180)<.1,(label,rot,angle)
        if site == 2:
            angle = 0.  # The separate terrace uses world-aligned paths.
        def local(a,b,c):
            r,t = plan.offset(angle,a*sx,b*sy)
            return ue.Vector(100*x+r,100*y+t,100*z+c*sz)
        def ground(p,up=65,down=65):
            hit = ue.SystemLibrary.line_trace_single(world,p+ue.Vector(0,0,up),p-ue.Vector(0,0,down),*TRACE)
            assert hit, ('floor',p)
            return hit.to_tuple()[5].z
        count = 0
        for ri,path in enumerate(routes[site]):
            prev = None
            try:
                for a,b in zip(path,path[1:]):
                    n = math.ceil(math.dist(a,b)*max(sx,sy,sz)/15)
                    lift = 17
                    if site == 11 and a[2] != b[2]:
                        # Tread centres straddle UCX seams. Keep rays off the
                        # midpoint and lift the full capsule one scaled riser.
                        n |= 1
                        lift = 17*sz + 2
                    for j in range(int(prev is not None),n+1):
                        p = local(*(u+(w-u)*j/n for u,w in zip(a,b)))
                        h = ground(p)
                        assert abs(h-p.z)<36,('elevation',p,h)
                        q = ue.Vector(p.x,p.y,h)
                        if prev is not None:
                            assert abs(prev.z-h)<35,('step',prev,q)
                            head = max(prev.z,h)+96+lift
                            block = ue.SystemLibrary.capsule_trace_single(world,ue.Vector(prev.x,prev.y,head),
                                ue.Vector(q.x,q.y,head+1),42,96,*TRACE)
                            assert not block,('capsule',q,block.to_tuple()[-5:])
                            count += 1
                        prev = q
            except AssertionError as error:
                failed.append((name,ri,str(error)))
        try:
            for a,b,h in STAIRS.get(site,[]):
                p = local(a,b,h)
                actual = ground(p)
                assert abs(actual-p.z)<2,(p,actual)
            if site == 22:
                # Check each tread at its centre. At -1070 the ray would run
                # exactly between two adjacent collision boxes.
                tread_centres=[-1194+31*(i+.5) for i in range(12)]
                profile = [ground(local(0,b,90),220,180) for b in [-1250,*tread_centres,-800,-680]]
                for i,height in enumerate(profile[1:13]):
                    assert abs(height-100*z-(2.5+183.5*(i+1)/12)*sz)<2,(i,height)
                assert abs(profile[-1]-profile[0]-186*sz)<20 and max(map(lambda t:abs(t[0]-t[1]),zip(profile,profile[1:])))<35,profile
        except AssertionError as error:
            failed.append((name,'steps',str(error)))
        counts[name] = count
    ue.log(f'LANDMARKS site access {counts} issues {failed}')
    assert not failed, failed
    return counts
