"""Common construction for the standalone and stacked pots."""
if lod==0:
    kit.material.use_backface_culling=False
    tree=kit.material.node_tree
    shader=tree.nodes['Principled BSDF']
    color=shader.inputs['Base Color'].links[0].from_node
    tree.links.new(color.outputs['Alpha'],shader.inputs['Alpha'])

def pot(origin,stack):
    a,b,h=(.715,.335,.35) if stack else (.47,.295,.397)
    n=(6,4,4)[lod]
    def arch(x):
        return [origin+V((x,b*cos(i*pi/n),.061+h*sin(i*pi/n))) for i in range(n+1)]
    front,back=arch(a),arch(-a)
    # Mitred base. Keep the centre clear down to the ground.
    def frame(edge,z):
        return [origin+V((s*(a+edge),t*(b+edge),z))
                for s,t in ((1,1),(-1,1),(-1,-1),(1,-1))]
    top=frame(.03,.065)
    join(frame(.03,0),top,3)
    if lod<2:
        inside=frame(-.03,.065)
        join(top,inside,3)
        if not lod:
            join(inside,frame(-.03,0),2)
            join(frame(-.03,0),frame(.03,0),2)
    # Rusted steel or bent timber. Distant bows use a two-sided band.
    for x in ([a,a/3,-a/3,-a] if not stack else [a,0,-a]) if not lod else [a,-a]:
        path=arch(x)
        if not lod and (not stack or x==a):
            pipe(path,.021,3 if stack else 10,3,False)
        else:
            # Cant the binding away from the net. This also keeps a visible
            # radial edge when looking straight down the throat.
            centre=origin+V((x,0,.061))
            edges=[[v+s*(X*.014+(v-centre).normalized()*.014) for v in path] for s in (-1,1)]
            join(*edges,3 if stack else 10,False)
    # Each panel spans two full diamond periods across the trim.
    for i in range(n):
        face([back[i],back[i+1],front[i+1],front[i]],15,
             [(96,1936),(96,2032),(96+960*a,2032),(96+960*a,1936)])
    def cover(points):
        face(points,15,[(384+450*(p.y-origin.y),1936+230*(p.z-origin.z)) for p in points])
    cover(back[::-1])
    if lod==2:
        cover(front)
        return
    outer=front+[origin+V((a,0,.061))]
    centre=origin+V((a,0,.202))
    def ring(r,offset):
        return [centre+V((offset,r*cos(t),r*sin(t)))
                for t in (2*pi*i/len(outer)+pi/2-pi*n/len(outer) for i in range(len(outer)))]
    lip=ring(.131,.012)
    for i in range(len(outer)):
        cover([outer[i-1],outer[i],lip[i],lip[i-1]])
    inner=ring(.115,.021)
    join(lip,inner,6)
    if not lod:
        join(inner,ring(.046,-.25),15)
        if not stack:
            for i in (1,n-1):
                join([back[i]-Z*.008,back[i]+Z*.008],
                     [front[i]-Z*.008,front[i]+Z*.008],5,False)
    face([front[0],front[-1],back[-1],back[0]],15,
         [(96,1936),(96,2032),(96+960*a,2032),(96+960*a,1936)])
