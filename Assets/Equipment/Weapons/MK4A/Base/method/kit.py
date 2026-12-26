"""Clean hard-surface pieces for weapons, with their UV and their lighter levels decided at birth.

Every piece is written once, in cm, in weapon space (muzzle +X, Z up, origin in the palm).
Kit(level) builds the same description lighter: fewer outline points, no chamfer, small pieces gone.
Each face belongs to a chart with flat coordinates in cm. Level 0 fixes the charts; the other levels
reuse them, so the UV is the same at every level. Runs inside Blender (needs mathutils and numpy)."""
import math, numpy as np
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from mathutils import Vector

TOL=(0,.035,.13,.5)          # how far an outline may move at each level, cm
SEG=(1,2,3,4)                # round pieces: divide the segments by this

def dp(p,tol,closed=False):
    """Indices kept by Douglas-Peucker."""
    p=np.asarray(p,float);n=len(p)
    if tol<=0 or n<4:return list(range(n))
    if closed:
        a=0;b=int(np.argmax(((p-p[0])**2).sum(1)))
        return dp2(p,a,b,tol)[:-1]+[i%n for i in dp2(np.vstack([p,p[:1]]),b,n,tol)][:-1]
    return dp2(p,0,n-1,tol)
def dp2(p,a,b,tol):
    if b<=a+1:return [a,b]
    d=p[b]-p[a];L=np.linalg.norm(d);q=p[a+1:b]-p[a]
    e=np.linalg.norm(q-np.outer(q@d/L**2,d),axis=1) if L>1e-9 else np.linalg.norm(q,axis=1)
    k=int(e.argmax())
    if e[k]<=tol:return [a,b]
    k+=a+1;return dp2(p,a,k,tol)[:-1]+dp2(p,k,b,tol)
def area(p):
    p=np.asarray(p);x,y=p[:,0],p[:,1];return .5*float((x*np.roll(y,-1)-y*np.roll(x,-1)).sum())
def inset(p,c):
    """Moves a counter-clockwise outline inwards by c."""
    p=np.asarray(p,float);a,b=p-np.roll(p,1,0),np.roll(p,-1,0)-p
    n=lambda d:np.stack([-d[:,1],d[:,0]],1)/np.maximum(np.linalg.norm(d,axis=1),1e-9)[:,None]
    n1,n2=n(a),n(b);m=n1+n2;m/=np.maximum(np.linalg.norm(m,axis=1),1e-9)[:,None]
    q=p+m*(c/np.maximum((m*n1).sum(1),.5))[:,None]
    for _ in range(3):   # an edge shorter than the chamfer would turn over: close it instead
        f=((np.roll(q,-1,0)-q)*b).sum(1)<-1e-9
        if not f.any():break
        for i in np.where(f)[0]:j=(i+1)%len(q);q[i]=q[j]=(q[i]+q[j])/2
    return q
def arc(cx,cy,r,a0,a1,n,ry=None):
    t=np.radians(np.linspace(a0,a1,n));return [(cx+r*math.cos(q),cy+(ry or r)*math.sin(q)) for q in t]
def rect(x0,y0,x1,y1,r=0,n=2):
    if not r:return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    return arc(x1-r,y0+r,r,-90,0,n)+arc(x1-r,y1-r,r,0,90,n)+arc(x0+r,y1-r,r,90,180,n)+arc(x0+r,y0+r,r,180,270,n)
def curve(p,lo=8,hi=52,ends=True):
    """Adds one point in the middle of every bend, on the smooth curve through its neighbours. Real corners (over hi degrees) stay."""
    p=np.asarray(p,float);n=len(p);d=np.roll(p,-1,0)-p;e=d/np.linalg.norm(d,axis=1)[:,None];T=e+np.roll(e,1,0);T/=np.linalg.norm(T,axis=1)[:,None];l=np.linalg.norm(d,axis=1);a=np.degrees(np.arctan2(d[:,1],d[:,0]));t=np.abs((a-np.roll(a,1)+180)%360-180);r=[]
    for i in range(n):
        j=(i+1)%n;r.append(tuple(p[i]))
        if lo<t[i]<hi and lo<t[j]<hi and l[i]<4*min(l[i-1],l[j]):r.append(tuple((p[i]+p[j])/2+np.linalg.norm(d[i])/8*(T[i]-T[j])))
    return r
