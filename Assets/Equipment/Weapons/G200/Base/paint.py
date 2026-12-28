"""G-200 v2 surface pass. Artwork-space masks evaluated on the mesh, never camera projection."""
import os,sys,json
from pathlib import Path
import cv2,numpy as np
W=Path(__file__).resolve().parent
ROOT=W.parents[3]
S=ROOT/'.agents/skills/pryors-weapons/scripts'
sys.path.insert(0,str(S))
from textures import noise,ss,bleed,MATS as family,ZONES,blur
import sheet
cv2.setNumThreads(3)
# Diagnostic only. Letters on the broad uninterrupted cheek, both sides.
SKIN=dict(part='stock',left=((-870+285)/22,(630-403)/22,7.9),right=((-870+459)/22,(630-403)/22,7.9),bands=[(36.8,2.4,'rust'),(40,.94,'cream')])
MATS=dict(family,
    parker=((.037,.038,.045),.432,.35,(.30,.30,.31),.30,1.,.69),
    recess=((.005,.005,.006),.72,.05,(.03,.03,.035),.59,.07,.08),
    canvas=((.202,.170,.106),.875,0.,(.29,.25,.18),.81,0.,.37),
    web=((.115,.096,.061),.795,0.,(.23,.18,.11),.72,0.,.46))
MATS['polymer']=((.022,.0225,.025),.645,0.,(.061,.059,.058),.52,0.,.46)
MATS['steel']=((.145,.147,.162),.37,1.,(.45,.44,.44),.27,1.,.81)
MATS['alu']=((.034,.035,.041),.505,0.,(.39,.385,.39),.34,1.,.72)
def pattern(u,period,thickness):
    return ss(thickness+.78,thickness-.58,np.abs((u+.5*period)%period-.5*period))
