"""Blender 4.5. Trace the approved silhouette onto two perpendicular wall planes."""
import sys,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[3]/'.agents/skills/pryors-decor/scripts'))
from prop_kit import Kit
spec=dict(id='QuayHeron',family='QuayHeron',mount='wall',budget=4000,content='Interiors/Porto34',
          meshes={'':dict(collision=[])},lod_screen=[1,.23,.075])
(D/'prop.json').write_text(json.dumps(spec))
kit=Kit(__file__)
def build(lod):
    mesh=kit.mesh()
    def plate(mat,d,points,t=1.2,front=False,angle=0):
        pairs=list(zip(points[::2],points[1::2]))
        def vertex(x,y,h):
            z=(1145-y)*3.35/1060
            return (h/100,(456-x)*.95/268,z) if front else ((456-x)*2.85/684,-h/100,z)
        top=[Vector(vertex(x,y,d)) for x,y in pairs]
        bottom=[Vector(vertex(x,y,d-t)) for x,y in pairs]
        norm=Vector((1,0,0) if front else (0,-1,0))
        c,s=math.cos(angle),math.sin(angle)
        coords=[(x*c+y*s,y*c-x*s) for x,y in pairs]
        a,b,w,h=kit.regions[mat]
        def extent(k):
            vals=[p[k] for p in coords]
            return min(vals),max(vals)-min(vals)
        x0,w0=extent(0);y0,h0=extent(1)
        uv=[(a+w*(x-x0)/w0,b+h*(y-y0)/h0) for x,y in coords]
        tris=tessellate_polygon([[Vector((x,y,0)) for x,y in pairs]])
        for tri in tris:
            mesh.poly([top[i] for i in tri],[norm]*3,[uv[i] for i in tri])
            if not lod and t<d:
                mesh.poly([bottom[i] for i in tri],[-norm]*3,[uv[i] for i in tri])
        sign=1 if sum(x*v-y*u for (x,y),(u,v) in zip(pairs,pairs[1:]+pairs[:1]))>0 else -1
        for i in range(len(top)):
            j=(i+1)%len(top)
            edge=top[j]-top[i]
            n=edge.cross(norm).normalized()
            mid=(top[i]+top[j])/2
            q=Vector(vertex((pairs[i][0]+pairs[j][0])/2+sign*(pairs[j][1]-pairs[i][1]),(pairs[i][1]+pairs[j][1])/2-sign*(pairs[j][0]-pairs[i][0]),d))-mid
            if n.dot(q)<0:n=-n
            if lod==2 and t<3:continue
            u,v,_,_=kit.regions['iron' if mat not in ('wood','rubber','brass') else mat]
            l=min(490,edge.length*380)
            mesh.poly([top[i],top[j],bottom[j],bottom[i]],[n]*4,[(u,v),(u+l,v),(u+l,v+5*t),(u,v+5*t)])
    def disc(x,y,r,d,mat,front=False,count=8,t=1.4):
        pts=[]
        for i in range(count):
            a=math.tau*i/count
            pts.extend((x+r*math.cos(a),y+r*math.sin(a)))
        plate(mat,d,pts,t,front)
    def bar(x,y,u,v,r,d,mat='iron',front=False,t=2):
        a=math.atan2(v-y,u-x)
        dx,dy=-math.sin(a)*r,math.cos(a)*r
        plate(mat,d,[x+dx,y+dy,u+dx,v+dy,u-dx,v-dy,x-dx,y-dy],t,front,a)
    def gutter(x,y,u,v):
        # A rolled channel with a shallow crown and exposed oxidised lips.
        length=math.hypot(u-x,v-y)
        dx,dy=(v-y)/length,(x-u)/length
        a,b,w,h=kit.regions['white']
        count=8 if not lod else 4
        def rail(i):
            angle=2.6*(i/count-.5)
            shift=30*math.sin(angle)
            normal=Vector((-dx*math.sin(angle),-math.cos(angle),-dy*math.sin(angle))).normalized()
            def p(X,Y):
                return Vector(((456-X-dx*shift)*2.85/684,-.064-.027*math.cos(angle),(1145-Y-dy*shift)*3.35/1060))
            return p(x,y),p(u,v),normal,b+h*i/count
        for i in range(count):
            A,B,n,r=rail(i)
            C,E,m,s=rail(i+1)
            mesh.poly([A,B,E,C],[n,n,m,m],[(a,r),(a+w,r),(a+w,s),(a,s)])
        for i in (0,count):
            A,B,n,r=rail(i)
            lip=7.44+(.32 if x in (611,663,544) else 0)
            bar(456-A.x*240,1145-A.z*1060/3.35,456-B.x*240,1145-B.z*1060/3.35,1.8,lip,'iron',t=1.2)
    # Backing and stacked feathers.
    plate('iron',3,[551,635,594,497,707,439,810,432,956,507,1073,660,1140,770,932,729,781,759,641,767,575,730],3.2)
    plate('rib',5,[581,608,782,548,806,728,739,754,645,764,586,735],2.1)
    plate('steel',5.5,[779,615,949,681,930,729,790,748],2.3)
    if not lod:
        for i in range(4):
            bar(629,666+19*i,774,655+19*i,4,5.63,'steel',t=.86)
        for x,y,length in [(568,723,98),(845,741,78)]:
            plate('iron',.43,[x-4,y,x+5,y,x+2,y+length*.6,x-1,y+length],.5)
    plate('blue',5.9,[801,567,958,595,1140,770,1007,731,921,690],2.4)
    if lod<2:
        plate('wood',6.5,[770,573,965,602,1108,713,1044,700,871,638],1.7,angle=.34)
        plate('rib',7,[680,552,860,604,1012,723,892,691,703,613],1.5,angle=-1.24)
    plate('wood',7.9,[682,530,905,527,1067,621,1072,634,1004,638,801,591,708,570],1.5,angle=.22)
    plate('blue',8.9,[619,558,685,476,797,437,889,456,970,499,1041,586,828,554,715,558,665,610],1.5)
    if lod<2:
        plate('steel',9.4,[599,534,635,482,709,447,790,425,848,429,933,467,1008,531,941,497,823,457,747,466,644,509],1)
        bar(908,477,900,557,3,9.7)
    plate('wood',10.7,[590,557,599,535,753,469,823,454,852,462,864,488,840,510,640,610,611,601],2,angle=-.41)
    # Enamel sections and rubber crown.
    plate('white',6,[455,135,556,100,626,110,684,174,716,245,699,345,625,435,583,552,593,653,649,747,574,729,526,677,487,548,508,447,599,321,631,246,605,196,566,193,455,242],6.1)
    plate('rubber',9,[450,130,555,91,606,85,687,96,789,122,674,110,793,153,666,127,582,115,450,170],3.2)
    if lod<2:
        for x,y,u,v in [(459,181,603,140),(611,155,669,222),(675,240,667,318),(663,331,603,416),(591,434,545,527),(544,548,564,635),(573,656,612,714)]:
            gutter(x,y,u,v)
        for x,y,u,v in [(607,119,625,194),(640,260,715,255),(614,337,685,363),(546,397,615,425),(495,501,592,513),(506,608,589,581),(537,687,605,648)]:
            bar(x,y,u,v,5,9.5,t=1.6)
            if not lod:disc(x,y,5,10.3,'steel')
    # The folded cheek overlaps the return at the arris.
    plate('white',12,[286,234,307,157,369,116,456,133,481,146,481,230,430,240,349,298,305,266],12.2,True)
    plate('rubber',14,[289,200,312,148,365,110,410,103,457,127,463,163,381,159,330,192],3,True)
    plate('iron',13,[188,535,236,353,294,217,347,274,265,388],6,True)
    if lod<2:
        bar(303,264,210,478,5,14,'rubber',True)
        bar(311,271,211,488,2,14.4,'brass',True)
        bar(377,160,397,244,5,14.6,'iron',True,3)
    for r,d,m in [(31,16,'rubber'),(23,18,'brass'),(12,20,'rubber')]:
        disc(333,202,r,d,m,True,[20,10,7][lod],2.6)
    disc(330,198,4,20.8,'steel',True)
    if lod:
        disc(613,563,5,11,'iron',count=6)
    if not lod:
        for x,y in [(309,180),(420,150),(436,214),(359,257),(304,280)]:
            disc(x,y,5,15,'steel',True,6,3.2)
        for x,y,d in [(613,563,11),(832,481,11),(772,491,11),(950,535,9.5),(677,732,6),(755,730,6),(732,616,8),(881,655,8),(837,710,6),(893,477,10),(853,564,8.7),(945,599,8.7),(694,469,10)]:
            disc(x,y,5,d,'iron',count=6)
    # Legs, couplings and articulated toes.
    for x,k,f in [(653,661,605),(768,776,798)]:
        bar(x,747,k,893,10,5.6,t=5.8)
        bar(k,885,f,1082,10,5.9,t=6.1)
        if lod<2:
            for a,b in [(x,766),(k,889),(f,1076)]:
                bar(a,b-12,a,b+12,17,7.4,'iron',t=4)
                if not lod:disc(a,b,6,8,'brass',count=6)
            if not lod:
                bar(x-6,780,k-6,872,2.4,6.1,'blue')
                bar(k-5,904,f-5,1058,2.5,6.3,'blue')
        for j,(dx,dy) in enumerate([(-102,33),(-78,59),(-44,67),(38,30)]):
            if lod==2 and j==1:continue
            u,v=f+dx,1078+dy
            bar(f,1076+j*2,u+(10 if dx<0 else -10),v-10,5,6.6+j*.65,t=2)
            bar(u+(10 if dx<0 else -10),v-10,u,v-2,2.828427,6.94+j*.65,t=2)
    return {'Body':(mesh,(0,0,0))}
kit.finish(build)
size=json.loads((D/'report.json').read_text())['LOD0']['size_cm']
spec['size_cm']=[size[1],size[0],size[2]]
(D/'prop.json').write_text(json.dumps(spec,indent=2))