def inside(q,poly):
    x,y=q;r=False;n=len(poly)
    for i in range(n):
        (a,b),(c,d)=poly[i],poly[(i+1)%n]
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:r=not r
    return r

class Kit:
    def __init__(s,level=0,charts=None,cy=0.):
        s.level,s.cy=level,cy;s.faces=[];s.charts=charts if charts is not None else {};s.part=0;s.names=[];s.meta=[];s.fixed=charts is not None
        s.obj='body';s.zone='body';s.mat='alu';s.w=1.
    # one face: corners (pos,uv,normal or None)
    def emit(s,chart,cor,out=None,strength=2,soft=False):
        P=[np.asarray(c[0],float) for c in cor]
        if len(P)<3:return
        n=np.zeros(3)
        for i in range(len(P)):n+=np.cross(P[i],P[(i+1)%len(P)])
        if np.linalg.norm(n)<1e-7:return
        if out is not None and n@np.asarray(out)<0:cor=cor[::-1]
        for i in range(1,len(cor)-1):
            a,b,c=[np.asarray(cor[j][0],float) for j in(0,i,i+1)]
            if np.linalg.norm(np.cross(b-a,c-a))<1e-7:continue
            s.faces.append((s.part,chart,(cor[0],cor[i],cor[i+1]),strength,soft))
    def chart(s,name,weight=1.,share=None):
        k=share or f'{s.names[-1]}/{name}'
        if k not in s.charts:
            if s.fixed:raise KeyError('new chart at a lighter level: '+k)
            s.charts[k]=dict(zone=s.zone,mat=s.mat,w=weight*s.w,obj=s.obj)
        return k
    def begin(s,name,last=3):
        """last = last level where the piece exists."""
        s.names.append(name);s.part=len(s.names)-1;s.meta.append((s.obj,s.zone,s.mat));return s.level<=last
    def pos(s,ax,a,b,n):return {'y':(a,n,b),'z':(a,b,n),'x':(n,a,b)}[ax]
    # ---- outline with thickness
    def plate(s,name,prof,n0,n1,ax='y',c=(.06,.06),holes=(),caps=(1,1),last=3,share=None,warp=None,rim=1.,sharp=38,capw=1.):
        """Outline prof in the plane, from n0 to n1. c = chamfer at n0 and n1. share = same drawing for the two faces."""
        if not s.begin(name,last):return
        if isinstance(c,(int,float)):c=(c,c)
        L=s.level;loops=[np.asarray(prof,float)]+[np.asarray(h,float) for h in holes]
        if area(loops[0])<0:loops[0]=loops[0][::-1]
        for i in range(1,len(loops)):
            if area(loops[i])>0:loops[i]=loops[i][::-1]
        if L>=3:loops=loops[:1]
        if L>=1:c=tuple(q if L==1 and q>=.12 else 0. for q in c)
        W=(lambda p:p) if warp is None else warp
        idx=[dp(l,TOL[L],True) for l in loops];cap=[[],[]]
        for li,(l,ix) in enumerate(zip(loops,idx)):
            n=len(l);d=np.roll(l,-1,0)-l;ln=np.linalg.norm(d,axis=1);ang=np.degrees(np.arctan2(d[:,1],d[:,0]))
            turn=np.abs((ang-np.roll(ang,1)+180)%360-180)
            uR=np.zeros(n+1);uL=np.zeros(n+1);u=0
            for i in range(n+1):
                uL[i]=u
                if 0<i<n and turn[i]>sharp:u+=.16
                uR[i]=u
                if i<n:u+=ln[i]
            q=l[ix];q0=inset(q,c[0]) if c[0] else q;q1=inset(q,c[1]) if c[1] else q
            ch=s.chart(f'rim{li}',rim,share and f'{share}/rim{li}')
            m=len(ix);a0,a1=n0+c[0],n1-c[1]
            for j in range(m):
                k=(j+1)%m;i0,i1=ix[j],ix[k] if k else n
                p0,p1=q[j],q[k];o=s.pos(ax,p1[1]-p0[1],-(p1[0]-p0[0]),0)
                if i1<=i0:i1=n
                s.emit(ch,[(W(s.pos(ax,*p0,a0)),(uR[i0],a0),None),(W(s.pos(ax,*p1,a0)),(uL[i1],a0),None),(W(s.pos(ax,*p1,a1)),(uL[i1],a1),None),(W(s.pos(ax,*p0,a1)),(uR[i0],a1),None)],o)
                for e,(cc,qq,nn,aa) in enumerate(((c[0],q0,n0,a0),(c[1],q1,n1,a1))):
                    if cc and caps[e]:
                        kk=s.chart('ab'[e],capw,share and share+'/cap');nv=np.array(s.pos(ax,0,0,-1 if e==0 else 1),float)
                        s.emit(kk,[(W(s.pos(ax,*p0,aa)),p0,None),(W(s.pos(ax,*p1,aa)),p1,None),(W(s.pos(ax,*qq[k],nn)),qq[k],None),(W(s.pos(ax,*qq[j],nn)),qq[j],None)],np.array(o)/max(np.linalg.norm(o),1e-9)+nv,1,True)
            cap[0].append(q0);cap[1].append(q1)
        for e,nn in enumerate((n0,n1)):
            if not caps[e]:continue
            kk=s.chart('ab'[e],capw,share and share+'/cap');nv=s.pos(ax,0,0,-1 if e==0 else 1)
            pts=[p for l in cap[e] for p in l]
            for t in tessellate_polygon([[Vector((x,y,0)) for x,y in l] for l in cap[e]]):
                s.emit(kk,[(W(s.pos(ax,*pts[i],nn)),pts[i],None) for i in t],nv)
    def box(s,name,x0,x1,y0,y1,z0,z1,ax='y',r=0,**k):
        a=dict(x=(y0,z0,y1,z1,x0,x1),y=(x0,z0,x1,z1,y0,y1),z=(x0,y0,x1,y1,z0,z1))[ax]
        s.plate(name,rect(*a[:4],r),a[4],a[5],ax=ax,**k)
    # ---- skin between sections
    def loft(s,name,rings,closed=True,caps=(0,0),last=3,sharp=38,holes=(),inward=False,share=None,uw=1.,levels=None,keep=None,strength=2,seam=0,wall=1.,tolk=1.,capshare=None):
        """rings: list of sections, each the same number of 3D points. holes: dict(pts=[(ring pos, section pos)..],to=fn(p,n)->bottom point, floor=bool)
        in grid units. keep = indices kept at each level for the ring points (list of 4 or None)."""
        if not s.begin(name,last):return
        R=np.asarray(rings,float);m,n=R.shape[:2]
        if seam:R=np.roll(R,-seam,1)
        if closed:R=np.concatenate([R,R[:,:1]],1)
        N=R.shape[1];d=np.linalg.norm(np.diff(R,axis=1),axis=2);du=np.sort(d,0)[-max(1,m//2+1):].mean(0)
        dv=np.linalg.norm(np.diff(R,axis=0),axis=2);dv=np.maximum(np.median(dv,1),.0)
        def coords(step,A,cnt,wrap):
            """u at both sides of each line, with a gap where the surface breaks"""
            uL=np.zeros(cnt);uR=np.zeros(cnt);u=0;cut=np.zeros(cnt,bool)
            for i in range(cnt):
                uL[i]=u
                if 0<i<cnt-1:
                    a,b=A(i-1),A(i);na,nb=np.linalg.norm(a,axis=1),np.linalg.norm(b,axis=1);ok=(na>1e-3)&(nb>1e-3)
                    if ok.any():
                        t=np.degrees(np.arccos(np.clip((a[ok]*b[ok]).sum(1)/na[ok]/nb[ok],-1,1)))
                        if np.median(t)>sharp:u+=.16;cut[i]=True
                uR[i]=u
                if i<cnt-1:u+=step[i]
            return uL,uR,cut
        uL,uR,cu=coords(du,lambda i:R[:,i+1]-R[:,i],N,closed);vL,vR,cv=coords(dv,lambda i:R[i+1]-R[i],m,False)
        if closed:
            a,b=R[:,-1]-R[:,-2],R[:,1]-R[:,0];w=np.median((a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-9))
            cu[0]=cu[-1]=math.degrees(math.acos(max(-1,min(1,w))))>sharp
        L=s.level
        if keep and keep[L] is not None:I=sorted(set(keep[L]))
        elif L==0:I=list(range(N))
        else:
            k0=dp(R[m//2],TOL[L]*tolk) if not closed else dp(R[m//2][:-1],TOL[L]*tolk,True)
            I=sorted(set(k0)|{0,N-1})
        if levels:J=[j for j in range(m) if levels[j]>=L]
        elif L==0:J=list(range(m))
        else:
            far=R.reshape(m,-1)/math.sqrt(N);J=sorted(set(dp(far,TOL[L]*tolk))|{0,m-1})
        # smooth normals, split at breaks
        F=np.zeros((len(J)-1,len(I)-1,3))
        for a in range(len(J)-1):
            for b in range(len(I)-1):
                p=R[J[a],I[b]],R[J[a],I[b+1]],R[J[a+1],I[b+1]],R[J[a+1],I[b]]
                F[a,b]=np.cross(p[2]-p[0],p[3]-p[1])
        mid=R.mean((0,1)) if m<2 else None
        cen=R[:,:N-1].mean(1) if closed else R.mean(1)
        sg=1
        if m>1:   # which way is out: judged on the full section, away from its middle (open skins too)
            f=np.cross(R[1:,1:]-R[:-1,:-1],R[1:,:-1]-R[:-1,1:]);c=(R[:-1,:-1]+R[1:,1:])/2-(cen[:-1]+cen[1:])[:,None]/2;sg=1 if (f*c).sum()>0 else -1
        if inward:sg=-sg
        F*=sg
        def nor(a,b,sa,sb):
            """normal at grid corner seen from the cell on side sa,sb (0 before, 1 after)"""
            v=np.zeros(3)
            for x in(0,1):
                if x!=sa and cv[J[a]]:continue
                for y in(0,1):
                    if y!=sb and cu[I[b]]:continue
                    aa,bb=a-1+x,b-1+y
                    if closed:bb%=len(I)-1
                    if 0<=aa<len(J)-1 and 0<=bb<len(I)-1:v+=F[aa,bb]
            l=np.linalg.norm(v);return v/l if l>1e-9 else None
        ch=s.chart('skin',uw,share and share+'/skin')
        def quad(a,b):
            c=[]
            for x,y in((0,0),(0,1),(1,1),(1,0)):
                j,i=J[a+x],I[b+y];c.append((R[j,i],((uL if y else uR)[i],(vL if x else vR)[j]),nor(a+x,b+y,1-x,1-y)))
            return c
        H=[h for h in holes if L<=h.get('last',1)];done=set()
        if H:
            # cells touched by holes are cut together, in grid units
            for h in H:
                hp=np.asarray(h['pts'],float)
                if L==1:hp=hp[::h.get('thin',1)]
                if area(hp)<0:hp=hp[::-1]
                a0,b0=hp.min(0);a1,b1=hp.max(0)
                A=[a for a in range(len(J)-1) if J[a+1]>a0 and J[a]<a1];B=[b for b in range(len(I)-1) if I[b+1]>b0 and I[b]<b1]
                h['A'],h['B'],h['hp']=A,B,hp
            groups=[]
            for h in H:
                hit=[g for g in groups if any(set(h['A'])&set(q['A']) and set(h['B'])&set(q['B']) for q in g)]
                g=[h]+[q for x in hit for q in x];groups=[x for x in groups if x not in hit]+[g]
            for g in groups:
                A=[a for h in g for a in h['A']];B=[b for h in g for b in h['B']];A=list(range(min(A),max(A)+1));B=list(range(min(B),max(B)+1))
                V=[];E=[]
                def add(p):
                    V.append(Vector(p));return len(V)-1
                grid={(a,b):add((J[a],I[b])) for a in A+[A[-1]+1] for b in B+[B[-1]+1]}
                for a in A+[A[-1]+1]:
                    for b in B:E.append((grid[a,b],grid[a,b+1]))
                for b in B+[B[-1]+1]:
                    for a in A:E.append((grid[a,b],grid[a+1,b]))
                for h in g:
                    k=[add(p) for p in h['hp']];E+=[(k[i],k[(i+1)%len(k)]) for i in range(len(k))]
                nv,_,nf,*_=delaunay_2d_cdt(V,E,[],0,1e-5)
                def at(q,cell):
                    a,b=cell;x=min(max((q[0]-J[a])/(J[a+1]-J[a]),0),1);y=min(max((q[1]-I[b])/(I[b+1]-I[b]),0),1)
                    c=quad(a,b);w=((1-x)*(1-y),(1-x)*y,x*y,x*(1-y))
                    P=sum(w[i]*np.asarray(c[i][0]) for i in range(4));U=sum(w[i]*np.asarray(c[i][1]) for i in range(4));M=sum(w[i]*c[i][2] for i in range(4))
                    return P,U,M/np.linalg.norm(M)
                def cell(q):
                    a=next((x for x in A if J[x]-1e-6<=q[0]<=J[x+1]+1e-6),A[-1]);b=next((x for x in B if I[x]-1e-6<=q[1]<=I[x+1]+1e-6),B[-1]);return a,b
                for f in nf:
                    q=np.mean([nv[i] for i in f],0)
                    if any(inside(q,h['hp']) for h in g):continue
                    cl=cell(q);s.emit(ch,[at(nv[i],cl) for i in f],F[cl],strength)
                done|={(a,b) for a in A for b in B}
                for hi,h in enumerate(g):
                    if h.get('to') is None:continue
                    top=[];
                    for p in h['hp']:
                        P,U,M=at(p,cell(p));top.append((P,M))
                    bot=[np.asarray(h['to'](P,M),float) for P,M in top];cT=np.mean([p for p,_ in top],0)
                    wk=s.chart('holes',wall,(share or s.names[-1])+'/'+h.get('key',f'hole{H.index(h)}'));u=0;k=len(top)
                    for i in range(k):
                        a,b=top[i][0],top[(i+1)%k][0];l=np.linalg.norm(b-a);dA,dB=np.linalg.norm(bot[i]-a),np.linalg.norm(bot[(i+1)%k]-b)
                        s.emit(wk,[(a,(u,0),None),(b,(u+l,0),None),(bot[(i+1)%k],(u+l,dB),None),(bot[i],(u,dA),None)],cT-(a+b)/2,2,False);u+=l
                    if h.get('floor'):
                        o=top[0][1];fx=np.cross(o,(0,0,1)) if abs(o[2])<.9 else np.array((1.,0,0));fx/=np.linalg.norm(fx);fz=np.cross(fx,o)
                        if fx[0]<0:fx=-fx
                        fk=s.chart('floor',wall,(share or s.names[-1])+'/'+h.get('key',f'hole{H.index(h)}')+'f')
                        for t in tessellate_polygon([[Vector((p@fx,p@fz,0)) for p in bot]]):s.emit(fk,[(bot[i],(bot[i]@fx,bot[i]@fz),None) for i in t],o)
        for a in range(len(J)-1):
            for b in range(len(I)-1):
                if (a,b) in done:continue
                c=quad(a,b)
                if any(x[2] is None for x in c):c=[(x[0],x[1],None) for x in c]
                s.emit(ch,c,F[a,b],strength)
        for e in(0,1):
            if not caps[e]:continue
            r=R[J[-e],:][I[:-1] if closed else I];o=R[J[0]].mean(0)-R[J[1]].mean(0) if e==0 else R[J[-1]].mean(0)-R[J[-2]].mean(0)
            nn=np.zeros(3)
            for i in range(len(r)):nn+=np.cross(r[i],r[(i+1)%len(r)])
            nn/=np.linalg.norm(nn);nn=nn if nn@o>0 else -nn
            k=int(np.argmax(np.abs(nn)));u,v=[(1,2),(0,2),(0,1)][k]
            ck=s.chart(f'cap{e}',.8,capshare and f'{capshare}/cap{e}')
            for t in tessellate_polygon([[Vector((p[u],p[v],0)) for p in r]]):s.emit(ck,[(r[i],(r[i][u],r[i][v]),None) for i in t],nn)
    def turn(s,name,prof,center,axis=(1,0,0),n=16,start=0,**k):
        """prof: (distance along the axis, radius)."""
        ax=np.array(axis,float);ax/=np.linalg.norm(ax);up=np.array((0,0,1.)) if abs(ax[2])<.9 else np.array((1.,0,0));a=np.cross(up,ax);a/=np.linalg.norm(a);b=np.cross(ax,a)
        t=np.radians(start+np.arange(n)*360/n);C=np.asarray(center,float)
        rings=[[C+ax*d+r*(math.cos(q)*a+math.sin(q)*b) for q in t] for d,r in prof];L=s.level
        st=[1,2,3 if n%3==0 else 2 if n<16 else 4,max(1,n//4)][L] if n>=8 else 1
        s.loft(name,rings,keep=[None,*[list(range(0,n+1,max(1,x)))+[n] for x in(1 if n<10 else 2,st if L==2 else 2,max(1,n//4))]],**k)
    # ---- weapon rail
    def rail(s,name,teeth,x0,x1,base,frame,last=3,ends=(1,1),bottom=-1.2,top=1.07):
        """Picatinny style. frame(x,side,h)->pos: h=0 on the tooth top. Tops, slopes and floors share one continuous chart each."""
        if not s.begin(name,last):return
        L=s.level;w=lambda h,top=top:top+.31*min(-h,.42)/.42 if h>-.42 else 1.38-.28*min((-h-.42)/.28,1)
        fl=-.29;T=[(max(a,x0),min(b,x1)) for a,b in teeth] if L<3 else [(x0,x1)]
        if L==2:T=[t for t in T]
        up=np.array(frame(0,0,1))-np.array(frame(0,0,0));sd=np.array(frame(0,1,0))-np.array(frame(0,0,0));fw=np.array(frame(1,0,0))-np.array(frame(0,0,0))
        tp=s.chart('top');wl=s.chart('wall',.7,'rail/wall');en=s.chart('end',.7,'rail/end')
        def f(ch,pts,out,uv):s.emit(ch,[(frame(*p),q,None) for p,q in zip(pts,uv)],out)
        def topq(a,b,h):f(tp,[(a,-w(h),h),(b,-w(h),h),(b,w(h),h),(a,w(h),h)],up,[(a,-w(h)),(b,-w(h)),(b,w(h)),(a,w(h))])
        def band(k,a,b,h0,h1,v0,v1):
            ch=s.chart(f'side{k}');q=-1 if k==0 else 1
            f(ch,[(a,q*w(h0),h0),(b,q*w(h0),h0),(b,q*w(h1),h1),(a,q*w(h1),h1)],sd*q+up*(.7 if h1>-.5 else -.7 if h1>-.75 else 0),[(a,v0),(b,v0),(b,v1),(a,v1)])
        sl=lambda h:math.hypot(w(h)-w(0),h);v42=sl(-.42);v7=v42+.16+.4
        if L>=3:
            topq(x0,x1,0);v9=v7+.16-.7-bottom
            for k in(0,1):
                q=-1 if k==0 else 1;f(s.chart(f'side{k}'),[(x0,q*w(0),0),(x1,q*w(0),0),(x1,q*1.25,bottom),(x0,q*1.25,bottom)],sd*q,[(x0,0),(x1,0),(x1,v9),(x0,v9)])
            for x,o in((x0,-1),(x1,1)):f(en,[(x,-1.07,0),(x,1.07,0),(x,1.25,bottom),(x,-1.25,bottom)],fw*o,[(-1.07,0),(1.07,0),(1.08,bottom),(-1.08,bottom)])
            return
        for a,b in T:
            topq(a,b,0)
            for k in(0,1):band(k,a,b,0,fl,0,sl(fl))
            for x,o in((a,-1),(b,1)):
                e=(x==x0 or x==x1)
                if not e and L<3:f(wl,[(x,-w(0),0),(x,w(0),0),(x,w(fl),fl),(x,-w(fl),fl)],fw*o,[(-w(0),0),(w(0),0),(w(fl),fl),(-w(fl),fl)])
        g=[T[0][0]]+[x for t in T for x in t]+[T[-1][1]];xs=sorted({x0,x1,*[x for t in T for x in t]})
        for a,b in zip(xs,xs[1:]):
            if not any(t[0]-1e-6<=a and b<=t[1]+1e-6 for t in T):topq(a,b,fl)
        for k in(0,1):
            band(k,x0,x1,fl,-.42,sl(fl),v42)
            if L<3:band(k,x0,x1,-.42,-.7,v42+.16,v7)
            ch=s.chart(f'side{k}');q=-1 if k==0 else 1;h0=-.7 if L<3 else -.42
            f(ch,[(x0,q*(1.1 if L<3 else 1.38),h0),(x1,q*(1.1 if L<3 else 1.38),h0),(x1,q*1.08,bottom),(x0,q*1.08,bottom)],sd*q,[(x0,v7+.16),(x1,v7+.16),(x1,v7+.16-.7-bottom),(x0,v7+.16-.7-bottom)])
        for e,(x,o) in enumerate(((x0,-1),(x1,1))):
            if not ends[e]:continue
            h=0;pr=[(w(0),0),(1.38,-.42),(1.1,-.7),(1.08,bottom),(-1.08,bottom),(-1.1,-.7),(-1.38,-.42),(-w(0),0)]
            for t in tessellate_polygon([[Vector((a,b,0)) for a,b in pr]]):f(en,[(x,pr[i][0],pr[i][1]) for i in t],fw*o,[pr[i] for i in t])
    # ---- result
    def finish(s,sharp=38):
        """arrays: position, uv(cm), normal per corner, chart, part"""
        P=np.array([[c[0] for c in f[2]] for f in s.faces],float);U=np.array([[c[1] for c in f[2]] for f in s.faces],float);nt=len(P)
        part=np.array([f[0] for f in s.faces]);st=np.array([f[3] for f in s.faces]);soft=np.array([f[4] for f in s.faces])
        g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);ar=np.linalg.norm(g,axis=1);g/=ar[:,None]
        key=np.round(P.reshape(-1,3)*500).astype(np.int64);key=np.concatenate([key,np.repeat(part,3)[:,None]],1)
        _,vid=np.unique(key,axis=0,return_inverse=True);vid=vid.reshape(-1,3)
        E={}
        for t in range(nt):
            for i in range(3):
                a,b=vid[t,i],vid[t,(i+1)%3];E.setdefault((min(a,b),max(a,b)),[]).append(t)
        cs=math.cos(math.radians(sharp));link={}
        for (a,b),ts in E.items():
            for x in ts:
                for y in ts:
                    if x!=y and (soft[x] or soft[y] or g[x]@g[y]>cs):link.setdefault((x,a),set()).add(y);link.setdefault((x,b),set()).add(y)
        N=np.zeros((nt,3,3));ang=np.zeros((nt,3))
        for i in range(3):
            a,b=P[:,(i+1)%3]-P[:,i],P[:,(i+2)%3]-P[:,i];ang[:,i]=np.arccos(np.clip((a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-9),-1,1))
        for t in range(nt):
            for i in range(3):
                q=s.faces[t][2][i][2]
                if q is not None:N[t,i]=q;continue
                v=vid[t,i];seen={t};todo=[t]
                while todo:
                    x=todo.pop()
                    for y in link.get((x,v),()):
                        if y not in seen and g[y]@g[t]>.3:seen.add(y);todo.append(y)
                m=max(st[list(seen)]);w=np.zeros(3)
                for x in seen:
                    if st[x]==m:w+=g[x]*ang[x][list(vid[x]).index(v)]*(ar[x] if m==2 else 1)
                N[t,i]=w/max(np.linalg.norm(w),1e-9)
        P=P.copy();P[...,1]+=s.cy
        open_=sum(len(v)==1 for v in E.values())
        return dict(p=P,uv=U,n=N,chart=[f[1] for f in s.faces],part=part,names=s.names,meta=s.meta,vid=vid,open=open_)
