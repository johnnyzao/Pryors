"""Second LB-6 surface pass. Art coordinates follow the v2 drawing.
Material tint changes with the coating. Only AO carries the occlusion of the new relief.
"""
import numpy as np
from pathlib import Path
w=Path(__file__).parent
def ss(a,b,v):
    u=np.clip((v-a)/(b-a),0,1)
    return u*u*(3-2*u)
def strip(d,width=1.6):
    return ss(width+1,.12,abs(d))
def disk(x,y,a,b,r):
    return np.hypot(x-a,y-b)-r
def box(x,y,a,b,w,h,r=2):
    u=np.abs(x-a)-w*.5+r
    v=np.abs(y-b)-h*.5+r
    return np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(0,np.maximum(u,v))-r
def path(x,y,p,closed=False):
    d=np.full_like(x,1e4)
    inside=np.zeros_like(x,'?')
    if closed:p=p+[p[0]]
    for (a,b),(m,n) in zip(p,p[1:]):
        u=x-a;v=y-b;j=m-a;k=n-b
        t=np.clip((u*j+v*k)/max(.001,j*j+k*k),0.,1.)
        d=np.minimum(d,(u-j*t)**2+(v-k*t)**2)
        if closed and k:inside^=((y>b)!=(y>n))&(u<j*v/k)
    return np.sqrt(d)*np.where(inside,np.float32(-1),np.float32(1))
def bevel(d,w=2):
    return ss(w,-w,d)
def comb(x):
    return abs((x+.5)%1-.5)*2
def badge(x,y):
    # Recessed model designation, with only the approved identifier.
    strokes=[[(0,0),(0,18),(11,18)],[(16,18),(16,0),(25,0),(28,3),(28,6),(25,9),(16,9)],
            [(25,9),(28,11),(28,15),(25,18),(16,18)],[(34,10),(42,10)],
            [(59,1),(57,0),(51,0),(47,5),(47,15),(50,18),(57,18),(60,15),(60,11),(57,8),(51,8),(47,11)]]
    return np.minimum.reduce([path(x,y,p) for p in strokes])-1.54
class Field:
    def __init__(self,c,h,ao,names):
        self.c=c;self.h=h;self.ao=ao
        self.names=names
        self.side=abs(c['N'][...,1])
        self.regions={}
    def pick(self,*prefixes,side=0.,exact=False):
        self.save()
        c=self.c
        chosen=np.array([(name in prefixes if exact else name.startswith(prefixes)) for name in self.names]+[False])
        q=chosen[c['id']]&(self.side>=side)
        self.q=np.nonzero(q)
        self.p=p=c['P'][self.q]
        self.delta=np.zeros(len(p),'f4')
        self.scale=np.ones(len(p),'f4')
        self.polish=np.zeros(len(p),'f4')
        self.crease=np.ones(len(p),'f4')
        self.worn=np.zeros(len(p),'f4')
        self.key=prefixes[0]
        self.variation=ss(-1.5,1.4,c['noise'](p,.43,33)*.75+c['noise'](p,1.8,31)*.48)
        return p[:,0]*23.5+985,630-p[:,2]*23.5,p[:,1]*23.5
    def save(self):
        if not hasattr(self,'q'):return
        c=self.c;q=self.q
        self.h[q]+=self.delta
        self.ao[q]*=self.crease
        c['tint'][q]*=self.scale[:,None]
        c['gloss'][q]+=self.polish
        c['line'][q]=np.maximum(c['line'][q],self.worn)
        self.regions[self.key]=[len(self.delta),int((abs(self.delta)>.012).sum()),int((self.crease<.92).sum())]
    def finish(self,mask,tint=1.,rough=0.,grain=1.):
        self.scale*=1+(tint-1)*mask
        self.polish+=rough*mask
        if grain!=1:self.c['grain'][self.q]*=1+(grain-1)*mask
    def edge(self,mask,strength=1.,wear=.81):
        # Broken highlights, not an all-around white outline.
        a=mask*strength
        self.scale*=1+a*(.23+.72*self.variation)
        self.polish-=a*(.08+.084*self.variation)
        self.worn=np.maximum(self.worn,a*(.10+wear*self.variation**1.74))
    def cut(self,d,depth=.064,span=1.7,shade=.42):
        g=strip(d,span)
        self.delta-=g*depth
        self.crease*=1-g*shade
        self.polish+=g*.035
        return g
    def raised(self,d,depth=.091,width=2.6,tint=1.17,rough=-.045,edge=.56):
        g=bevel(d,width)
        self.delta+=depth*g
        self.finish(g,tint,rough)
        self.crease*=1-.43*strip(d-width*.95,width*.92)
        self.edge(strip(d+width*.65,1.6),edge)
        return g
    def pressed(self,d,depth=.104,width=2.4,tint=.88,rough=.052):
        g=bevel(d,width)
        self.delta-=depth*g
        self.crease*=1-.25*g-.28*strip(d+1,2.1)
        self.finish(g,tint,rough)
        self.edge(strip(d-1.6,1.25),.47)
        return g
    def socket(self,x,y,a,b,r=10,rot=.1,slot=False):
        u=(x-a)*10/r;v=(y-b)*10/r
        rho=np.hypot(u,v)
        self.cut(rho-9.85,.063,1.93,.62)
        self.raised(rho-7.9,.072,1.76,1.64,-.10,.78)
        if slot:
            cut=box(u*np.cos(rot)+v*np.sin(rot),-u*np.sin(rot)+v*np.cos(rot),0,0,12,3,1)
        else:
            cut=rho*np.cos((np.arctan2(v,u)+rot+np.pi/6)%(np.pi/3)-np.pi/6)-3.4
        self.pressed(cut,.092,1.1,.37,.11)
    def stamp(self,x,y,a,b):
        # Fine oxide stays on the letter walls. The bevel is picked out by the material.
        d=badge((x-a)*1.13,(y-b)*1.10)
        k=bevel(d,.93)
        self.delta-=.062*k
        self.crease*=1-.33*k
        self.finish(k,1.87,-.074)
        self.edge(strip(d-1,.57),.22)
