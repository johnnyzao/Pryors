"""Height, finish and localised contact work from LB-6 v2. SVG coordinates before group translation."""
import numpy as np, cv2
from pathlib import Path
w=Path(__file__).resolve().parent
S=23.5
X=lambda x:(x-985)/S
Z=lambda y:(630-y)/S
# Narrow lettering reads left to right on both independent sides of the raised shell.
SKIN=dict(part=('receiverL','receiverR'),left=(X(688),Z(307),3.7),right=(X(775),Z(307),3.7),
    bands=[(-20,2.1,'rust'),(-18.15,.84,'cream'),(30,2.4,'rust'),(32,.82,'cream')])
MATS=dict(
    alu=((.036,.0375,.044),.47,.03,(.39,.38,.36),.37,1.,.73),
    steel=((.132,.135,.156),.38,.96,(.39,.38,.365),.3,1.,.76),
    rubber=((.012,.0118,.0116),.84,0.,(.032,.030,.026),.68,0.,.39),
    olive=((.114,.122,.073),.64,0.,(.235,.228,.151),.52,0.,.58),
    oliveDeep=((.078,.086,.051),.66,0.,(.202,.194,.142),.55,0.,.61),
    oliveWarm=((.095,.098,.061),.63,0.,(.222,.202,.125),.47,0.,.62),
    recess=((.005,.005,.006),.78,0.,(.014,.014,.014),.61,0.,.16),
    enamel=((.022,.022,.026),.5,.03,(.33,.32,.306),.355,1.,.66),
    graphite=((.069,.069,.076),.43,.78,(.36,.34,.31),.31,1.,.69),
    pin=((.078,.075,.075),.395,.88,(.42,.407,.39),.28,1.,.69),
    glass=((.007,.019,.022),.115,.08,(.007,.019,.022),.12,.08,0.))
