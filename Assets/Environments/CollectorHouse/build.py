"""Private collector's residence. Rebuild with Blender in background, centimetres."""
import bpy, json, math, sys
from pathlib import Path
from math import sin,cos,pi,radians
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
sys.dont_write_bytecode=True
import geometry as g
from geometry import box,beam,face
tables=json.loads((D/'tables.json').read_text())
bounds=[]
lights=[]
def block(x,y,z,w,d,h):
    if not g.lod: bounds.append([x,y,z,w,d,h])
def glass(x1,x2,y,b,t,axis):
    pts=[(x1,y,b),(x2,y,b),(x2,y,t),(x1,y,t)]
    if axis: pts=[(v,u,z) for u,v,z in pts]
    uv=[(.002,.005),(.175,.005),(.175,.217),(.002,.217)]
    face('Marks',pts,uv,True)
    face('Marks',pts[::-1],uv[::-1],True)

def outside():
    # Projecting sills, green steel windows and deep reveals cut through all four facades.
    for swap,limit,depth in [(False,2280,1540),(True,1550,2290)]:
        for sign in (-1,1):
            y=depth*sign
            front=not swap and sign==-1
            def slab(tag,x,z,w,h,th=20,offset=0):
                if swap: box(tag,y+sign*offset,x,z,th,w,h)
                else: box(tag,x,y+sign*offset,z,w,th,h)
            def plaster(a,b,l,h):
                if b-a<=.01 or h-l<=.01:return
                slab('render',(a+b)/2,(l+h)/2,b-a,h-l)
                slab('Plaster',(a+b)/2,(l+h)/2,b-a,h-l,.5,-10.25)
                if l<75:
                    slab('stone',(a+b)/2,(75+l)/2,b-a,75-l,7,13.4)
            if swap:
                spans=[(x-116,x+116) for x in (-1190,-735,-285,285,735,1190)]
            else:spans=sorted((s*x-120,s*x+120) for x in (696,1100,1504,1990) for s in (-1,1))
            for level in range(2):
                start=-limit
                low=450*level
                for a,b in sorted(spans+([] if swap else [(-440,440)])):
                    plaster(start,a,low,low+450)
                    central=a==-440 and not swap
                    bottom=low+(8 if central and not level else 86)
                    top=low+(427 if central else 384)
                    if central and level:bottom=low
                    if central and not level:top=450
                    if not central or level:
                        plaster(a,b,low,bottom)
                        if not central:slab('stone',(a+b)/2,bottom-6,b-a+18,12,44,6)
                    plaster(a,b,top,low+450)
                    n=8 if central else 3
                    for i in range(n):
                        p=a+(b-a)*i/n
                        q=a+(b-a)*(i+1)/n
                        if central and not level and p<80 and q>-80:
                            glass(max(-80,p),min(80,q),y,288,top,swap)
                            if p<-80: glass(p,-80,y,bottom,top,swap)
                            if q>80: glass(80,q,y,bottom,top,swap)
                        else:glass(p,q,y,bottom,top,swap)
                    for i in range(n+1):
                        p=a+(b-a)*i/n
                        base=288 if central and i==4 and not level else bottom
                        if g.lod<2 or i in (0,n) or central:
                            slab('p_green',p,(base+top)/2,7 if i in (0,n) else 4,top-base,14)
                    for z in [bottom+3,top-4,low+311] + ([low+186] if not central and g.lod==0 else []):
                        if central and z==11:
                            for s in (-1,1): slab('p_green',s*264,z,353,7,12)
                        else:slab('p_green',(a+b)/2,z,b-a,7,12)
                    if not central and g.lod<2:
                        for edge in (a+16,b-16):
                            for j in range(3 if not g.lod else 1):
                                slab('K_linen',edge+(j-1)*9,(top+bottom)/2,10 if not g.lod else 26,top-bottom-5,6,-18-2*(j%2))
                    start=b
                plaster(start,limit,low,low+450)
            if not swap:
                for s in (-1,1):slab('walnut',s*85,149,10,282,29)
                slab('walnut',0,294,180,12,29)
                for s in (-1,1):
                    for x in [490,900,1300,1748,2235]:
                        slab('wall',s*x,473,53,790,32,14)
                        slab('stone',s*x,54,65,108,36,14)
                        slab('wall',s*x,857,73,28,40,14)
                    slab('stone',s*1980,450,581,36,220,108)
                    for xp in (1715,2245):
                        slab('stone',s*xp,403,54,61,126,60)
                    if g.lod<2:
                        for u in range(17):slab('p_green',s*(1710+u*34),527,4,119,5,205)
                        for xp in (1710,2254):
                            for zz in (481,582):slab('p_green',s*xp,zz,5,6,197,108)
                            for v in range(6):slab('p_green',s*xp,528,4,115,5,15+v*32)
                    for zz in (478,551,584):slab('p_green',s*1982,zz,553,5,6,205)
            slab('wall',0,886,2*limit+38,30,65,8)
            slab('stone',0,908,2*limit+47,12,84,12)
    # Entry portico. The access key rests on the narrow granite console.
    box('stone',-230,-1590,102,148,74,12)
    box('stone',-230,-1574,50,87,45,95)
    block(-230,-1588,54,148,74,108)
    for x in (-593,-372,372,593):
        box('stone',x,-1820,471,86,86,918)
        block(x,-1820,473,87,87,920)
        for z in (50,886):box('wall',x,-1820,z,106,108,76)
        for dx in (-8,8):box('brass',x+dx,-1864,490,5,3,643)
        if not g.lod:
            for z in range(130,851,84):box('p_grey',x,-1820,z,86.6,86.6,.8)
    box('wall',0,-1699,936,1390,416,46)
    box('stone',0,-1699,965,1420,445,12)
    box('stone',0,-1746,4,1430,398,8)
    box('steel',0,-1755,901,115,115,24)
    box('lamp',0,-1755,884,98,98,12)
    for s in (-1,1):
        for y in (-1569,1569):
            beam('p_green',(s*1645,y,6),(s*1645,y,881),7)
            if not g.lod:
                for z in range(60,856,160):box('steel',s*1645,y,z,20,20,4)
        box('wall',s*2000,484,1025,116,112,362)
        box('stone',s*2000,484,1202,138,130,24)
        for x in (-32,32):box('p_grey',s*2000+x,484,1232,45,65,50)
    # Four roof slopes. The two end hips meet a terracotta ridge.
    a,b,c,d,e,f=(-2345,-1598,914),(2345,-1598,914),(2345,1598,914),(-2345,1598,914),(-1240,0,1244),(1240,0,1244)
    for points in [(a,b,f,e),(b,c,f),(c,d,e,f),(d,a,e)]:
        # Courses follow each slope, so the end hips are not laid sideways.
        end=points[0][0]==points[1][0]
        run=math.hypot((1105 if end else 1598),330)/(1105 if end else 1598)
        face('RoofTile',points,[(p[1],(2345-abs(p[0]))*run) if end else (p[0],(1598-abs(p[1]))*run) for p in points])
    for p,q in ((a,e),(b,f),(c,f),(d,e),(e,f)):beam('wood',p,q,10,7)
    if g.lod==0:
        for i in range(-40,41):
            x=i*56
            for sign in (-1,1):
                k=min(1.,(2345-abs(x))/1105.)
                beam('wood',(x,sign*1598,913),(x,sign*1598*(1-k),913+k*330),2.1,4,False)


