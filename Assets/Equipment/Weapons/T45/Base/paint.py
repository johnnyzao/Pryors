"""T-45 atlas. All marks are in object space. No light, labels or artwork projected from the concept."""
import numpy as np
import cv2
from frame import X,Z
from layers import layers
MATS={
 'walnut':((.137,.047,.016),.46,0.,(.248,.119,.047),.57,0.,.49),
 'heel':((.054,.051,.052),.49,.72,(.258,.249,.231),.32,1.,.51),
 'case':((.060,.064,.076),.432,.78,(.33,.32,.30),.31,1.,.59),
 'lower':((.040,.041,.048),.47,.66,(.30,.29,.26),.34,1.,.47),
 'oxide':((.083,.087,.096),.39,.94,(.35,.34,.31),.29,1.,.51),
 'drum':((.059,.063,.074),.437,.82,(.36,.34,.31),.32,1.,.63),
 'steel':((.122,.125,.132),.355,1.,(.39,.39,.39),.28,1.,.6)
}
SKIN=dict(part='case',left=(X(995),Z(261),3.7),right=(X(1087.5),Z(261),3.7),
          metal=True,bands=[(-19,2.1,'rust'),(-16.8,.66,'cream'),(18,1.9,'rust'),
                            (20,.64,'cream'),(35,1.5,'rust'),(36.75,.65,'cream')])

def outline(x,y,p):
    mask=np.zeros((900,2400),'u1')
    cv2.fillPoly(mask,[np.int32(p)],1)
    dist=cv2.distanceTransform(mask,cv2.DIST_L2,5)-cv2.distanceTransform(1-mask,cv2.DIST_L2,5)
    return cv2.remap(dist,x[:,None].astype('f4'),y[:,None].astype('f4'),cv2.INTER_LINEAR).ravel() if len(x)<32000 else dist[np.int32(np.clip(y+.5,0,899)),np.int32(np.clip(x+.5,0,2399))]

def trail(x,y,points,width):
    result=np.zeros_like(x)
    for (a,b),(u,v) in zip(points,points[1:]):
        dx=u-a
        dy=v-b
        t=np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
        d=((x-a-t*dx)**2+(y-b-t*dy)**2)
        w=width*(.52+.48*np.sin(np.pi*t))
        result=np.maximum(result,np.exp(-d/np.maximum(w*w,.25)))
    return result

