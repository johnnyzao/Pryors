"""Parametric V3 joinery, in metres. +Y faces the street. Unreal clockwise faces."""


def build(key,close):
    faces=[]
    def box(x0,x1,y0,y1,z0,z1,tile=6,part=(0,0,1,1),sides='fbtLR',angle=0):
        width=240 if tile==7 else 160 if tile>=5 else 328
        left=352 if tile==7 else 856 if tile==6 else tile%3*344
        top=512 if tile>=3 else 0
        def uv(u,v):
            l,t,r,b=part
            return [(left+4+width*(l+(r-l)*u))/1024,(top+8+496*(t+(b-t)*v))/1024]
        def point(x,y,z):
            return [x,y+(x-(x0+x1)/2)*angle,z]
        p=[point(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x0,y1),(x1,y1),(x1,y0))]
        for name,ids in zip('fbtLR',[(1,2,6,5),(3,2,1,0),(4,5,6,7),(0,1,5,4),(2,3,7,6)]):
            if name not in sides:continue
            uvs=[uv(0,1),uv(1,1),uv(1,0),uv(0,0)]
            if tile==7:
                # The dedicated lintel patch has equal texel density on all five faces.
                from math import dist
                a,b,c=[p[i] for i in ids[:3]]
                dx,dz=dist(a,b)/2.,dist(b,c)/2.
                uvs=[uv(.01,.02+dz),uv(.01+dx,.02+dz),uv(.01+dx,.02),uv(.01,.02)]
            elif name!='f' and tile!=6:
                uvs=[uv(u*.028,v*.03) for u,v in ((0,1),(1,1),(1,0),(0,0))]
            for indices in ((0,1,2),(0,2,3)):
                faces.append([[p[ids[i]] for i in indices],[uvs[i] for i in indices]])
    door=key=='Door0'
    n=-1 if door else int(key[-1])
    tile=3 if door else (0,1,2,1,2,0)[n]
    w=1.49 if door else 1.31
    low,high=(0,2.62) if door else (.07,1.89)
    depth=.083 if door else .073
    def panel(l,t,r,b,front,back=depth,sides='fbtLR'):
        box((l-.5)*w,(r-.5)*w,back,front,high-b*(high-low),high-t*(high-low),tile,(l,t,r,b),sides)
    if door:
        box(-.97,.97,-.13,.385,2.62,2.92,tile=7)
        box(-.89,.89,-.03,.185,-.06,.042,part=(0,.04,1,.21),sides='ftLR')
    else:
        box(-.84,.84,-.10,.46,-.07,.07,tile=7)
        box(-.805,.805,-.06,.26,1.89,2.,tile=7)
    for s in (-1,1):
        a,b=sorted([s*w/2,s*(.89 if door else .765)])
        box(a,b,-.03,.19 if door else .15,low,high,sides='fLR')
    panel(0,0,1,1,depth,0,'f')
    if door:
        # One 64 mm brass knob on the plate. The head projects 62 mm
        # at the saved 0.63 depth scale. The lintel keeps the old envelope.
        from math import cos,sin,tau
        count=8 if close else 5
        cx,cz=.065*w,high-.583*high
        def rim(j):
            t=tau*j/count
            return [cx+.032*cos(t),depth+.058,cz+.032*sin(t)]
        def brass(p):
            return [(4+328*(.565+(p[0]-cx)*.29))/1024,(520+496*(.583-(p[2]-cz)*.27))/1024]
        for j in range(count):
            for a,b,y in [(j,j+1,depth+.099),(j+1,j,depth-.006)]:
                tri=[rim(a),rim(b),[cx,y,cz]]
                faces.append((tri,[brass(p) for p in tri]))
    elif close and n!=3:
        panel(.48,.04,.52,.946,.155,depth,'fLR')
        if n==2:
            # The lower rail is solid on every layout, including tall panes.
            panel(.061,.923,.939,.945,.126,depth,'fbt')
    if n in (0,3,4,5):
        for s in (-1,1):
            if (n==4 and s>0) or (n==5 and s<0):continue
            outer=.6325 if n==3 else 1.2269746065 if n==0 else 1.2032337189
            inner=.0075 if n==3 else .69
            l,r=sorted([s*inner,s*outer])
            slope=0 if n==3 else s*(.12 if n==0 else .19)
            def leaf(a,b,t,h,front,back,sides):
                shift=((a+b-1)*(r-l)/2)*slope
                box(l+a*(r-l),l+b*(r-l),back+shift,front+shift,1.83-h*1.73,1.83-t*1.73,5,(a,t,b,h),sides,slope)
            # A tapered back meets the reveal and returns to the wall at the catch.
            part=(1,0,0,1) if (s<0) != (n==3) else (0,0,1,1)
            start=len(faces)
            box(l,r,.164,.245,.1,1.83,5,part,'fbtLR',slope)
            if n!=3:
                for tri,_ in faces[start:]:
                    for p in tri:
                        if p[1]<.2+slope*(p[0]-(l+r)*.5):
                            p[1]=.004 if abs(p[0])==outer else .11
            if close and n==3:
                leaf(0,1,.47,.53,.285,.244,'fbt')
    return faces

def door_normals(faces):
    """Keep hard stone and timber edges. Shade the brass rim as a sphere."""
    from math import hypot
    for j,(tri,_) in enumerate(faces):
        a,b,c=tri
        if j>=32:
            # Both poles share the same axis. Depth is scaled at placement.
            for x,y,z in (a,b):
                radius=hypot(x-c[0],z-c[2])
                yield ((x-c[0])/radius,0,(z-c[2])/radius)
            yield (0,1 if c[1]>a[1] else -1,0)
        else:
            x,y,z=[i-k for i,k in zip(c,a)]
            u,v,w=[i-k for i,k in zip(b,a)]
            n=(y*w-z*v,z*u-x*w,x*v-y*u)
            yield from [tuple(t/hypot(*n) for t in n)]*3


KEYS=['Window'+str(i) for i in range(6)]+['Door0']
if __name__=='__main__':
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k in KEYS:
        for i in (0,1):
            faces=build(k,i==0)
            m=bpy.data.meshes.new(k+'_LOD'+str(i))
            m.from_pydata([p for tri,uv in faces for p in tri],[],[(j,j+2,j+1) for j in range(0,len(faces)*3,3)])
            assert not m.validate()
            if k=='Door0':
                for poly in m.polygons:poly.use_smooth=True
                m.normals_split_custom_set_from_vertices(list(door_normals(faces)))
            uv=m.uv_layers.new(name='Atlas')
            for loop in m.loops:
                j=loop.vertex_index
                uv.data[loop.index].uv=faces[j//3][1][j%3]
            obj=bpy.data.objects.new(m.name,m)
            bpy.context.collection.objects.link(obj)
            obj.location.x=KEYS.index(k)*3
            obj.location.y=i*4
            print(k,i,len(faces))
    from pathlib import Path
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_name('Joinery.blend')))



