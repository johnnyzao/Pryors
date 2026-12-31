"""Blender side of the slim KA-47: moves vertices of the built parts, keeps corner normals right."""
import numpy as np
from mathutils.kdtree import KDTree
import shape,base_parts as D
def move(me,fn,nfn):
    V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)*100
    N=np.empty(len(me.loops)*3,'f4');me.corner_normals.foreach_get('vector',N);N=N.reshape(-1,3).astype(float)
    vi=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',vi)
    n2=nfn(V[vi],N,vi);v2=fn(V);me.vertices.foreach_set('co',(v2/100).ravel());me.update();me.normals_split_custom_set(n2.tolist())
def gun(o,L):
    me=o.data;C,part=D.centres(L);kd=KDTree(len(C))
    for i,c in enumerate(C):kd.insert(c,i)
    kd.balance();owner=np.full(len(me.vertices),-1)
    for p in me.polygons:
        c=sum((me.vertices[i].co for i in p.vertices),me.vertices[0].co*0)/len(p.vertices)*100;_,i,d=kd.find(c);assert d<.02,(o.name,d)
        for v in p.vertices:owner[v]=part[i]
    owner[owner<0]=0
    def fn(P,own=owner):
        q=P.copy()
        for i in np.unique(own):m=own==i;q[m]=shape.warp(P[m],D.names[i],D.cen[i])
        return q
    def nf(P,N,vi):
        q=N.copy();own=owner[vi]
        for i in np.unique(own):m=own==i;q[m]=shape.normal(P[m],N[m],D.names[i],D.cen[i])
        return q
    move(me,fn,nf)
def part(o,kind):
    me=o.data;V=np.array([v.co[:] for v in me.vertices])*100;lo,hi=V.min(0),V.max(0);c=(lo+hi)/2;e=hi-lo;K=shape.K
    def lin(s,at,to):  # scale s about at, moved to to
        s,at,to=map(np.array,(s,at,to));return (lambda P:to+(P-at)*s),(lambda P,N,vi:(lambda q:q/np.linalg.norm(q,axis=1,keepdims=True))(N/s))
    opt=2+K*(14.95-2)
    if kind=='sight' and c[2]>13.6:
        turret=e[0]<2.2 and abs(c[0]-23.5)<.2
        f=lin((K if turret else 1,K,K),(23.5,0,14.95),(23.5,0,opt))
    elif kind in('brake','silencer'):
        s=.66 if kind=='brake' else .75;f=lin((1,s,s),(0,0,6.1),(0,shape.CY*(1-s) if 0 else 0,2+K*4.1))
    elif e[1]<.4 and e[0]<.9 and abs(e[0]-e[2])<.1 and kind in('sight','guides'): # screws
        g=lambda P:shape.warp(P,'pin',c);f=(g,lambda P,N,vi:shape.normal(P,N,'pin',c))
    else:
        nm={'sight':'x','stop':'x','guides':'x','magazine':'mag'}[kind]
        if kind=='guides' and hi[0]<11.2:nm='catch'
        f=(lambda P:shape.warp(P,nm)),(lambda P,N,vi:shape.normal(P,N,nm,None))
    move(me,*f)