def rooms():
    # A gallery around the stair gives both wings a continuous route.
    box('Boards',0,0,4,4599,3099,8)
    block(0,0,4,4600,3100,8)
    for x1,x2,y1,y2 in ((-2280,-308,-1530,1530),(308,2280,-1530,1530),(-308,308,-1530,-490),(-308,308,510,1530)):
        box('Plaster',(x1+x2)/2,(y1+y2)/2,444,x2-x1,y2-y1,28,skip='t')
        face('Boards',[(x1,y1,458),(x2,y1,458),(x2,y2,458),(x1,y2,458)])
        block((x1+x2)/2,(y1+y2)/2,444,x2-x1,y2-y1,28)
    box('Plaster',0,0,894,4560,3060,12)
    block(0,0,894,4600,3100,12)
    for s in (-1,1):
        block(s*2290,0,450,20,3100,900)
        block(0,s*1540,594,4600,20,612)
        for side in (-1,1):block(side*1180,s*1540,144,2200,20,288)
    for floor in (8,458):
        top=430 if floor==8 else 888
        for sign in (-1,1):
            # Paired wide cased openings, tall coffered frames and dado rails.
            x=sign*700
            def span(x,y,w,d,h):
                mid=(h+top)*.5
                box('Plaster',x,y,mid,w,d,top-h)
                block(x,y,mid,w,d,top-h)
                if h==floor:
                    for z,t,l in ((10,'walnut',20),(100,'wood',6),(top-floor-18,'p_cream',18)):
                        box(t,x,y,floor+z,w+4,d+4,l)
            for a,b in [(-1530,-1030),(-570,570),(1030,1530)]:
                span(x,(a+b)/2,22,b-a,floor)
            for y in (-800,800):
                span(x,y,22,460,floor+326)
                for side in (-1,1):box('walnut',x,y+side*231,floor+163,32,14,326)
                box('walnut',x,y,floor+330,35,493,17)
            for a,b in ((711,1270),(1730,2280)):span(sign*(a+b)/2,0,b-a,22,floor)
            span(sign*1500,0,460,22,floor+326)
            for xc in (1270,1730):box('walnut',xc*sign,0,floor+163,14,32,326)
            box('walnut',1500*sign,0,floor+330,493,35,17)
            # Pilasters carry the inner beams across the entrance salon.
            for yy in (-1180,-410,410,1180):
                box('walnut',sign*677,yy,(floor+top)/2,28,55,top-floor)
                if g.lod==0:box('brass',sign*662,yy,(floor+top)/2,3,7,top-floor-53)
            for sx in (-1,1):
                for yy in (220,1340):
                    box('p_cream',sign*1495,sx*yy,top-12,1568,25,24)
                for xx in (870,2130):box('p_cream',sign*xx,sx*775,top-13,25,1522,26)
    # The repeated solid treads sit over one continuous server-side ramp.
    for i in range(24):
        y=-450+40*i+20
        top=8+(i+1)*18.75
        box('walnut',0,y,(top+3)/2,454,40,top-13,skip='tu')
        box('wood',0,y-1,top-2.5,460,42,5)
        box('felt',0,y-1,top+.6,262,42,1.2)
        box('felt',0,y-22.8,top-9,262,1.2,19)
        if g.lod<2:
            for x in (-115,115):
                box('brass',x,y-1,top+1.4,3.8,42,.4)
                box('brass',x,y-23.7,top-9,3.8,.4,19)
    for s in (-1,1):
        for i in range(25):
            z=8+i*18.75
            beam('p_green',(s*220,-450+40*i,z),(s*220,-450+40*i,z+109),4 if i%4 else 6)
        for z,r,t in [(106,7,'walnut'),(98,3,'brass'),(41,3,'p_green')]:
            beam(t,(s*220,-450,8+z),(s*220,510,458+z),r,8)
        box('walnut',s*220,-450,72,27,28,128)
        box('brass',s*220,-450,137,32,32,8)
        box('walnut',s*264,10,441,88,1000,34)
        block(s*265,10,287,88,1000,558)
        for i in range(21):
            y=-490+i*50
            box('p_green',s*275,y,510,6,6,105)
        for z in (474,535,565):box('walnut' if z==565 else 'p_green',s*275,10,z,9,1008,7)
    for i in range(12):box('p_green',-275+i*50,-490,510,6,6,105)
    for z in (474,535,565):box('walnut' if z==565 else 'p_green',0,-490,z,555,10,7)
    block(0,-490,510,550,10,109)
    # Inlaid circulation strips on the two landings.
    for f in (8,458):
        for y in (-1050,1000):
            box('felt',0,y,f+.55,338,905,1)
            for s in (-1,1):box('brass',s*155,y,f+1.2,4,905,.3)
        for x in (-1470,1470):
            for y in (-780,780):
                box('felt',x,y,f+.7,900,627,1.25)
                for s in (-1,1):
                    box('b_wood',x+s*432,y,f+1.5,7,608,.6)
                    box('b_wood',x,y+s*291,f+1.5,865,7,.6)
        for x in (-1730,-1130,1130,1730):
            for y in (-1040,-466,466,1040):
                pendant(x,y,f+422,79)
        for x,y in [(-420,-936),(420,-936),(-420,952),(420,952)]:
            pendant(x,y,f+422,110)
    # Brass suspended ring between two storeys.
    for z,r,n in [(715,166,18),(660,112,12),(613,67,8)]:
        for i in range(n):
            angle=2*pi*i/n
            p=(r*cos(angle),r*sin(angle),z)
            q=(r*cos(angle+2*pi/n),r*sin(angle+2*pi/n),z)
            beam('brass',p,q,4,5,False)
            if not i%2:beam('lamp',p,(p[0],p[1],z+24),6,7)
            if i%(n//2)==0:beam('brass',p,(0,0,886),2,4)
    if not g.lod:lights.append((0,0,572,902,170))
    for label,x,y,z,w,d,style in tables:
        floor=8 if z<440 else 458
        h=z-floor
        # The top of the runner or the unlined stone is the placement plane.
        block(x,y,floor+h/2-.45,w,d,h-.9)
        box('walnut',x,y,z-10,w-8,d-7,14)
        box('stone' if style==2 else 'wood',x,y,z-3.5,w,d,6)
        box(('felt','felt','stone','walnut')[style],x,y,z-.32,w-10,d-8,.64)
        if g.lod<2:
            for s in (-1,1):
                box('brass',x,y+s*(d/2-5),z-.23,w-7,1.8,.4)
                box('brass',x+s*(w/2-6),y,z-.23,2,d-9,.4)
        for s in (-1,1):
            if style==2:
                box('walnut',x+s*w*.25,y,floor+(h-12)/2,w*.48,d-9,h-12)
                if g.lod<2:
                    box('b_wood',x+s*w*.25,y-d/2+4,floor+h*.46,w*.44,2,h-27)
                    box('pull',x+s*9,y-d/2+2,floor+h*.5,4,5,15)
            else:
                for t in (-1,1):
                    px=x+s*(w/2-12)
                    py=y+t*(d/2-12)
                    box('walnut',px,py,floor+(h-9)/2,12,12,h-9)
                    if g.lod<2:box('brass',px,py,floor+4,12.5,12.5,8)
                if style==1:box('walnut',x+s*(w/2-12),y,floor+18,10,d-23,9)
        if style==1:box('walnut',x,y,floor+18,w-19,9,8)

def pendant(x,y,ceiling,cd):
    if not g.lod:lights.append((x,y,ceiling-106,714,cd))
    if g.lod<2:
        beam('black',(x,y,ceiling),(x,y,ceiling-64),2,5)
        beam('p_cream',(x,y,ceiling-61),(x,y,ceiling-94),34,12)
        beam('lamp',(x,y,ceiling-94),(x,y,ceiling-96),32,12)


full=[]
for g.lod in range(3):
    for name,make in (('Exterior',outside),('Gallery',rooms)):
        g.F=[]
        make()
        ob=g.assemble(f'SM_Collector{name}_LOD{g.lod}')
        if g.lod:ob.hide_render=True;ob.hide_set(True)
        else:full.append(ob)
bpy.ops.object.select_all(action='DESELECT')
for ob in full: ob.select_set(True)
bpy.context.view_layer.objects.active=full[0]
bpy.ops.export_scene.gltf(filepath=str(D/'CollectorHouse.glb'),use_selection=True,export_tangents=True,export_vertex_color='NONE')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'CollectorHouse.blend'))
(D/'mesh.json').write_text(json.dumps(g.info,indent=2))
def macro(tag,v):return tag+'('+','.join(str(q) for q in v)+')'
inc=['// Generated from the physical supports and rooms in CollectorHouse/build.py.']
inc.extend(macro('COLLECTOR_BLOCK',v) for v in bounds)
inc.extend(macro('COLLECTOR_LAMP',v) for v in lights)
(g.ROOT/'Source/Pryors/Visuals/CollectorRooms.inl').write_text('\n'.join(inc)+'\n')
print('COLLECTOR MODEL PASS',len(bounds),len(lights),g.info)