def paint(c):
    noise,ss=c['noise'],c['ss']
    ids=c['id']
    H=np.zeros_like(ids,'f4')
    ao=np.ones_like(H)
    gloss=np.zeros_like(H)
    grain=np.full_like(H,.24)
    tint=np.ones_like(c['P'])
    wear=np.full_like(H,.85)
    c['hd'].fill(.12)
    c['hdr'].fill(.09)
    relief=np.full_like(H,.42)
    # Work in the three-dimensional part, not along its packed orientation.
    for name in sorted(set(n.split('/')[0] for n in c['name'])):
        q=np.isin(ids,[i for i,n in enumerate(c['name']) if n.startswith(name+'/')])
        P=c['P'][q]
        N=c['N'][q]
        x,y,z=P.T
        u,v=x*25+994,480-z*25
        side=ss(.53,.87,abs(N[:,1]))
        left=ss(-.2,-.8,y)
        h=np.zeros_like(u)
        shade=np.ones_like(u)
        colour=np.ones((len(u),3),'f4')
        gloss_local=np.zeros_like(u)
        w=np.zeros_like(u)
        def scratch(points,size=1.1):
            return trail(u,v,points,size)
        def fade(f):
            colour[:]*=np.asarray(f)[:,None]
        if name in ('stock','fore','grip'):
            c['hd'][q]=0
            c['hdr'][q]=0
            grain[q]=.28
            wear[q]=.30
            relief[q]=0
            if name=='stock':
                s=x
                t=z-.235*x+.0018*x*x
                seed=1
            elif name=='fore':
                s=z
                t=x-.10*z+.14*np.sin(z*.73)
                seed=11
            else:
                s=z
                t=x-.43*z+.22*np.sin(.6*z+.9)
                seed=21
            vec=np.stack((.077*s,.71*y,t),axis=1).astype('f4')
            a=noise(vec,1.42,seed)
            b=noise(vec,.42,seed+1)
            fine=noise(vec,.112,seed+2)
            distortion=.128*a+.032*b
            axis=t+distortion
            rings=np.hypot(axis+1.6,.083*s+.8)+.12*y
            ribbon=np.sin(9*rings+.4*b)
            vein=ss(.30,.97,ribbon)
            early=ss(.6,.99,np.sin(25*axis+1.9*rings+.25*fine))
            pore=ss(.83,1.9,noise(vec*np.array([3.4,1,1],'f4'),.118,seed+3))
            val=.23*a+.13*b+.14*fine-.37*vein-.19*early-.26*pore+.165
            if name=='stock':
                val+=.14*np.cos((v+.3*u-466)*.031)
                val-=.26*ss(220,145,u)
                val-=.10*ss(610,678,u)
                w+=scratch([(180,682),(190,678),(204,671)],1.6)+scratch([(184,688),(195,682)],.8)
                w+=scratch([(199,680),(209,673)],1.2)
            if name=='fore':
                val-=.57*ss(399,348,v)
                val-=.18*ss(595,625,v)
                mark=scratch([(1772,357),(1779,378),(1796,408)],2.2)+scratch([(1819,522),(1815,555),(1804,590)],1.9)
                val+=.22*mark
                gloss_local-=.14*mark
            if name=='grip':
                val-=.26
                d=outline(u,v,[(957,452),(965,440),(977,434),(997,429),(1049,423),(1057,424),
                               (1060,429),(1058,436),(1054,443),(1030,475),(1011,507),(996,541),
                               (985,580),(979,608),(975,619),(969,624),(961,625),(905,615),(897,610),
                               (896,604),(900,594),(923,546),(943,499)])
                inside=ss(1,4,d)*side
                cut=np.exp(-((d+.7)/1.62)**2)*side
                roll=np.exp(-((d+3.1)/1.6)**2)*side
                lattice=lambda f: 1-abs((f%1)*2-1)
                # The diamonds rake forward on the carved panel.
                m=u+.26*(v-533)
                taper=np.minimum(lattice((m+.86*v)/12.6),lattice((m-.86*v)/12.6))
                tooth=ss(.02,.94,taper)
                val+=inside*(-.54+.52*tooth)-.69*cut+.31*roll
                h+=inside*(.049*tooth-.024)-.024*cut+.006*roll
                shade*=(1-.31*cut)*(1-inside*.32*(1-tooth))
                gloss_local+=inside*(.09-.13*tooth)
                w+=.62*scratch([(895,625),(912,631),(926,633)],1.6)+.37*scratch([(907,628),(918,630)],1.2)
            colour*=np.exp(np.clip(val,-1.47,.82))[:,None]
            colour[:,1]*=np.clip(1+.066*a-.036*vein,.81,1.14)
            colour[:,2]*=np.clip(1+.085*b,.82,1.18)
            gloss_local+=.045*fine+.085*pore+.023*vein-.036*side
            h-=.012*pore+.0056*early+.0043*vein-.0041*fine
        else:
            if name=='drum':
                r=np.hypot(u-1477,v-540)
                ring=lambda rr,t: np.exp(-((r-rr)/t)**2)*side
                groove=ring(194,2.4)+ring(107,2.3)+ring(51,1.9)+ring(168,1.5)
                rim=ring(201,1.45)+ring(176,2.2)+ring(102,1.15)+ring(46,1.4)+ring(39,1)
                n=noise(P,.65,6)
                h+=.008*rim-.014*groove
                shade*=1-.37*groove
                fade(1-.39*groove+.17*rim+.115*ss(103,99,r))
                gloss_local+=.054*groove-.085*rim
                w+=rim*ss(-.35,1.45,n)*.65
                w+=scratch([(1495,729),(1506,726),(1518,725)],1.35)+scratch([(1521,724),(1534,720)],1.6)
                w+=scratch([(1590,706),(1603,698)])+scratch([(1315,651),(1325,665)])
                w+=.53*scratch([(1391,634),(1395,642),(1406,653)])+.36*scratch([(1395,645),(1399,651)],.9)
                w+=.35*scratch([(1619,446),(1627,463)])
                wear[q]=.67
            if name=='case':
                d=outline(u,v,[(834,295),(847,262),(851,256),(859,254),(1285,254),(1302,256),
                               (1316,264),(1354,300),(1355,303),(1352,305),(1345,306),(840,306),(834,304),(832,301)])
                field=ss(-2,4,d)*side
                seam=np.exp(-((d+.5)/1.64)**2)*side
                rim=np.exp(-((d+3)/1.6)**2)*side
                end=outline(u,v,[(1422,251),(1566,251),(1585,267),(1585,314),(1470,314)])
                joint=np.exp(-((end+.5)/1.38)**2)*side
                ridge=np.exp(-((v-327)/2.1)**2)*side
                pinshade=sum(np.exp(-((np.hypot(u-p,v-b)-r)/1.45)**2) for p,b,r in [(816,264,10),(816,301,10),(1399,279,9),(1555,283,13)])
                cut=seam+.72*joint+.76*ridge+pinshade
                h+=-.067*field-.024*cut+.023*ss(-1,3,end)*side+.009*rim
                fade(1-.26*field-.38*cut+.073*rim)
                shade*=1-.36*cut
                gloss_local+=.055*field+.032*cut-.04*rim
                w+=.44*rim*ss(-.1,1.5,noise(P,.68,8))
                for line in ([(883,272),(900,275),(921,282)],[(1061,293),(1080,294),(1116,285)],
                             [(1233,278),(1265,277),(1272,275)],[(1370,315),(1377,316)],
                             [(1402,306),(1412,305)],[(1234,326),(1244,328)]):
                    w+=.67*scratch(line,.87)*left
            if name=='base':
                mark=side*scratch([(879,355),(1121,355),(1145,376),(885,376)],2.2)
                h-=.035*mark
                fade(1-.35*mark)
                shade*=1-.39*mark
            if name=='shoe':
                w+=scratch([(157,675),(167,676)])+scratch([(162,682),(171,681)])+scratch([(155,687),(166,690)])
            if name=='ribs':
                b=(u-1628)%13
                low=ss(8,9,b)*ss(13,12,b)
                dark=np.where(u>1937,.62,low)
                fade(1-.45*dark)
                gloss_local+=.08*dark
                shade*=1-.29*dark
                wear[q]=.46
            if name=='bell':
                blind=(1-ss(18.9,22.4,np.hypot(v-287.5,y*25)))*ss(2277,2268,u)
                c['dark'][q]=blind
                fade(1-.81*blind)
                h-=.014*np.exp(-((u-2264)/1.7)**2)
                w+=scratch([(2257,302),(2265,304)])+scratch([(2260,290),(2263,290)])
            if name.startswith('pin'):
                wear[q]=.57
            # Keep large steel planes quiet. Only the raised lands and local rubs have
            # appreciable relief. No axial or angular noise in the normal channel.
            cast=name in ('case','base','bridge','rail','drum','cap','shoulder','shoe')
            grain[q]=.44 if cast else .13
            detail=ss(.36,1.26,noise(P,.52,36))
            rubbed=ss(.1,.8,w)+.23*detail
            defect=ss(.94,1.9,noise(P,.071,37))*detail
            h-=(.0032 if cast else .0012)*defect
            gloss_local+=.027*defect-.025*rubbed
            fade(1+.13*defect+.03*rubbed)
            if name in ('case','base','bridge','rail'):
                fade(.90+.012*noise(P,.13,38))
            if name=='drum':
                gloss_local+=.009*np.sin(r*2.7)*side
            if name in ('stem','bell','ribs'):
                gloss_local+=.008*noise(P,.09,39)
                h+=.00045*noise(P,.072,43)*rubbed
        layers(name,P,N,u,v,h,shade,colour,gloss_local,w,noise,ss)
        w=np.clip(w,0,1)
        c['line'][q]=w
        fade(1+.48*w)
        tint[q]=colour
        H[q]=h-.0046*w
        ao[q]=shade
        gloss[q]=gloss_local-.097*w
    c.update(tint=tint,grain=grain,wear=wear,gloss=gloss,fine=.67)
    return H,relief,ao

