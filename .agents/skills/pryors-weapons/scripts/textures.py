"""Makes the final sheets from the bake. python textures.py <weapon folder> <module with paint()> [final size]
BaseColor (sRGB), Normal (OpenGL) and NormalDX, ORM (R corner shade, G roughness, B metal), Zones (one flat colour per skin zone), Mask (R edge wear, G dirt).
Nothing directional goes into the colour: corner shade lives only in ORM.R."""
import numpy as np,cv2,sys,os,importlib,time
from scipy.ndimage import map_coordinates,gaussian_filter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import sheet
MATS=dict(        # linear colour, roughness, metal | under the worn edge: colour, roughness, metal, amount
    alu    =((.030,.031,.034),.50,0.,(.46,.46,.47),.36,1.,.75),
    steel  =((.150,.150,.156),.36,1.,(.50,.50,.51),.27,1.,.80),
    polymer=((.0165,.0168,.018),.66,0.,(.040,.040,.042),.54,0.,.55),
    rubber =((.0105,.0105,.011),.86,0.,(.022,.022,.022),.78,0.,.35))
ZONES=dict(body=(255,0,0),handguard=(0,255,0),stock=(0,0,255),grip=(255,255,0),mag=(255,0,255),metal=(0,255,255),suppressor=(255,255,255))
rng=np.random.default_rng(7);VOL=gaussian_filter(rng.standard_normal((64,64,64)).astype('f4'),1.1,mode='wrap');VOL/=VOL.std()
def noise(p,size,seed=0):
    """soft 3D noise with blobs of 'size' cm, about -2..2: it has no seams because it lives in the weapon, not on the sheet"""
    q=(p/size*3+seed*17.3);return map_coordinates(VOL,np.moveaxis(q,-1,0),order=1,mode='grid-wrap')
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def blur(a,s):return cv2.GaussianBlur(a.astype('f4'),(0,0),s)
def mblur(a,m,s):return blur(a*(m if a.ndim==2 else m[...,None]),s)/np.maximum(blur(m,s),1e-3)[...,None][...,0 if a.ndim==2 else slice(None)]
def bleed(a,m,n=8):
    """fills the empty sheet with the nearest painted pixel"""
    _,l=cv2.distanceTransformWithLabels((~m).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);src=np.zeros(l.max()+1,'i8');idx=np.where(m.ravel())[0];src[l.ravel()[idx]]=idx
    return a.reshape(-1,*a.shape[2:])[src[l]].reshape(a.shape)