def distline(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    l=np.hypot(dx,dy);t=np.clip((dx*(x-a[0])+dy*(y-a[1]))/l,0,l)
    return np.hypot(x-a[0]-t*dx/l,y-a[1]-t*dy/l),t
def field(x,y,poly):
    # Signed, in drawing pixels
    inside=np.zeros_like(x,bool);dist=np.full_like(x,1e5)
    for a,b in zip(poly,poly[1:]+poly[:1]):
        d,_=distline(x,y,a,b);dist=np.minimum(d,dist)
        if a[1]!=b[1]:inside^=((a[1]>y)!=(b[1]>y))&(x<a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
    return np.where(inside,dist,-dist)
def raised(d,w=1.35):return ss(-w,w,d)
def slab(x,l,r):return raised(np.minimum(x-l,r-x))
def band(d,t=1):return raised(t-abs(d),.95)
def layers():
    root=ROOT/'Assets/Shared/Materials/Dock07'
    return {(key,k):cv2.imread(str(root/key/(key+'_'+k+'.png')),0).astype('f4') for key in ('ochre','steel','rubber') for k in ('basecolor','roughness')}
def stroke(x,y,points,w,dash=False):
    a=0.;start=0.
    for p,q in zip(points,points[1:]):
        d,t=distline(x,y,p,q)
        h=raised(w-d,.86)
        if dash:h*=pattern(t+start,8.35,2.55)
        a=np.maximum(a,h);start+=np.hypot(q[0]-p[0],q[1]-p[1])
    return a
def paint(name,material,p,n,dock,rng):
    # Each region uses local coordinates. Long strokes also alter the roughness.
    x=870+22*p[:,0];y=630-22*p[:,2];t=22*p[:,1];s=abs(n[:,1]);face=ss(.53,.87,s)
    z=np.zeros_like(x);height=z.copy();tone=z+1.;rough=z.copy();occ=z+1.;scratch=z.copy();heat=z.copy()
    grain=rng.normal(0,1,len(x)).astype('f4')
    def line(points,w=1,dash=False):return stroke(x,y,points,w,dash)*face
    def rim(poly,depth,shade,cut):
        nonlocal height,tone,rough,occ
        d=field(x,y,poly);q=raised(d,2.9)*face;e=band(d,1.3)*face
        height-=depth*q+.31*depth*e;occ*=1-.43*e;tone*=1-shade*q;rough+=cut*q
        return d
    def nick(x0,y0,dx,dy,w=1):
        nonlocal scratch
        scratch=np.maximum(scratch,line([(x0,y0),(x0+dx*.34,y0+dy*.42),(x0+dx,y0+dy)],w))
    def mark(cx,cy,w,h):
        nonlocal heat
        heat=np.maximum(heat,ss(1.05,.12,np.hypot((x-cx)/w,(y-cy)/h))*face)
    if name=='stock':
        d=rim([(230,415),(235,404),(245,399),(254,398),(526,388),(541,390),(549,398),(552,425),(548,434),(531,441),(452,463),(384,493),(266,557),(251,561),(242,558),(235,549),(234,538)],1.65,.16,.048)
        slits=pattern(x+(y-420)*.207-272,22,3.05)*slab(x,253,394)*slab(y,420,468)*face
        tone*=1-.46*slits;height-=.6*slits;occ*=1-.23*slits
        nick(458,364,42,-5);nick(460,367,32,-3,.72);nick(209,532,11,17,.83);mark(237,629,38,19)
        rough-=.052*np.exp(-((y-356)/36)**2)
    if name=='pad':
        d=x-134-.041*(y-330)
        teeth=pattern(y+.18*d-355,11,1.75)*ss(24,16,d)*slab(y,350,644)
        height-=1.1*teeth+.44*band(d-31,1.1);tone*=1-.48*teeth;occ*=1-.20*teeth
        mark(158,660,12,22)
    if name=='grip':
        d=rim([(851,585),(858,577),(869,574),(919,574),(924,578),(922,593),(886,678),(857,767),(850,775),(844,776),(788,776),(782,772),(782,764)],.78,.52,.085)
        u=x*.9511+y*.309;v=-x*.309+y*.9511
        check=np.minimum(np.abs((u/6.7)%1-.5),np.abs((v/6.7)%1-.5))*2
        q=raised(d-2)*face;g=ss(.14,.86,check)
        height+=1.2*q*g;tone*=1+.82*q*g;occ*=1-.48*(1-g)*q
        nick(834,581,-76,206,.92);mark(757,798,27,17)
    if name=='heel':mark(757,798,20,12)
    if name=='casing':
        rim([(766,405),(1139,405),(1115,436),(765,436),(750,420)],1.63,.53,.012)
        rim([(809,475),(820,461),(1036,461),(1013,493),(824,493)],1.12,.34,.023)
        q=line([(682,390),(682,478),(768,478),(809,510),(1180,510),(1236,461),(1352,461)],1.75)
        q+=line([(1513,369),(1513,478),(1488,499)],2.3)
        tone*=1-.52*q;height-=.74*q;occ*=1-.34*q
        q=line([(675,485),(758,485),(806,523),(1171,523)],1.25)
        height+=.54*q;tone+=.09*q
        for p_ in [(1063,490,24,-8),(1080,490,12,-7),(722,407,10,14),(858,389,60,3)]:nick(*p_)
        for px,py in [(692,475),(742,491),(822,524),(1130,517),(1217,378),(1512,401),(1118,436)]:mark(px,py,33,10)
    if name.startswith('face'):
        q=line([(1156,428),(1177,396),(1422,396)],1.25);height+=.56*q;rough-=.044*q
    if name=='lid':
        rim([(915,327),(1329,327),(1358,351),(885,351)],1.2,.51,.034)
        q=line([(708,364),(1491,364)],1.35);height+=q*.51;tone+=q*.07
        mark(730,364,31,7)
    if name=='ridge':
        nick(931,298,48,-4);mark(880,282,37,8)
    if name=='carry':
        stripe=slab(x,1220,1453)*pattern(x-1225,14.8,2.63)
        tone*=1-.65*stripe;rough+=.09*stripe;height-=.4*stripe
    if name in ('upper','lower'):
        mark(1963,328,48,13);mark(1981,487,28,8)
        q=line([(1500,332),(1959,332),(2018,351)],1.4) if name=='upper' else line([(1556,493),(2013,493)],2.9)
        height-=.84*q;tone*=1-.49*q
    if name=='flutes':
        q=pattern(x+(y-407)*.267-1609,33,6.7)
        height+=.62*q;tone*=1.7+.79*q
    if name.startswith('fold'):
        v=y-533+.070*(x-1665)
        q=ss(12,2,abs(v))*slab(x,1704,2072)*face
        height-=2.55*q;occ*=1-.48*q;tone*=1-.34*q
        nick(1716,512,279,-19)
    if name.startswith('shoe'):nick(1639,538,12,-17);nick(1651,521,58,-7)
    if name=='tip':
        for y0 in (360,377,394):
            d=field(x,y,[(2440,y0),(2533,y0),(2522,y0+11),(2429,y0+11)])
            q=raised(d,1.86)*face
            height-=q*2.15;tone*=1-.73*q;occ*=1-.64*q;rough+=.18*q
        h=band(x-2550,1.1);height-=.48*h;tone*=1-.3*h
        mark(2554,355,30,11);mark(2555,417,33,16)
    if name.startswith('clasp'):mark(1353,606,15,9)
    if name.startswith(('boss','lidStud','socketUpper','socketLower','postPin','archPin','hinge','bagFront','bagRear','cuffPin','rearPin')):
        # Faint concentric burnish under the domed heads
        c=(t.max()+t.min())*.5;q=ss(.15,.43,abs(t-c));rough-=.024*q
    if material in ('web','canvas'):
        # The fabric base is the local VTD swatch. Fold ridges and stitch paths
        # are v2 details in object space and survive a change of weave scale.
        def seam(points,th=.95):
            nonlocal height,tone,occ
            a=line(points,th,True);b=line(points,1.95)
            height+=1.02*a-.47*b;tone*=1+.78*a-.26*b;occ*=1-.19*b
        if name=='case':
            creases=[(1217,781,86,8,36),(1265,810,93,13,35),(1202,684,44,9,-14),(1537,655,98,12,-27),(1550,756,106,13,-33),(1555,775,41,9,-13),(1348,657,85,11,30),(1426,609,129,10,5),(1332,762,116,9,-52),(1225,629,50,11,12),(1480,828,59,15,-42),(1298,785,56,7,69)]
            for cx,cy,w,h,ang in creases:
                a=np.deg2rad(ang);u=(x-cx)*np.cos(a)+(y-cy)*np.sin(a);v=(y-cy)*np.cos(a)-(x-cx)*np.sin(a)
                q=np.exp(-2*(u/w)**2)*face;fold=q*np.exp(-2*(v/h)**2)
                height+=q*1.6*np.exp(-1.35*((v-h)/h)**2)-2.15*fold
                occ*=1-.14*fold;rough+=.065*fold;tone*=1-.08*fold
            cord=[(1194,567),(1196,648),(1195,702),(1199,809),(1204,822),(1212,828),(1226,831),(1472,835),(1572,832),(1584,827),(1591,818),(1594,802),(1589,551)]
            q=line(cord,3.85);height+=1.75*q;tone*=1-.34*q
            a=stroke(x+1.5,y+1.7,cord,1.4)*face;tone+=a*.47
            seam([(1208,563),(1209,697),(1211,809),(1218,817),(1234,820),(1426,824),(1568,820),(1578,815),(1582,800),(1578,567)])
            edge=ss(41,4,np.minimum.reduce([x-1182,1610-x,847-y]))
            tone*=1-.28*edge;rough+=edge*.023
        if name=='flap':
            seam([(1182,494),(1184,553),(1212,572),(1370,577),(1499,575),(1583,566),(1600,552),(1596,494)])
            a=line([(1180,505),(1179,555),(1207,577),(1371,581),(1508,579),(1587,571),(1603,553)],1.72)
            height+=.94*a;tone+=.12*a
            height+=.76*line([(1182,494),(1209,489),(1353,489),(1594,488)],3.3)
        if name=='belt':
            seam([(1183,680),(1308,685),(1450,681),(1609,675)])
            seam([(1185,720),(1366,724),(1607,719)])
        if name=='fastening':
            seam([(1359,484),(1362,756),(1377,768),(1407,771),(1420,759),(1426,592),(1422,485),(1359,484)],1.12)
            seam([(1360,497),(1425,561),(1362,561),(1422,497),(1360,497)],1.14)
        u=np.where(abs(n[:,1])>abs(n[:,0]),x,t);v=np.where(abs(n[:,2])>.7,t,y)
        if material=='web':
            if name=='belt':u,v=v,u
            a=pattern(v,5.46,.86);b=pattern(u,3.8,.66)
            height+=.52*a-.235*b;tone*=1+.24*a-.084*b;rough-=.045*a
        else:
            warp=np.sin(1.42*(u+.10*v))*np.sin(1.42*(v-.10*u))
            height+=.284*warp;tone*=1+.255*warp
    key='ochre' if material in ('canvas','web') else 'rubber' if material in ('rubber','polymer') else 'steel'
    scale=1024/(22*(55 if key=='ochre' else 100))
    U=(np.where(abs(n[:,1])>abs(n[:,0]),x,t)*scale).astype('i4')%1024
    V=(np.where(abs(n[:,2])>.7,t,y)*scale).astype('i4')%1024
    tone+=dock[key,'basecolor'][V,U]*(.061 if key=='ochre' else .023)
    rough+=dock[key,'roughness'][V,U]*.018
    if material in ('steel','parker','alu'):
        brushed=np.sin(2.2*(y+.032*x))*.49+grain*.51
        rough+=.026*brushed;height+=.052*brushed
    elif material in ('rubber','polymer'):height+=grain*.126
    height-=.5*scratch
    return height,tone,rough,occ,scratch,heat

def compose():
    size=2048
    print('Reading shared charts',flush=True)
    s=sheet.read(str(W),size)
    charts=s['j']['charts']
    valid=s['id']>=0
    edge=sheet.edges(s,size,16,24,.065)
    edge[~valid]=0
    edge=blur(edge,.52)
    dock=layers()
    for a in dock.values():
        a-=a.mean();a/=max(.5,a.std())
    rng=np.random.default_rng(20261227)
    directory=W/os.environ.get('ATLAS','textures');directory.mkdir(exist_ok=True)
    maps={k:np.zeros((size,size,3),'u1') for k in ('BaseColor','Normal','ORM','Mask','Zones')}
    ao=np.load(W/'bake/contact.npy')
    ao=blur(ao,.92)/np.maximum(.001,blur(valid.astype('f4'),.92))
    print('Baked contact percentiles',np.percentile(ao[valid],[5,25,50,95]),flush=True)
    assert ao[valid].max()>.6
    H=np.zeros_like(edge);conv=lambda v:(np.clip(v,0,1)*255+.5).astype('u1')
    factors=np.zeros_like(H);ao=np.clip(ao,.04,1.)
    # Process one named part at a time, keeping RAM bounded.
    for j,(key,c) in enumerate(charts.items()):
        I=np.where(s['id']==j)
        if not len(I[0]):continue
        material=c['mat'];name=key.split('/')[0]
        if j%50==0:print(j,key,flush=True)
        p=s['pos'][I];n=s['nor'][I]
        color,r,m,under,rw,mw,amount=MATS[material]
        cloth=material in ('canvas','web');soft=cloth or material in ('rubber','polymer')
        scale=c['place'][3]*size/s['j']['G']
        factors[I]=scale/22
        h,tone,gloss,occ,scratch,heat=paint(name,material,p,n,dock,rng)
        small=noise(p,.29,5);mid=noise(p,1.35,7);large=noise(p,5.,9);fine=rng.normal(size=len(p)).astype('f4')
        b=ao[I]*occ
        wear=ss(.52,.92,edge[I]*1.3+.24*small+.22*mid+.14*large-.14)*ss(.11,.46,b)
        wear=np.maximum(wear,.74*scratch)
        marks=ss(.62,1.67,small+.48*fine)*heat
        wear=np.maximum(wear,marks)
        if cloth:wear*=.32
        if key.startswith(('vents/','flutes/','liner/','endcap/')):wear*=0.
        exposed=wear*amount
        dirt=ss(.8,.19,b)*np.clip(.47+.17*mid+.12*small,.05,.95)
        t=tone*(1+.07*large+.033*mid+.024*small+.036*fine)
        col=np.array(color)*t[:,None]
        col=col*(1-exposed[:,None])+np.array(under)*exposed[:,None]
        col=col*(1-.41*dirt[:,None])+np.array([.032,.024,.016])*.41*dirt[:,None]
        rough=r+gloss+.033*large+.03*mid+.017*fine
        rough=rough*(1-exposed)+rw*exposed
        metal=(m*(1-exposed)+mw*exposed)*(1-.32*dirt)
        rough+=(.88-rough)*dirt*.45
        H[I]=1.06*h-.25*marks-.18*wear
        maps['ORM'][I]=conv(np.stack([b,rough,metal],1))
        maps['BaseColor'][I]=conv(np.where(col<.0031308,12.92*col,1.055*np.maximum(col,0)**(1/2.4)-.055))
        maps['Mask'][I]=conv(np.stack([wear,dirt,np.zeros_like(dirt)],1))
        maps['Zones'][I]=ZONES['metal' if material=='steel' else c['zone']]
    # Tangent relief in chart orientation, gradients are isolated across UV seams.
    H=blur(bleed(H,valid),.424)
    g=np.stack(np.gradient(H)[::-1],-1)*factors[...,None]
    N=np.concatenate([-g,np.ones_like(H)[...,None]],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
    maps['Normal']=conv(.5+.5*N);print('Angular relief deg',np.percentile(np.degrees(np.arccos(N[...,2][valid])),[25,50,90,95]))
    # Where a lower level covers an actual opening, use dark backing in the empty UV island.
    holes=np.zeros((size,size),'u1')
    for j,key in enumerate(charts):
        if key.split('/')[0] not in ('lower','upper','post','rear','clasp-1','clasp1'):continue
        if not key.endswith(('/a','/b')):continue
        contours,tree=cv2.findContours((s['id']==j).astype('u1'),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
        for i,q in enumerate(contours):
            if tree[0,i,3]>=0 and cv2.contourArea(q)>8:cv2.drawContours(holes,contours,i,1,-1)
    holes=(holes>0)&~valid
    maps['BaseColor'][holes]=[18,18,19];maps['Normal'][holes]=[128,128,255];maps['ORM'][holes]=[68,210,0]
    for k,data in maps.items():
        a=bleed(data,valid if k in ('Zones','Mask') else valid|holes)
        if k=='Normal':
            dx=a.copy();dx[...,1]=255-dx[...,1]
            assert cv2.imwrite(str(directory/'T_G200_NormalDX.png'),dx[::-1,:,::-1])
        assert cv2.imwrite(str(directory/f'T_G200_{k}.png'),a[::-1,:,::-1])
    print('Worn',np.mean(maps['Mask'][valid,0]>76),'actual coverage',valid.mean())
if __name__=='__main__':compose()

