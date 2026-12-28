"""Hand-authored relief and finish layers for the fictional R-38 exterior.
All masks are in artwork space. Reuse the archived mesh and its baked 2K atlas."""
from pathlib import Path
import cv2,numpy as np,sys,json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent
# Optional layer study. The frozen finished sheets are already in textures/.
# An explicit unlayered input is necessary to avoid applying the finish twice.
if __name__ != '__main__' or D.name != 'R38' or (D / 'READY.txt').exists() or 'Assets' in D.parts:
    raise SystemExit('Run only on a separate R38 working copy')
if len(sys.argv) != 3:
    raise SystemExit('Usage: python -B finish.py PROJECT_ROOT UNLAYERED_TEXTURES')
R=Path(sys.argv[1]).resolve()
source=Path(sys.argv[2]).resolve()
if source == (D/'textures').resolve():
    raise SystemExit('Choose separate unlayered inputs')
sys.path.insert(0,str(R/'.agents/skills/pryors-weapons/scripts'))
import sheet
from textures import ss,bleed,noise
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
manifest=json.loads((D/'SHA256.json').read_text())
for name in ['uv.json','levels.npz','box.json']:
    if sha(D/name)!=manifest[name]:raise ValueError(name)
if sha(source/'T_R38_BaseColor.png')==manifest['textures/T_R38_BaseColor.png']:
    raise SystemExit('The approved sheets already include these layers')
def read(k):return cv2.imread(str(source/f'T_R38_{k}.png'))[::-1,:,::-1].astype('f4')/255
def write(k,img):
    assert img.shape==(2048,2048,3) and np.isfinite(img).all()
    assert cv2.imwrite(str(D/f'textures/T_R38_{k}.png'),np.uint8(np.clip(img[::-1,:,::-1]*255+.5,0,255)))
def box(x,y,a,b,r):
    u=abs(x)-a+r;v=abs(y)-b+r
    return np.hypot(u.clip(0),v.clip(0))+np.minimum(np.maximum(u,v),0)-r
def ring(q,r,width=1.6):
    return ss(width+.75,max(0,width-.9),abs(q-r))