def apply(c,h,ao,names):
    f=Field(c,h,ao,names)
    n=c['N']
    # Preserve directional brushwork but keep panel reflections clean.
    def mat(*a):return np.isin(c['mat'],[c['mats'].index(t) for t in a])
    c['grain'][mat('alu','enamel')]*=.67
    c['grain'][mat('olive','oliveDeep','oliveWarm')]*=.76
    c['grain'][mat('steel','graphite')]*=.72
    c['fine']=.62
    # Raised metal spine, sealed around each of the six angled openings.
    x,y,z=f.pick('receiver',side=.82)
    f.finish(1,.83,.021)
    f.cut(path(x,y,[(192,352),(357,352),(409,327),(580,327),(611,341),(727,341)]),.051,1.75)
    d=path(x,y,[(791,303),(804,291),(1175,291),(1194,303),(1194,330),(1181,342),(797,342),(788,332)],True)
    f.raised(d,.067,3.8,1.22,-.045,.43)
    f.cut(path(x,y,[(813,298),(1167,298)]),.036,1.65,.21)
    for i in range(6):
        a=808+66*i
        d=box(x+.225*(y-313),y,a+22.5,322.5,45,19,5)
        f.raised(d-4.1,.039,2,1.18,-.045,.40)
        f.cut(d-1,.044,1.2,.36)
    # Long shallow mounting plate in the unused space over the graphite fold.
    # Its ends align with the vent bank, with a second smaller press on the reverse face.
    d=path(x,y,[(791,372),(813,353),(1004,353),(1024,348),(1139,348),(1163,360),(1163,377),(1150,388),(1032,388),(1012,383),(814,383)],True)
    f.cut(d-2,.068,2.5,.57)
    f.raised(d+1,.123,3.3,.62,-.081,.84)
    f.socket(x,y,820,368,10,.33)
    f.socket(x,y,1139,368,14,-.46,True)
    k=box(x,y,925,368,155,15,7)
    f.pressed(k,.094,2.05,.55,.084)
    pressed=box(x,y,925,368,135,6,3)
    f.raised(pressed,.049,1.87,1.29,-.084,.52)
    # Two distinct finishes on the stamped insert and short knurled pad.
    r=box(x,y,1068,368,76,23,5)
    f.raised(r,.087,2.65,2.3,-.087,.79)
    knurl=bevel(r+3,1.8)*ss(.82,.09,np.minimum(comb((x+y*.22)/6.7),comb((y-x*.20)/6.8)))
    f.delta-=.045*knurl
    f.crease*=1-.27*knurl
    f.finish(knurl,.8,.093)
    # A model stamp between the cover and the plate. Readable from either side.
    f.stamp(np.where(z<0,x,1501-x),y,724,357)
    # Rolled band with changing radius and a narrow contact line on the proud shoulder.
    x,y,z=f.pick('crease',side=.68)
    t=ss(440,519,x)
    v=(y-428+18*t)/(14+2*t)
    f.delta+=.136*np.maximum(1.-v*v,0.)
    f.finish(1,.86,-.012)
    f.edge(strip(v+.69,.12)*ss(.95,.62,abs(v+.69)*3),.52)
    f.cut((v-.70)*14,.044,1.46,.36)
    # Two-bolt back plate. A pair of roll marks follows the lower return.
    x,y,z=f.pick('skirt',side=.82)
    f.finish(1,1.09,.003)
    d=path(x,y,[(237,454),(278,447),(454,447),(468,454),(469,479),(453,487),(326,487),(292,480),(237,477)],True)
    f.raised(d,.084,3.6,.68,-.06,.61)
    for a,b,r in [(306,472,10),(413,464,8),(462,462,7)]:
        f.cut(disk(x,y,a,b,r+3.6),.055,1.7,.58)
    f.pressed(box(x,y,358,466,54,12,5),.069)
    d=path(x,y,[(752,456),(774,435),(910,435),(927,446),(927,469),(910,477),(778,477)],True)
    f.raised(d,.097,3.1,1.59,-.068,.62)
    f.pressed(box(x,y,838,455,71,16,7),.088)
    f.socket(x,y,783,455,9)
    f.socket(x,y,897,455,14,.66,True)
    x,y,z=f.pick('pocket',side=.79)
    f.finish(1,1.38,-.042)
    f.pressed(box(x,y,331,386,94,8,4),.065,1.9,.80)
    f.raised(box(x,y,667,381,67,13,5),.062,2.1,.73,-.047,.75)
    f.cut(box(x+.316*(y-362),y,501,370.5,159,29,6),.043,1.65)
    x,y,z=f.pick('cradleLip',side=.78)
    f.finish(1,.83,-.027)
    f.raised(box(x,y,611,497,204,34,10),.075,2.42,1.18,-.052,.74)
    f.cut(box(x,y,611,497,190,25,7),.048,1.51)
    for a in [500,723]:f.socket(x,y,a,481,8,.35)
    f.edge(strip(y-527,2.4)*ss(465,514,x)*ss(743,709,x),.90,.97)
    x,y,z=f.pick('cradle','pocketBase',side=.83,exact=True)
    u=np.where(y>440,x-606,x-498)
    v=np.where(y>440,y-497,y-370)
    m=box(u,v,0,0,116,11,4)
    f.raised(m,.092,2.25,2.4,-.17,.54)
    f.cut(np.minimum.reduce([box(u,v,i,0,17,5,2) for i in (-36,-12,12,36)]),.047,1.07,.27)

    # Double mould split and raised return following the shoulder pad.
    x,y,z=f.pick('comb',side=.76)
    d=path(x,y,[(192,303),(192,286),(213,267),(254,258),(593,258),(624,262),(646,273),(657,281),(647,290),(422,290),(397,294),(374,302),(351,319),(219,319)],True)
    f.pressed(d,.081,3.8,.89,.036)
    f.cut(d,.041,1.33,.33)
    e=path(x,y,[(196,305),(218,317),(349,317),(374,301),(397,294),(421,290),(640,290)])
    f.edge(strip(e,2.1)*.77,.68,.72)
    # Fine pebbling in the protected section with a buffed smooth contact crown.
    f.finish(bevel(d+2),1,-.03,.86)
    f.finish(ss(287,248,y)*ss(300,468,x),1.09,-.105,.62)
    f.socket(x,y,221,291,10,.23,True)
    f.socket(x,y,608,275,8,.23,True)
    x,y,z=f.pick('heel',side=.76,exact=True)
    f.raised(path(x,y,[(199,510),(262,485),(320,502),(218,552),(204,553)],True),.063,2.4,.85,-.03,.51)
    f.socket(x,y,209,533,9,.74)
    x,y,z=f.pick('pad',side=.81)
    f.cut(x-158-.041*(y-313),.061,1.96,.5)
    x,y,z=f.pick('saddle',side=.75,exact=True)
    f.raised(path(x,y,[(944,456),(1096,456),(1106,467),(1103,493),(1085,514),(953,499)],True),.076,2.65,.91,-.071,.55)
    for a,b,r in [(965,480,14),(1079,481,13)]:f.cut(disk(x,y,a,b,r),.071,2,.54)
    for i in range(3): f.pressed(box(x+.29*(y-480),y,999+i*19,481,9,21,4),.065,1.97,.85,.042)
    x,y,z=f.pick('grip',side=.68,exact=True)
    d=path(x,y,[(977,566),(985,554),(995,552),(1067,559),(1003,725),(997,733),(984,735),(917,714)],True)
    f.raised(d-5,.049,2.46,1.01,-.074,.34)
    f.cut(d,.052,1.74,.33)
    k=bevel(d+3,1.6)
    f.finish(k,.69,.01,.58)
    f.delta+=k*.051*ss(.19,.85,np.minimum(comb((y-.51*x)/6),comb((x+.291*y)/6)))
    x,y,z=f.pick('gripHeel',side=.54)
    f.cut(y-(x-880)*.31-754,.046,1.9,.36)
    # Front: preserve the position, count and slant of the ventilation wells.
    x,y,z=f.pick('foreL','foreR',side=.8,exact=True)
    f.finish(1,.86,.018)
    ch=path(x,y,[(1290,345),(1302,337),(1769,337),(1785,346),(1772,374),(1759,379),(1297,379),(1289,368)],True)
    f.raised(ch,.078,3,.86,-.06,.51)
    for i in range(7):
        d=box(x+.31*(y-350),y,1330+70*i,358.5,50,18,5)
        f.raised(d-4.1,.048,1.95,1.07,-.04,.45)
        f.cut(d-1.6,.044,1.55,.31)
    # A blued backing liner and a narrow bright lip under the original olive ribs.
    d=path(x,y,[(1290,424),(1312,385),(1324,382),(1760,382),(1776,391),(1743,429),(1300,429)],True)
    k=f.raised(d,.077,3,.77,-.087,.60)
    c['mat'][f.q]=np.where(k>.46,c['mats'].index('graphite'),c['mat'][f.q])
    f.cut(d-1.9,.049,1.49,.37)
    f.edge(strip(y-389,1.55)*k,.79,.91)
    f.edge(strip(y-423,1.55)*k,.59,.78)
    for a,b in [(1277,344),(1812,348)]:
        f.raised(disk(x,y,a,b,16),.055,2.28,.81,-.085,.46)
        f.cut(disk(x,y,a,b,11.38),.061,1.65,.62)
    f.pressed(path(x,y,[(1788,421),(1816,368),(1830,372),(1830,389)],True),.075,2.65,.75,.03)
    x,y,z=f.pick('hood',side=.82)
    f.finish(1,.88,-.025)
    d=path(x,y,[(1331,317),(1341,309),(1619,309),(1630,313),(1619,322),(1341,322)],True)
    f.pressed(d,.068,2.1,.72,.025)
    for i in range(5):f.raised(box(x+.18*(y-284),y,1369+54*i,291,43,23,6),.061,2.27,1.23,-.047,.54)
    x,y,z=f.pick('flute',side=.71)
    u=x+.405*(y-383)
    t=np.abs((u-1350+16)%32-16)
    f.delta+=.074*np.maximum(1.-(t/7.8)**2,0.)*ss(383,389,y)*ss(430,425,y)
    f.edge(strip(t-5.,1.16)*ss(413,428,y),.8,.51)
    f.finish(1,.91,-.094)
    x,y,z=f.pick('lowerReturn',side=.72)
    f.cut(path(x,y,[(1258,412),(1286,446),(1789,446),(1849,396)]),.084,1.93,.44)
    f.raised(box(x,y,1544,459,482,18,7),.064,2.97,.93,-.079,.54)
    for a in [1323,1762]:f.socket(x,y,a,458,8,.34,True)
    for a in [1358,1676]:f.pressed(box(x,y,a+26,458,54,7,3),.055,1.56,.84)
    x,y,z=f.pick('band',side=.74,exact=True)
    f.raised(box(x-.027*(y-320),y,1225,352,34,105,6),.084,3,.65,-.014,.72)
    for i in range(5):f.pressed(box(x-.025*(y-320),y,1224,311+i*12,18,5.5,2.4),.056,1.43,.67)
    f.cut(disk(x,y,1220,424,15),.065,2.81,.59)
    # Rolled metal on the independent curved magazine. Recover drawing-space
    # lateral and longitudinal coordinates without reading the packed UV direction.
    x,y,z=f.pick('mag',side=.59,exact=True)
    t=(y-491)/305
    for _ in range(5):
        a,b=511+13*t+84*t*t,710+19*t+50*t*t
        u=np.clip((x-a)/(b-a),0,1)
        t=(y-491+t*t*(5-2*u))/(322-61*u+28*u*(1-u))
    span=b-a
    f.finish(1,.64,-.109,.57)
    crest=np.minimum.reduce([abs(u-k) for k in (.048,.270,.492,.714,.939)])*span
    notch=ss(.131,.203,t)*ss(.984,.925,t)
    dome=ss(8.,.3,crest)
    f.delta+=.140*dome*notch
    f.finish(dome*notch,1.55,-.094)
    f.edge(strip(crest-3.15,1.43)*notch,.94,1.06)
    f.edge(strip(crest-1.04,1.33)*notch,.60,.85)
    # A drawn bead at either end of each stamped channel.
    for i in range(4):
        d=box((u-.157-i*.222)*span,t*300,0,166,22,222,10.8)
        f.pressed(d,.082,3.1,.77,.037)
        f.edge(strip(d-1,1.38)*ss(.74,.87,t),.79,1.1)
    f.cut((t-.927)*300,.061,2,.35)
    f.raised(box(u*180,t*300,90,284.7,162,8.1,2.7),.043,1.5,1.33,-.073,0)
    x,y,z=f.pick('magHeel',side=.71)
    r=path(x,y,[(620,820),(665,805),(706,790),(778,756)])
    clearance=ss(10,15,np.hypot(x-644,y-814))
    f.cut(r+12*(1-clearance),.074,2.25,.39)
    f.edge(strip(r-4,2)*ss(602,628,x)*clearance,.76,.94)
    f.socket(x,y,644,814,8,.6,True)


    # Independent black-oxide and satin bands. The glass retains its unmarked coating.
    x,y,z=f.pick('optic',exact=True)
    f.finish(1,.70,.074,.53)
    for center,diam in [(767,4),(780,4),(817,6),(851,4),(1009,6),(1026,6),(1065,7),(1119,8)]:
        f.raised(abs(x-center)-diam*.5,.052,1.9,1.32,-.094,.63)
    f.cut(x-1073,.057,1.41,.4)
    theta=np.arctan2(y-149,z)
    q=ss(1077,1081,x)*ss(1118,1114,x)
    f.finish(q,.73,.027)
    cross=ss(.49,.04,np.minimum(comb((x-1080)*.112+theta*26/np.pi),comb((x-1080)*.112-theta*26/np.pi)))
    f.delta-=q*cross*.045
    f.crease*=1-.19*cross*q
    f.finish(q*cross,.76,.063)
    x,y,z=f.pick('opticRing')
    f.finish(1,.77,.038,.65)
    a=np.arctan2(y-149,z)
    for start,width in [(679,40),(718,51),(783,17),(856,40),(968,39),(1031,27),(1130,26)]:
        mid=start+width/2
        core=ss(width*.49,width*.34,abs(x-mid))
        f.finish(core,1.08,-.059)
        f.edge(strip(abs(x-mid)-width*.36,1.35),.79,.92)
        if width>25:
            f.cut(abs(x-mid)-width*.255,.066,1.6,.41)
        if start in (856,968):
            # Two retaining saddles with an inset double screw tab at either side.
            yy=(y-148)*.88
            f.raised(box(x,yy,mid,0,29,25,7),.092,2.4,1.54,-.061,.6)
            f.socket(x,yy,mid,0,9,.48)
        if start==679 or start==1031:
            teeth=core*ss(.24,.81,comb(a*24/np.pi))
            f.delta+=teeth*.039
            f.crease*=1-(core-teeth)*.32
    # Distinct recessed dial face and fine interrupted index ticks.
    x,y,z=f.pick('dial')
    x=x-927;y=y-149
    d=np.hypot(x,y)
    a=np.arctan2(y,x)
    f.finish(1,.79,.029)
    f.raised(d-33,.070,2.2,1.28,-.087,.69)
    f.pressed(d-23,.091,1.99,.65,.063)
    f.raised(d-17,.070,1.98,1.38,-.068,.43)
    f.pressed(box(x*.952+y*.306,y*.952-x*.306,0,0,25,6,2.8),.104,1.68,.37,.153)
    dial_ticks=ss(.69,.08,comb(a*8/np.pi))*ss(25,27,d)*ss(34,31,d)
    f.delta-=.062*dial_ticks
    f.finish(dial_ticks,3.8,-.143)
    f.edge(strip(d-35,1.09),.65,.91)
    x,y,z=f.pick('turret')
    d=np.hypot(x-927,z)
    f.finish(1,.84,.042)
    f.raised(d-26,.076,2.3,.81,.003,.55)
    f.pressed(d-19,.076,2,1.37,-.061)
    f.cut(y-105,.091,2.72,.59)
    f.edge(strip(y-98,1.44),.76,.86)
    f.edge(strip(y-117,1.69),.71,.86)
    f.pressed(box(x,z,927,0,26,6,2),.093,1.68,.41,.136)
    x,y,z=f.pick('bridge',side=.76,exact=True)
    f.finish(1,1.31,-.069)
    for a,b in [(807,210),(1045,207)]:
        f.raised(disk(x,y,a,b,19),.064,2.46,.86,-.083,.69)
        f.cut(disk(x,y,a,b,14.4),.065,1.7,.61)
    f.raised(box(x,y,919,201,107,9,3.5),.074,1.76,1.32,-.068,.48)
    x,y,z=f.pick('seat',side=.72)
    f.raised(box(x,y,915,277,402,15,5),.053,1.94,.76,-.07,.75)
    for a in [744,1090]:f.socket(x,y,a,277,7,.64,True)
    # A true colour and roughness split on the exposed steel, not a directional highlight.
    x,y,z=f.pick('tip','tube','frontRing','frontBand','shank','shankLip','trim',exact=True)
    f.finish(1,.71,.075,.52)
    for i in [1862,1891,1916,2088,2108,2130,2152,2265]:
        f.cut(x-i,.065,1.69,.55)
        f.edge(strip(x-i-3,1.37),.68,.74)
    a=np.arctan2(y-376,z)
    k=ss(1860,1864,x)*ss(1891,1887,x)*ss(.29,.83,comb(a*22/np.pi))
    f.delta+=k*.051
    f.finish(k,1.32,-.078)
    # Protective hems of the folded arms and a recessed application to the pivot.
    for name,p in [('nearArm',[(1447,502),(1718,490),(1726,510),(1449,526)]),('farArm',[(1405,501),(1713,468),(1729,490),(1408,526)])]:
        x,y,z=f.pick(name,side=.81)
        d=path(x,y,p,True)
        f.raised(d,.079,2.72,.85,-.051,.66)
        f.pressed(d+6,.081,2,.81,.028)
        f.socket(x,y,*((1461,515) if name=='nearArm' else (1424,512)),8,.3)
    # Existing fastener heads remain circular. Cut the slots into their caps.
    # All placements come from the already approved profile and the unchanged exterior.
    for name,a,b,r in [('sidePin0',260,386,7),('sidePin1',605,380,7),('sidePin2',306,472,10),('sidePin3',413,464,8),('sidePin4',462,462,7),
                        ('foreRear',1277,344,8),('foreFront',1812,348,8),('saddleBack',965,480,9),('saddleFront',1079,481,8),('bandPin',1220,424,9),('bridgeRear',807,210,11),('bridgeFront',1045,207,11),('hingeHub',1781,489,11)]:
        x,y,z=f.pick(name,side=.69)
        u=x-a;v=y-b
        f.finish(1,.85,-.062,.45)
        f.edge(strip(np.hypot(u,v)-r*.71,1.2),.61,.78)
        if name.startswith(('bridge','saddle','hinge','band')):
            f.pressed(box(.94*u+.342*v,.94*v-.342*u,0,0,r*1.27,3.51,1.43),.103,1.08,.27,.15)
        else:f.pressed(np.hypot(u,v)-r*.35,.063,1.17,.48,.12)
    f.save()
    if not c.get('test'):
        import json
        (w/'qa/regions.json').write_text(json.dumps(f.regions,indent=2))
    print('Authored fields',len(f.regions),'height',float(h.min()),float(h.max()),'AO',float(ao.min()),float(ao.max()))

