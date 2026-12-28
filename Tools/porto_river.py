"""Build the approved Porto terrain with the shared city builder."""
import json
from math import atan2, degrees, dist, hypot
from collections import defaultdict


def assemble(api):
    ue=api['ue']
    folder=api['ROOT']/'Assets/Maps/PortoGaia/River'
    def read(name):
        return json.loads((folder/name).read_text(encoding='utf8'))
    plan=read('layout.json')
    data=read('terrain.json')
    layers=(folder/'surfaces.bin').read_bytes()
    pos=data['positions']
    vertices=list(zip(pos[::3],pos[2::3],pos[1::3]))
    indices=data['indices']
    assert len(layers)*3==len(indices)
    for layer,color in enumerate(('biscuit','pearl','shale')):
        mesh=ue.DynamicMesh()
        buf=[]
        for i,k in enumerate(layers):
            if k!=layer:continue
            a,b,c=(vertices[j] for j in indices[i*3:i*3+3])
            # The source exchanges Y and Z, reversing the triangle winding.
            buf.extend((a,b,c))
            if len(buf)>=30000:
                api['merge'](mesh,buf)
                buf=[]
        api['merge'](mesh,buf)
        api['save']('RiverGround'+str(layer),mesh,color,True)
    groups=defaultdict(list)
    def box(color,x,y,z,w,d,h,yaw=0,pitch=0,solid=True):
        groups[color,solid,int(x//180),int(y//180)].append(api['transform'](x,y,z,w,d,h,yaw,pitch))
    def beam(a,b,w,color):
        x,y,z=a
        u,v,t=b
        box(color,(x+u)/2,(y+v)/2,(z+t)/2,dist(a,b),w,w,degrees(atan2(v-y,u-x)),degrees(atan2(t-z,hypot(u-x,v-y))))
    box('wave',0,0,-.55,5000,5000,1,solid=False)
    reserved=set(read('game.json')['reserved'])
    for i,b in enumerate(plan['buildings']):
        if i in reserved:continue
        a,c,e,f=b['p'][:4]
        x,y=(a[0]+e[0])/2,(a[1]+e[1])/2
        w,d=dist(a,c),dist(c,e)
        yaw=degrees(atan2(c[1]-a[1],c[0]-a[0]))
        bottom=b['low']-1
        top=b['base']+b['floors']*3.35+.55
        box(('ivory','sand','salmon','oat','pearl')[i%5],x,y,(top+bottom)/2,w,d,top-bottom,yaw)
        for sign in (-1,1):
            box('terracotta',x+sign*(e[0]-c[0])/4,y+sign*(e[1]-c[1])/4,top+.65,hypot(d/2,1.3)+.3,w+.35,.24,yaw+90,-sign*degrees(atan2(1.3,d/2)))
            for j in range(max(1,int(w/3.5))):
                t=(j+.5)/max(1,int(w/3.5))-.5
                for floor in range(b['floors']):
                    box('shade',x+t*(c[0]-a[0])+sign*(e[0]-c[0])*.501,y+t*(c[1]-a[1])+sign*(e[1]-c[1])*.501,b['base']+floor*3.35+1.85,1.2,.12,1.85,yaw,solid=False)
    for r in plan['access']+[r for r in plan['roads'] if r['kind'] in ('upper','lower')]:
        (x,y),(u,v)=r['p'][0],r['p'][-1]
        z,w=r['z'],r['w']
        length=hypot(u-x,v-y)
        dx,dy=(u-x)/length,(v-y)/length
        yaw=degrees(atan2(dy,dx))
        def strip(offset,width,height,level,color):
            box(color,(x+u)/2-dy*offset,(y+v)/2+dx*offset,level,length,width,height,yaw)
        strip(0,w,1,z-.5,'shale')
        for side in (-1,1):
            strip(side*w*.45,w*.1,.18,z,'pearl')
            strip(side*(w/2-.16),.32,1.18,z+.59,'ink')
        if r['kind']=='access':
            for s in range(20,int(length),35):
                box('shade',x+s*dx,y+s*dy,(z-6)/2,3,14,z+4,yaw)
            box('ivory',u-25*dx,v-25*dy,z+.012,.45,w*.8,.02,yaw,solid=False)
    for x in (-11.1,11.1):
        for y in range(-120,120,6):
            a=40.8-37.3*(y/120)**2
            b=40.8-37.3*((y+6)/120)**2
            for h in (0,-3.3):beam((x,y,a+h),(x,y+6,b+h),.8,'ink')
            beam((x,y,a),(x,y+6,b-3.3),.32,'ink')
            beam((x,y,a-3.3),(x,y+6,b),.32,'ink')
            if y%12==0:beam((x,y,a),(x,y,44),.6,'ink')
        for y in (-300,-240,-180,-120,120,180,240,300):
            beam((x,y,-3),(x,y,44),2,'shade')
    cube=api['load']('/Engine/BasicShapes/Cube')
    for (color,solid,x,y),items in groups.items():
        api['group'](f'Porto {color} {x} {y}',cube,api['load'](api['CLAY']+'M_'+color),items,solid_block=solid,reach_m=180 if color=='shade' and not solid else 0)
    for entry in read('arrivals.json'):
        x,y,z,yaw=entry['slots'][1]
        api['spawn'](ue.PlayerStart,'Arrival '+str(entry['id']),x,y,z+1.05,yaw=yaw,extra=['PortoRiver'])