def paint(c):
    p,n,ss=c['P'],c['N'],c['ss']
    shape=p.shape[:2]
    h=np.zeros(shape,'f4')
    ao=np.ones(shape,'f4')
    tint=np.ones((*shape,3),'f4')
    gloss=np.zeros(shape,'f4')
    c['tint']=tint;c['gloss']=gloss
    c['hd'][:]=.16;c['hdr'][:]=.38
    c['fine']=.72
    c['grain']=np.full(shape,.47,'f4')
    c['wear']=np.full(shape,.70,'f4')
    names=[s.split('/')[0] for s in c['name']]
    ids=c['id']
    def selection(*prefixes):
        lut=np.array([name.startswith(prefixes) for name in names]+[False])
        return lut[ids]
    def material(*mats):
        return np.isin(c['mat'],[c['mats'].index(m) for m in mats])
    def loc(q):
        return p[q,0]*S+985,630-p[q,2]*S,p[q,1]
    # Sample the shared surface families at the library's one metre projection.
    for family,q in [('steel',material('steel','graphite','pin')),('rubber',material('rubber'))]:
        src=w.parents[3]/'Assets/Shared/Materials/Dock07'/family
        tile=cv2.imread(str(src/(family+'_roughness.png')),0).astype('f4')/255
        coords=p[q];nrm=n[q]
        u=np.where(abs(nrm[:,0])>.72,coords[:,1],coords[:,0])
        v=np.where(abs(nrm[:,2])>.72,coords[:,1],coords[:,2])
        field=tile[(v*10.24).astype(int)%1024,(u*10.24).astype(int)%1024]
        gloss[q]+=(field-tile.mean())*.55
        tint[q]*=(1+.3*(field-tile.mean()))[:,None]
        c['grain'][q]=.20 if family=='steel' else .62
    # Faint metal brushing along the stock and concentric lines on turned pieces.
    metal=material('alu','enamel','graphite','steel','pin')
    coords=p[metal].copy();coords[:,0]*=.056;coords[:,1]*=.71
    grain=c['noise'](coords,.059,3)
    gloss[metal]+=.019*grain
    tint[metal]*=(1+.033*grain)[:,None]
    c['wear'][metal]=.88
    # Only horizontal steps pick up enough rub to expose the substrate.
    q=selection('crease','cradleLip','hinge','tube','toe','saddle','shankLip','tip','magHeel','frontRing')
    c['wear'][q]=1.06
    q=material('recess','glass')
    c['wear'][q]=.02;c['grain'][q]=.045;c['hd'][q]=0
    q=selection('noseCore','core')&(abs(n[:,:,1])<.74)
    c['mat'][q&selection('noseCore')]=c['mats'].index('oliveDeep')
    c['mat'][q&selection('core')]=c['mats'].index('enamel')
    # A continuous family of shallow, interrupted mould and press lines.
    def dist(x,y,path):
        d=np.full_like(x,1e3)
        for (u,v),(b,a) in zip(path,path[1:]):
            dx=b-u;dy=a-v
            t=np.clip(((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy),0.,1.)
            d=np.minimum(d,np.hypot((x-u)-dx*t,(y-v)-dy*t))
        return d
    side=abs(n[...,1])>.86
    def seam(prefix,points,width=1.6,depth=.038,shadow=.27):
        q=selection(prefix)&side
        x,y,_=loc(q)
        d=dist(x,y,points)
        cut=ss(width+.75,width*.25,d)
        h[q]-=cut*depth;ao[q]*=1-shadow*cut
        tint[q]*=(1-.31*cut)[:,None]
        gloss[q]+=.062*cut
        c['line'][q]=np.maximum(c['line'][q],.61*ss(1.05,.05,abs(d-width-.68)))
    seam('receiver',[(203,355),(362,355),(416,332),(577,332),(603,346),(1125,346)],2.5,.056,.42)
    seam('skirt',[(934,452),(949,470),(1109,470),(1126,457),(1233,457)],1.8)
    seam('cradleLip',[(488,471),(744,471),(731,522),(499,522),(488,471)],1.65)
    seam('cradleLip',[(503,530),(690,530)],1.35)
    seam('comb',[(186,310),(212,325),(345,325),(361,312),(380,302),(399,296),(425,294),(678,294)],2.3,.049,.35)
    seam('saddle',[(961,504),(1042,511),(1091,519),(1111,502)])
    seam('fore',[(1261,315),(1273,387),(1301,444),(1301,478)])
    seam('fore',[(1837,327),(1839,395),(1789,442),(1789,478)])
    seam('fore',[(1252,316),(1313,316),(1335,334),(1619,334),(1650,315),(1808,315)],1.25)
    for x in (1301,1789):seam('lowerReturn',[(x,438),(x,478)])
    seam('band',[(1236,302),(1239,423),(1227,446)],2.2,.048,.4)
    seam('band',[(1215,303),(1224,392)],1.35)
    seam('nearArm',[(1409,523),(1733,505)],5.4,.067,.37)
    seam('nearArm',[(1430,539),(1700,524)],1.28)
    seam('farArm',[(1381,516),(1757,482)],2.7,.054,.4)
    # A. Rubber wrap grooves seen in profile and across the shoulder.
    q=selection('pad')
    x,y,d=loc(q)
    v=(y-313-.176*(x-130))
    on=ss(-5,-1,v)*ss(216,210,v)*ss(152,146,x-.015*(y-313))
    ridge=ss(4,1.4,abs((v+9.5)%19-9.5))*on
    h[q]-=.078*ridge;ao[q]*=1-.49*ridge;tint[q]*=(1-.43*ridge)[:,None]
    gloss[q]+=ridge*.06
    # E. Folded dark channels remain legible as the silhouette simplifies.
    q=np.array([a=='mag' for a in names]+[False])[ids]&side
    x,y,d=loc(q)
    f=ss(1.405,1.305,abs(d))
    tint[q]*=(1-.57*f)[:,None];ao[q]*=1-.28*f
    gloss[q]+=.092*f
    c['dark'][q]=.35*f
    c['line'][q]=np.maximum(c['line'][q],.27*ss(1.36,1.40,abs(d)))
    c['wear'][q]*=.52-.25*f
    # Polish the raised crests while retaining the enamel in the channels.
    tint[q]*=(1+.38*ss(1.36,1.41,abs(d)))[:,None]
    gloss[q]-=.06*ss(1.36,1.41,abs(d))
    seam('magHeel',[(661,812),(667,810),(724,790),(791,760)],1.55)
    # F. The grip panel has a bevelled outer boundary and two cut directions.
    q=np.array([a=='grip' for a in names]+[False])[ids]&side
    x,y,d=loc(q)
    poly=[(978,566),(984,555),(992,553),(1067,559),(1002,724),(997,732),(985,734),(917,713)]
    a=np.full_like(x,1e4)
    for (u,v),(b,r) in zip(poly,poly[1:]+poly[:1]):
        a=np.minimum(a,((x-u)*(v-r)+(y-v)*(b-u))/np.hypot(b-u,r-v))
    inside=ss(1.7,3.8,a)
    tooth=lambda u:abs((u+.5)%1-.5)*2
    pattern=np.minimum(tooth((y-.51*x)/6),tooth((x+.291*y)/6))
    cross=ss(.085,.91,pattern)
    edge=ss(2.4,.35,abs(a))
    h[q]+=(.053*cross-.018)*inside-.052*edge
    ao[q]*=1-.32*edge-.31*inside*(1-cross)
    tint[q]*=(1-.24*edge-inside*(.38-.24*cross))[:,None]
    gloss[q]+=.07*inside-.085*ss(17,1,abs(x-913+(y-672)*.425))
    # H. Circumferential grooves, fluted knob, stepped cap, blind metallic glass.
    q=selection('opticRing1')
    x,y,d=loc(q)
    v=ss(724,727,x)*ss(762,759,x)*ss(2.25,.25,abs((x-728+2.5)%5-2.5))
    h[q]-=.052*v;ao[q]*=1-.35*v;tint[q]*=(1-.44*v)[:,None]
    q=selection('turret')
    x,y,d=loc(q)
    v=ss(76,80,y)*ss(101,98,y)*ss(.44,.08,abs((np.arctan2(d*S,x-927)*32/np.pi/2+.5)%1-.5))
    h[q]-=.054*v;ao[q]*=1-.29*v;tint[q]*=(1-.48*v)[:,None]
    q=selection('dial')&side
    x,y,d=loc(q)
    v=np.hypot(x-927,y-149)
    ring=ss(2,.3,np.minimum(abs(v-26),abs(v-33)))
    h[q]-=.04*ring;ao[q]*=1-.34*ring;tint[q]*=(1-.4*ring)[:,None]
    q=selection('glass')
    x,y,d=loc(q)
    r=np.hypot(d*S,y-149)
    tint[q]*=np.stack((.75+.16*np.cos(r*.38),1+.25*np.sin(r*.08),1+.24*np.sin(r*.11)),1)
    # J. The nonslip heels of the two folded arms.
    for name,l,t in [('toeNear',1392,515),('toeFar',1344,494)]:
        q=selection(name);x,y,d=loc(q)
        u=x-l;z=y-t+.061*u
        ridge=ss(25,27,z)*ss(3.1,1,abs((u+8+5.05)%10.1-5.05))
        h[q]-=.05*ridge;ao[q]*=1-.35*ridge;tint[q]*=(1-.54*ridge)[:,None]
        h[q]-=.035*ss(2.5,.5,abs(z-25))
    # K. Shallow rings around the rim. Sockets are backed by their actual closed surfaces.
    q=selection('tip')
    x,y,d=loc(q)
    socket=ss(41,36,np.hypot(y-376,d*S))*ss(2154,2161,x)*ss(2268,2261,x)
    v=ss(2.1,.38,np.minimum(abs(x-2157),abs(x-2266)))
    h[q]-=.035*v
    ao[q]*=1-.61*socket-.24*v
    tint[q]*=((1-.7*v)*(1-.93*socket))[:,None];c['dark'][q]=.87*socket
    gloss[q]+=.24*socket
    # A–K. Independent explicit masks, one set of marks on the reference side.
    # Friction brightens the polymer, only steel and coated metal can expose metal.
    rng=np.random.default_rng(686125)
    q=(n[:,:,1]<-.53)&(ids>=0)&~material('glass','recess')
    x,y,d=loc(q)
    mark=np.zeros(x.shape,'f4');scuff=mark.copy()
    def stroke(u,v,l,tilt,width,value,chip=False):
        close=(x>u-3)&(x<u+l+3)&(abs(y-v)<3+l*abs(tilt))
        xx=x[close];yy=y[close]
        amp=ss(width+.73,.1,abs((yy-v)-tilt*(xx-u)))*ss(u-1,u+1,xx)*ss(u+l+1,u+l*.5,xx)
        target=mark if chip else scuff
        target[close]=np.maximum(target[close],amp*value)
    for u,v,count,length,ang in [(222,292,5,39,-.21),(337,452,4,36,.12),(781,356,6,46,-.38),(1179,439,4,29,-.21),(651,697,5,45,-.58),(1005,479,4,27,-.29),(1055,152,5,22,-.31),(1657,317,6,33,.21),(1511,449,7,48,-.22)]:
        for i in range(count):
            stroke(u+rng.random()*22,v+rng.random()*16,length*rng.uniform(.25,1),ang+rng.random()*.23,rng.uniform(.52,1.14),rng.uniform(.5,1.))
    groups=[(150,284,21,6),(188,568,29,11),(193,552,8,20),(253,246,39,7),(633,255,33,13),(417,434,62,7),(1033,423,54,6),(500,500,18,29),(731,527,12,12),(622,813,15,13),(783,757,11,8),(672,795,39,12),(955,511,14,9),(903,751,30,11),(1028,631,18,29),(1188,570,34,8),(1209,467,24,7),(774,215,16,13),(1082,225,17,6),(915,125,16,6),(948,167,5,11),(1784,442,41,9),(1318,471,48,9),(1452,441,52,5),(1380,557,13,7),(1791,521,21,6),(1957,353,19,4),(2272,394,14,24),(2265,337,16,6)]
    for u,v in [(685,111),(724,106),(789,111),(862,118),(974,116),(1037,106),(1136,105),(1851,336),(1911,343),(2083,349),(2106,345)]:groups.append((u,v,9,10))
    for u,v,dx,dy in groups:
        nearby=(abs(x-u)<dx+6)&(abs(y-v)<dy+4)
        xx=x[nearby];yy=y[nearby]
        mask=mark[nearby]
        for j in range(int(10+dx*.53)):
            a=u+rng.triangular(-dx,0,dx);b=v+rng.triangular(-dy,0,dy)
            rr=np.hypot((xx-a)/rng.uniform(.78,2.4),(yy-b+.14*(xx-a))/rng.uniform(.63,1.22))
            mask=np.maximum(mask,ss(1.33,.18,rr)*rng.uniform(.44,1.))
        mark[nearby]=mask
    gloss[q]-=.135*scuff+.088*mark
    h[q]-=.014*scuff+.018*mark
    tint[q]*=(1+.72*scuff+.59*mark)[:,None]
    c['line'][q]=np.maximum(c['line'][q],np.maximum(1.19*mark,.75*scuff))
    # A handful of handling streaks follow the long axis of broad painted plates.
    q=selection('receiver','skirt','crease','mag','nearArm','comb','fore','hood')&side
    f=p[q].copy();f[:,0]*=.056
    wear=ss(1.55,2.73,c['noise'](f,.081,5))*ss(-.1,1.05,c['noise'](p[q],1.47,8))
    gloss[q]-=.10*wear
    tint[q]*=(1+.43*wear)[:,None]
    h[q]-=.006*wear
    if not c.get('test'):
        np.savez_compressed(w/'qa/local-wear.npz',chips=mark.astype('f2'),scratches=scuff.astype('f2'))
    print('Local masks',np.sum(mark>.1),np.sum(scuff>.1))
    # Additional materials have half the aluminium grain coefficient in the shared
    # kit. Compensate on mouldings, with a much smoother band at hand contacts.
    q=material('olive','oliveDeep','oliveWarm')
    x,y,d=loc(q)
    palm=ss(30,5,abs(x-943+(y-633)*.42))*ss(526,574,y)*ss(751,705,y)
    cheek=ss(716,520,x)*ss(310,251,y)
    c['grain'][q]=5.6-2.8*palm-1.6*cheek
    c['grain'][material('rubber')]=1.57
    c['grain'][material('alu')]=2.31
    c['grain'][material('enamel')]=5.32
    c['grain'][material('pin')]=1.43
    # Keep the worn lip bright but isolate broad patches from edge exposure.
    for q,attenuation in [(selection('fore','hood','lowerReturn','slat'),.58),
                          (np.array([a=='mag' for a in names]+[False])[ids],.69)]:
        old=c['dark'][q]
        shield=1.-(1.-old)*(1.-attenuation)
        tint[q]*=((1.-.55*old)/(1.-.55*shield))[:,None]
        c['dark'][q]=shield
        c['wear'][q]*=.76
    # Drawn steel has a directional lay. Do not scatter bumps into the lens.
    q=material('graphite','steel')
    u=p[q].copy();u[:,0]*=.12
    h[q]+=.0043*c['noise'](u,.132,12)
    c['grain'][q]=1.22
    q=material('glass')
    c['dark'][q]=1.
    tint[q]*=2.22
    c['grain'][q]=0
    # Keep the original material response and add the authored second pass.
    from relief import apply
    apply(c,h,ao,names)
    return h,np.full(shape,.50,'f4'),ao