def main(W,mod,out=2048):
    w=importlib.import_module(mod);MATS.update(getattr(w,'MATS',{}))   # a weapon can change a material or add its own, such as wood
    X=lambda *a:np.array(a+(.5*a[0],)*(len(MATS)-4),'f4')              # one number per material; the added ones take half of the aluminium
    t0=time.time();B=lambda n:np.load(f'{W}/bake/{n}.npy').astype('f4');hit=np.load(W+'/bake/hit.npy');S=hit.shape[0];s=sheet.read(W,S);m=s['id']>=0;ch=list(s['j']['charts'].values())
    px=max(c['place'][3] for c in ch)*S/s['j']['G']          # pixels per cm
    mat=np.array([list(MATS).index(c['mat']) for c in ch]+[0])[s['id']];zone=np.array([list(ZONES).index(c['zone']) for c in ch]+[0])[s['id']]
    P=s['pos'];print('sheet read',round(time.time()-t0),'s',f'{px:.1f} px/cm at bake size')
    # relief: real detail stays, the soft waves of the generated model go
    n=B('normal')*2-1;ok=(hit==1)&m&(n[...,2]>.35);n[~ok]=(0,0,1);n=np.stack([cv2.medianBlur(n[...,i],5) for i in range(3)],-1);n[~ok]=(0,0,1)
    xy=-n[...,:2]/np.maximum(n[...,2:],.35);xy=mblur(xy,m.astype('f4'),1.2);a=np.degrees(np.arctan(np.linalg.norm(xy,axis=-1)));gate=ss(5,13,mblur(cv2.dilate(a.astype('f4'),np.ones((5,5))),m.astype('f4'),2));g=xy*gate[...,None]
    d=B('data');ao=B('ao')[...,0];ao=np.where(hit>0,ao,.55);ao=mblur(ao,m.astype('f4'),2);point=np.where(hit==1,d[...,2],.5)
    c_=dict(wear=1.,dark=np.zeros((S,S),'f4'),hd=np.ones((S,S),'f4'),hdr=np.ones((S,S),'f4'),line=np.zeros((S,S),'f4'),raw=xy,P=P,N=s['nor'],id=s['id'],name=s['names'],mat=mat,zone=zone,px=px,noise=noise,ss=ss,mats=list(MATS),zones=list(ZONES),ao=ao,S=S,rng=rng,g=g,paint=cv2.resize(np.load(W+'/bake/colour.npy').astype('f4').mean(-1),(S,S)));H,ghd,AO2=w.paint(c_)
    near=blur(sheet.edges(s,S,px,20,.05),.09*px);g=g*(ghd*(1-ss(.06,.25,near)))[...,None];gy,gx=np.gradient(H*px);g=g+np.where(m[...,None],np.stack([gx,gy],-1),0);ao=np.clip(ao,0,1)*AO2
    # what the HD had painted: chips, scratches, stains. Only the fine part: the painted light is broad and stays out
    L=c_['paint'];have=(L>1e-4)&m;inn=cv2.erode(have.astype('u1'),np.ones((3,3)),iterations=max(1,int(.035*px)));lg=np.log(L+.004);v=have.astype('f4')
    det=lg-mblur(lg,v,.32*px);broad=mblur(lg,v,.32*px)-mblur(lg,v,1.6*px);hw=blur(inn.astype('f4'),.03*px)*inn*np.clip(c_['hd'],0,1);det=np.clip(det,-1.2,1.6)*hw;broad=np.clip(broad,-.8,.8)*hw
    chip=ss(.30,.85,det);scr=ss(.13,.42,det)
    fg=xy-mblur(xy,v*(hit==1),.22*px);fg=np.clip(fg,-.7,.7)*(hw*(1-ss(.10,.40,near)))[...,None];g=g+(fg*np.where(ghd>.5,.3,1)[...,None])*X(.75,.12,.6,.5)[mat][...,None]*c_['hdr'][...,None];gy,gx=np.gradient(-.010*px*blur(chip,.012*px));g=g+np.stack([gx,gy],-1)*m[...,None]
    # wear on the real outer edges, broken by noise; dirt where hands and cloth do not reach
    n1,n2,n3=noise(P,.35)*.7+noise(P,.9,7)*.6,noise(P,1.6,1),noise(P,6,2);line=sheet.edges(s,S,px);line[~m]=0;line=np.maximum(line*c_['wear'],c_['line'])
    core=blur(line,.012*px);halo=blur(line,.05*px);edge=np.maximum(core,ss(.52,.62,mblur(np.where(m,point,.5),m.astype('f4'),1.5))*(hit==1)*.6)
    wear=ss(.42,.72,edge+.17*n1+.13*n2+.07*n3-.25)+.9*ss(.62,.85,halo*1.3+.16*n1+.16*n2);wear=np.clip(wear,0,1)*ss(.15,.5,ao)
    wear=np.maximum(wear,(.60*chip+.10*scr)*X(1,.45,.8,.8)[mat]*ss(.1,.4,ao))
    dirt=ss(.75,.25,ao)*(.65+.35*np.clip(n1,-1,1));sm=noise(P,2.6,4);fine=cv2.GaussianBlur(rng.standard_normal((S,S)).astype('f4'),(0,0),S/2048*.8);fine/=fine.std();fine=fine*c_.get('fine',1.)   # 'fine': optional strength of the grain, lower on big bright plates
    dirt=dirt*(1-c_['dark']);wear*=1-c_['dark']
    A=lambda i:np.array([v[i] for v in MATS.values()],'f4')[mat];wm=wear*A(6)
    col=A(0)*(1+.07*np.clip(n3,-2,2)+.05*np.clip(sm,-2,2)+.035*fine)[...,None];rough=A(1)+.045*sm+.03*n3+.018*fine-.07*np.clip(det,-1,1)-.07*broad;col=col*np.exp(.40*np.clip(det,-1,1)+.30*broad)[...,None]
    if 'tint' in c_:col=col*c_['tint']        # optional colour drawn by the weapon, such as the grain of wood (S,S,3)
    if 'gloss' in c_:rough=rough+c_['gloss']      # c['grain'] (S,S) scales the fine casting grain of the relief: near 0 on brushed or polished steel
    col=col*(1-wm[...,None])+A(3)*(1+.08*n1[...,None])*wm[...,None];rough=rough*(1-wm)+A(4)*wm;metal=A(2)*(1-wm)+A(5)*wm
    col=col*(1-.45*dirt[...,None])+np.array((.030,.027,.022),'f4')*.45*dirt[...,None];rough=rough+(.82-rough)*dirt*.6;metal=metal*(1-dirt*.5)
    g=g+np.stack(np.gradient(fine*X(.0020,.0010,.0028,.0030)[mat]*px*2048/S*c_.get('grain',1.))[::-1],-1)*m[...,None]
    N=np.concatenate([-g,np.ones((S,S,1),'f4')],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
    # holes: the lighter levels cover them, so they are painted as a dark opening
    col*=(1-.55*c_['dark'])[...,None]
    hole=np.zeros((S,S),bool);step=4;ids=s['id'][::step,::step]
    for i in range(len(ch)):
        q=(ids==i).astype('u1');x,y,ww,hh=cv2.boundingRect(q)
        if not ww:continue
        c,h=cv2.findContours(q[y:y+hh,x:x+ww],cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
        for k in range(len(c)):
            if h[0][k][3]>=0 and cv2.contourArea(c[k])>6:z=np.zeros((hh,ww),'u1');cv2.drawContours(z,c,k,1,-1);Z=cv2.resize(z,None,fx=step,fy=step,interpolation=cv2.INTER_NEAREST)[:S-y*step,:S-x*step];hole[y*step:y*step+Z.shape[0],x*step:x*step+Z.shape[1]]|=Z>0
    hole&=~m
    def down(a,mm):
        k=S//out;a=bleed(a,mm).reshape(out,k,out,k,-1).mean((1,3));return a[...,0] if a.shape[-1]==1 else a
    full=m|hole
    for a,v in((col,.004),(rough,.95),(metal,0.),(ao,.06)):a[hole]=v
    N[hole]=(0,0,1);col,rough,metal,ao=[down(a,full) for a in(col,rough,metal,ao)];N=down(N,full);N/=np.linalg.norm(N,axis=-1,keepdims=True)
    zone=np.where(mat==list(MATS).index('steel'),list(ZONES).index('metal'),zone)   # sights, levers, pins and screws are bare metal wherever they sit
    zc=np.array(list(ZONES.values()),'u1')[zone];zc[~m]=0;z=bleed(zc,m|False)[::S//out,::S//out];wo,di=down(wear,m),down(dirt,m)
    u8=lambda a:(np.clip(a,0,1)*255+.5).astype('u1');srgb=np.where(col<.0031308,col*12.92,1.055*np.clip(col,1e-6,1)**(1/2.4)-.055)
    os.makedirs(W+'/textures',exist_ok=True);w3=lambda n,a:cv2.imwrite(f'{W}/textures/T_{os.path.basename(os.path.abspath(W))}_{n}.png',a[::-1,:,::-1])
    w3('BaseColor',u8(srgb));w3('Normal',u8(N*.5+.5));w3('NormalDX',u8(N*(1,-1,1)*.5+.5));w3('ORM',u8(np.stack([ao,rough,metal],-1)));w3('Zones',z);w3('Mask',u8(np.stack([wo,di,np.zeros_like(wo)],-1)))
    mm=m[::S//out,::S//out];ang=np.degrees(np.arccos(np.clip(N[...,2],-1,1)));print('relief over 3 deg on',f'{(ang[mm]>3).mean():.0%}','| metal between .05 and .95 on',f'{((metal[mm]>.05)&(metal[mm]<.95)).mean():.0%}','| roughness 5..95 %',np.percentile(rough[mm],[5,50,95]).round(2),'| worn',f'{(wo[mm]>.3).mean():.1%}',round(time.time()-t0),'s')
import warnings;warnings.filterwarnings('ignore')
if __name__=='__main__':sys.path.insert(0,os.path.abspath(sys.argv[1]));main(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 2048)