def inner(q,edge=1.45):return ss(edge,-edge,q)
def pull(a,x,y):
    # Sampling the cut paths at subtexel precision keeps both signs of their gradient.
    t=np.zeros(((len(x)+511)//512,512),'f4')
    z=t.copy();t.ravel()[:len(x)]=x;z.ravel()[:len(x)]=y
    return cv2.remap(a,t,z,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).ravel()[:len(x)]
def pathfield(u,v,start,*segments):
    p=[start]
    for seg in segments:
        ks=np.array([p[-1],*seg],float)
        t=np.linspace(0,1,39)[:,None,None]
        while ks.shape[-2]>1:ks=ks[...,:-1,:]*(1-t)+ks[...,1:,:]*t
        p.extend(ks[1:,0,:])
    a=np.zeros((1500,2600),'u1')
    cv2.fillPoly(a,[np.int32(np.rint(np.array(p)*2))],1)
    f=(cv2.distanceTransform(1-a,cv2.DIST_L2,5)-cv2.distanceTransform(a,cv2.DIST_L2,5))*.5
    return pull(f,2*u,2*v)
def stamp(u,v,y):
    font=ImageFont.truetype(str(R/'Assets/Equipment/Weapons/Icons2D/barlow-condensed-bold.ttf'),180)
    a=Image.new('L',(700,260));dr=ImageDraw.Draw(a)
    for i,c in enumerate('R-38'):dr.text((90+i*150,126),c,font=font,anchor='mm',fill=255)
    a=a.crop(a.getbbox()).resize((464,132),Image.Resampling.LANCZOS)
    f=np.pad(np.float32(a)/255,18)
    return pull(cv2.GaussianBlur(f,(0,0),2.1),(u-1381)*np.where(y<0,4.,-4.)+250.,(v-215)*4+84)
s=sheet.read(str(D),2048)
ids=s['id'];m=ids>=0
base=read('BaseColor');orm=read('ORM');mask=read('Mask');normal=read('Normal')*2-1
height=np.zeros_like(ids,'f4')
# The previous pass holds the original AO bake, bluing, fine grain and artwork abrasions.
for part in dict.fromkeys(j.split('/')[0] for j in s['names']):
    I=np.isin(ids,[i for i,j in enumerate(s['names']) if j.startswith(part+'/')])
    xyz=s['pos'][I];n=s['nor'][I];x,y,z=xyz.T;u=x*68+410;v=700-z*68
    side=ss(.36,.88,abs(n[:,1]))
    f=noise(xyz,.115,7);mid=noise(xyz,.46,2);broad=noise(xyz,1.58,4)
    patch=ss(-.88,.96,.49*f+.71*mid+.32*broad)
    grain=ss(-1.35,1.35,f)
    burn=.22+.78*patch
    old=base[I];c=old.copy()
    ao,rough,metal=orm[I].T.copy()
    worn,dirt,_=mask[I].T.copy()
    h=np.zeros_like(u)
    def finish(q,col,roughness,metallic=1.):
        q=q.clip(0,1)
        c[:]=c*(1-q[:,None])+(np.asarray(col,'f4')*(1+.035*f+.036*mid)[:,None])*q[:,None]
        rough[:]=rough*(1-q)+(roughness+.016*f+.019*mid)*q
        metal[:]=metal*(1-q)+metallic*q
    def polish(q,amount=.74):
        q=np.clip(q*amount,0,1)
        finish(q,(.615,.589,.555),.265)
        worn[:]=np.maximum(worn,q)
    def shadow(q):
        q=np.clip(q,0,.92)
        ao[:]*=1-q
        dirt[:]=np.maximum(dirt,q*.63)
    def joint(d,gate=1.,size=1.):
        # A stepped metal edge with a round return and a darkened inner cut.
        q=d/size
        seam=ring(q,0,1.85)*gate
        h[:]+=size*gate*(-2.34*ss(4.3,.28,abs(q))+.90*ss(4.1,.05,abs(q+5.0))-.43*inner(q,3))
        shadow(.71*seam+.10*ss(8.,0.,abs(q))*gate)
        rough[:]+=.145*seam
        polish((ring(q,-4.7,1.32)*.85+.45*ring(q,3.8,1.05))*gate*burn,.82)
    def head(X,Y,r,angle,gate=1,slot=True):
        a,b=u-X,v-Y
        rad=np.hypot(a,b);k=rad/r
        wall=ss(1.48,1.,k)*gate
        cut=ss(.27,.055,abs(k-1.08))*gate
        cap=ss(1.,.79,k)*gate
        h[:]+= -2.6*wall+4.4*cap+1.4*ss(.95,0,k)*gate+1.1*ring(rad,1.38*r)*gate
        finish(wall,(.165,.17,.188),.51)
        finish(cap,(.39,.38,.365),.298)
        shadow(.76*cut)
        polish(gate*(ring(rad,.87*r,1.5)*.8+ring(rad,1.39*r,1.3)*.65)*(.45+.55*patch))
        if slot:
            t=np.radians(angle)
            q=box(a*np.cos(t)-b*np.sin(t),a*np.sin(t)+b*np.cos(t),r*.92,2.4,.85)
            line=inner(q,.97)*gate
            h[:]-=3.0*line
            shadow(.83*line)
            rough[:]+=.34*line
            polish(ring(q,1.54,.99)*cap*.86)
        else:
            h[:]-=1.48*ss(4.7,1.3,rad)*gate
            shadow(.48*ss(3.2,1.1,rad)*gate)
    if part=='frame':
        # The curved side cheek follows the grip and then tapers into the steel sill.
        p=pathfield(u,v,(452,349),[(530,328),(568,318),(606,244)],
             [(641,174),(644,155),(674,152)],[(693,152),(698,170)],[(698,476)],
             [(698,513),(722,520)],[(922,520)],[(966,520),(970,544)],
             [(793,520),(695,552),(650,600)],[(623,575)],[(598,461),(538,402),(452,370)],[(443,360),(452,349)])
        seat=inner(p,2)*side
        finish(.61*seat,(.326,.337,.367),.336)
        h+=1.02*seat
        joint(p,side,1.1)
        # Recessed, swept thumb inset. The ring and ridges are distinct from the face.
        X=u-610;Y=v-354
        a=X*.978-Y*.209;b=Y*.978+X*.209
        d=box(a,b,72,37,29)
        q=box(a+1,b,64,28,21)
        inset=inner(d,2)*side
        h-=2.96*inset
        finish(inset,(.171,.177,.211),.485)
        joint(d,side)
        land=inner(q,3)*side
        h+=5.82*land+1.62*ss(0,-9,q)*side
        finish(land,(.244,.238,.246),.369)
        shadow(.72*ss(8,.8,abs(q-3))*inset)
        polish(ring(q,-2.5,1.45)*side*(.42+.58*patch))
        ribs=inner(box(a+22,b,33,20,7),2)*side
        crest=.5+.5*np.cos((a+b*.17+20)*np.pi/5.15)
        h+=ribs*(1.85*crest-.84)
        shadow(ribs*.58*(1-crest))
        polish(ss(.71,.99,crest)*ribs*(.56+.44*grain),.82)
        rr=np.hypot(a-33,b)
        joint(rr-16.5,side,.72)
        finish(ss(14.,11.,rr)*side,(.356,.36,.389),.289)
        h+=2.1*ss(15.,10.,rr)*side
        h-=1.4*ring(rr,5,1.7)*side
        shadow(.46*ring(rr,5,1.8)*side)
        head(663,214,16.3,-32,side)
        head(1097,529,15.2,35,side)
        head(1178,197,11.8,25,side,False)
        # A slim polished return around the cylinder window and grip joint.
        win=box(u-921.5,v-320,209.2,181.6,22)
        h+=1.12*side*ss(7,0,abs(win-2))
        polish(ring(win,2,1.75)*side*(.24+.60*patch))
        shadow(.22*side*ring(win,8,2))
        r=np.hypot(u-654,v-519)
        joint(r-30,side,.81)
        h-=1.28*ss(35,25,r)*side
        # The narrow front shoulder has a different finish from the flat plate.
        d=pathfield(u,v,(1138,118),[(1177,119),(1211,147)],[(1237,153)],[(1238,305)],
                [(1190,354),(1173,390),(1168,447)],[(1166,493),(1139,483)],[(1138,118)])
        finish(.63*inner(d)*side,(.278,.3,.342),.302)
        joint(d,side*ss(125,149,v)*ss(1230,1207,u),.84)
        # Raised grain at the shoulder, and interrupted polish along the upper edge.
        top=(v-125)
        strip=ss(675,735,u)*ss(1155,1110,u)*side
        polish(ring(top,0,1.55)*strip*(.34+.66*patch))
        h+=1.35*strip*ss(5,0,abs(top))
        c*=1.044
    elif part=='drum':
        a=np.arctan2(v-319,-68*y)-.076
        angle=(a+np.pi/6)%(np.pi/3)-np.pi/6
        tangent=angle*164
        extent=np.hypot(v-319,68*y)
        shell=ss(142,158,extent)*ss(737,750,u)
        # Scallop returns, each with a soft scooped start and a separate hand-burnished lip.
        left=np.minimum(u-871,0)/66
        cut=(np.hypot(left,tangent/33.3)-1)*33.3
        gate=ss(790,812,u)*ss(1097,1089,u)
        flute=inner(cut,4.2)*gate
        h-=2.15*flute
        h+=1.46*gate*ss(5.5,.4,abs(cut-1.6))
        rough+=.091*flute-.074*ring(cut,2.1,2.2)*gate
        shadow(.33*ring(cut,-3.,2.8)*gate)
        finish(flute*.53,(.252,.264,.316),.468)
        polish(ring(cut,2,1.98)*gate*(.19+.81*patch),.70)
        # Short inset beds sit between flutes on a circumferential wear trace.
        q=(a%(np.pi/3)-np.pi/6)*164
        pad=box(u-806,q+3,19.5,11.4,4.1)
        ramp=box(u-805,q+14,17,20,6)
        g=inner(pad,1.65);fade=ss(-35,-8,q)*inner(ramp,3)
        h-=4.36*g+1.87*fade
        shadow(.68*g+.17*fade)
        finish(g,(.195,.194,.218),.538)
        finish(fade*.38,(.43,.418,.412),.307)
        polish(ring(pad,1.7,1.5)*(.47+.53*patch))
        track=ring(u,791.+.34*mid,2.5)*ss(0,8,pad)
        polish(track*(.31+.69*patch),.57)
        h-=.46*track
        rear=ss(747,754,u)*ss(770,765,u)
        finish(rear*.65,(.39,.399,.428),.276)
        joint(u-767,shell,.94)
        h+=1.4*ring(u,750,3.8)*shell
        polish(ring(u,750,2.4)*shell*(.27+.73*patch))
        polish((ring(u,1090,2.9)+.53*ring(u,1084,1.15))*shell*(.41+.59*patch),.85)
        h-=1.1*ring(u,1086,1.65)*shell
        h+=.084*np.sin(u*1.65+.19*mid)*shell
        # Slightly offset satin finish in each scallop. Maintain the bright flats.
        rough+=.014*np.cos(6*a)*gate
    elif part=='sleeve':
        wrap=ss(37,61,np.hypot(v-224,68*y))
        for t,sign in [(1263,1),(1870,-1)]:
            q=(u-t)*sign
            joint(q,wrap,.90)
            band=ss(-5,-10,q)*ss(-19,-15,q)*wrap
            finish(.58*band,(.379,.385,.409),.283)
            h+=1.45*band
            polish(ring(q,-15.,1.4)*wrap*(.29+.71*patch),.63)
        # Recessed model die, aligned for reading on both sides. No logos.
        die=stamp(u,v,y)*side
        h-=1.49*die
        shadow(.58*die)
        finish(.76*die,(.40,.411,.421),.44)
        rough+=.04*die
        # Interrupted witness of the contact under the barrel.
        polish(ring(v,280,2.2)*ss(1270,1350,u)*ss(1850,1800,u)*side*patch,.55)
        h+=.067*np.sin(u*1.8+mid*.28)*wrap
        polish(ring(u,1890.8,1.7)*patch*wrap,.85)
    elif part=='foot':
        d=box(u-1631,(v-305)+.014*(u-1631),207,9,7)
        inset=inner(d,2.5)*side
        h-=2.86*inset
        finish(.72*inset,(.156,.168,.192),.471)
        shadow(.4*inset)
        polish(side*ring(d,1.5,1.34)*burn,.65)
        head(1293,322,12.5,29,side,False)
    elif part=='rib':
        band=ss(1261,1283,u)*ss(1690,1665,u)*side
        h-=1.96*band*inner(abs(v-140)-4,1.9)
        shadow(.39*ring(v,140,4)*band)
        polish(ring(v,135,1.2)*burn*band,.65)
    elif part=='blade':
        q=ss(1809,1831,u)*ss(1862,1850,u)*ss(132,125,v)*ss(94,103,v)*side
        scribe=.5+.5*np.cos((v+.31*u)*2*np.pi/6.7)
        h-=1.12*scribe*q
        shadow(.47*scribe*q)
        rough+=.07*q
    elif part=='walnut':
        # Brass-free counterbore around the original slotted head, with a lightly worn seat.
        radial=np.hypot(u-316,v-815)
        seat=ss(47,43,radial)*side
        joint(radial-44,side,.88)
        finish(seat,(.226,.203,.19),.37)
        h-=2.72*seat
        shadow(.62*ss(39,34,radial)*side)
        polish(ring(radial,40.5,1.52)*side*(.66+.34*patch),.94)
        # Map the rolled shoulder using the same profile that was used to sculpt the grip.
        t=np.clip((u-398)/218,0,1)
        shoulder=v-(376+208*t-364*t*(1-t))
        w=ss(395,412,u)*ss(582,555,u)*side
        rim=ring(shoulder,9.2,2.65)*w
        h-=1.2*rim
        shadow(.37*rim)
        rough-=.085*w*ss(27,0,shoulder)
        c*=1+(.09*ring(shoulder,14,2.6)*w)[:,None]
        # Narrow polished shoulder of the cut panel and occasional exposed diamond tips.
        from paint import panel_field
        xx=np.zeros(((len(u)+511)//512,512),'f4');zz=xx.copy()
        xx.ravel()[:len(u)]=u;zz.ravel()[:len(v)]=v
        p=panel_field(xx,zz).ravel()[:len(u)]
        rail=ring(p,-5.7,2.1)*side
        h+=.81*rail
        rough-=.086*rail
        c*=1+((.14+.27*patch)*rail)[:,None]
        live=ss(4,8,p)*side*ss(49,54,radial)
        ar=np.radians(24)
        ta=(u*np.cos(ar)+v*np.sin(ar))/17
        tb=(-u*np.sin(ar)+v*np.cos(ar))/25
        tip=ss(.5,.91,1-2*(abs(ta%1-.5)+abs(tb%1-.5)))*live
        rough-=.172*tip
        c*=1+(.38*tip*(.4+.6*patch))[:,None]
    elif part.startswith(('button','pin')):
        large=part.startswith('button')
        x0,y0,r=(316,815,33) if large else (654,519,25)
        rad=np.hypot(u-x0,v-y0)
        polish(ring(rad,.79*r,1.5)*side*(.64+.36*patch))
        h+=.91*ring(rad,.78*r,1.98)*side
        a=np.radians(44 if large else 39)
        slot=abs((u-x0)*np.sin(a)+(v-y0)*np.cos(a))
        polish(ring(slot,4.04,1.3)*side*ss(.9,.72,rad/r),.84)
        c*=1.103
    elif part=='spur':
        # Machine-finished side inset echoes the silhouette of the raised thumb pad.
        d=pathfield(u,v,(487,193),[(529,175),(570,207),(591,198)],[(584,220),(568,245),(548,253)],[(550,214),(514,201),(487,193)])
        h-=2.27*inner(d,2)*side
        shadow(.37*inner(d,2)*side)
        polish(ring(d,1.45,1.3)*burn*side)
    elif part=='loop':
        r=np.hypot((u-839)*.933,v-636)
        polished=ss(746,813,v)*side
        polish(ss(.08,.47,patch)*polished,.25)
        rough-=.047*polished
    elif part=='crook':
        polish(ss(639,738,v)*patch*side,.36)
    height[I]=h
    orm[I]=np.stack([ao,rough.clip(.175,.96),metal],-1)
    mask[I,0]=worn;mask[I,1]=dirt
    base[I]=c.clip(0,1)
    print(part, 'active relief texels',np.count_nonzero(abs(h)>.5),flush=True)
# Derive tangent-space slopes on the actual atlas. Ignore slopes across island boundaries.
H=bleed(height,m)
dy,dx=np.gradient(H)
scale=np.array([q['place'][3]*4/68 for q in s['j']['charts'].values()]+[0],'f4')[ids]
grad=np.stack([dx,dy],-1)*scale[...,None]
slopes=normal[...,:2]/np.maximum(normal[...,2:3],.3)-grad
norm=np.concatenate([slopes,np.ones_like(H[...,None])],-1)
norm/=np.linalg.norm(norm,axis=2,keepdims=True)
for nm,a in [('BaseColor',base),('ORM',orm),('Mask',mask),('Normal',norm*.5+.5)]:
    # Preserve the old filled holes and margins on every unchanged island.
    out=bleed(a,m)
    keep=cv2.dilate(np.uint8(m),np.ones((15,15),'u1')).astype(bool)
    out[~keep]=read(nm)[~keep]
    write(nm,out)
# Quantize the normal once. Produce the DX convention by flipping the final green byte.
dx=cv2.imread(str(D/'textures/T_R38_Normal.png'))
dx[:,:,1]=255-dx[:,:,1]
assert cv2.imwrite(str(D/'textures/T_R38_NormalDX.png'),dx)
shutil.copyfile(source/'T_R38_Zones.png',D/'textures/T_R38_Zones.png')
print('New relief mask pixels',int((abs(height)>.5).sum()))
print('Relief above three degrees',round(100*float((norm[m,2]<np.cos(np.radians(3))).mean()),2))
