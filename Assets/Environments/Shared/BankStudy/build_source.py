import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent
root=D.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'.agents/skills/pryors-decor/scripts'))
from prop_kit import Kit,AX
S=D/'BankStudy'
S.mkdir(exist_ok=True)
def write(path,d): path.write_text(json.dumps(d,indent=2))
def pixels(file):
    im=bpy.data.images.load(str(file))
    im.colorspace_settings.name='Non-Color'
    data=np.empty(len(im.pixels),dtype='f')
    im.pixels.foreach_get(data)
    return data.reshape(im.size[1],im.size[0],4)[::-1,:,:3]*255
def sources(stem):
    return [pixels(stem(t)) for t in ['BaseColor','Normal','ORM']]
a=sources(lambda t:root/f'Assets/Shared/Materials/Dock07/stone/stone_{t.lower()}.png')
b=sources(lambda t:root/f'Assets/Environments/Shared/SteelProps/T_SteelProps_{t}.png')
rng=np.random.default_rng(42)
out=np.zeros((1024,1024,9),dtype='f')
out[:]=[65,63,60,128,128,255,255,154,0]
regions={}
def put(key,x,y,p):
    h,w=p.shape[:2]
    regions[key]=[x,y,w,h]
    out[y-5:y+h+5,x-5:x+w+5]=np.pad(p,((5,5),(5,5),(0,0)),mode='edge')
def noise(h,w,k):
    n=rng.normal(size=(h//k+2,w//k+2))
    Y,X=np.indices((h,w))/k
    i,j=Y.astype(int),X.astype(int)
    u,v=X-j,Y-i
    return ((1-u)*n[i,j]+u*n[i,j+1])*(1-v)+((1-u)*n[i+1,j]+u*n[i+1,j+1])*v
def stone(key,x,y,w,h,kind):
    Y,X=np.indices((h,w))
    p=np.concatenate([m[(Y+y)%len(m),(X+x)%len(m[0])] for m in a],2)
    raw=p[:,:,:3].mean(2)
    mineral=noise(h,w,1)*18+noise(h,w,2)*19+noise(h,w,4)*10
    grey=138+np.clip((raw-raw.mean())*.55+mineral,-96,79)
    relief=mineral*.42
    rough=135+mineral*.52
    if kind=='split':
        rock=12*noise(h,w,12)+9*noise(h,w,6)+5*noise(h,w,3)
        grey+=rock-28
        relief+=rock*6
        rough+=63
    if kind in ('front','base'):
        wash=np.clip((Y-h+45+noise(h,w,13)*3)/30,0,1)
        grey-=wash*34
        rough+=wash*21
        if kind=='front':
            chip=X+(h-Y)*1.1<40+noise(h,w,4)*3
            grey+=chip*65
            relief-=chip*72
            rough+=chip*33
    p[:,:,:3]=grey[:,:,None]+[2,0,-3]
    dy,dx=np.gradient(relief)
    n=np.stack((-dx,dy,np.ones_like(dx)*127),2)
    p[:,:,3:6]=128+127*n/np.linalg.norm(n,axis=2,keepdims=True)
    p[:,:,7]=rough
    put(key,x,y,p)
stone('stone',6,6,202,794,'plain')
stone('other',220,6,202,794,'plain')
stone('split',434,6,202,794,'split')
stone('front',6,812,495,204,'front')
stone('base',514,812,504,204,'base')
def strip(key,y,h,sx,sy,sw,sh,col,rough,metal):
    w=366
    Y,X=np.indices((h,w))
    p=np.concatenate([m[sy+Y%sh,sx+X%sw] for m in b],2)
    grain=p[:,:,:3].mean(2)
    grain=(grain-grain.mean())*(.1 if key=='tray' else .35)+noise(h,w,1)*3+noise(h,w,12)*3
    p[:,:,:3]=col+grain[:,:,None]
    p[:,:,6:]=np.array([245,rough,metal])+grain[:,:,None]*[.3,1,.1]
    if key=='tray':
        for centre,weight in [(88,1),(182,.55),(282,.95)]:
            edge=np.hypot(X-centre,Y-h*.5)-22+noise(h,w,4)*.68
            mark=np.exp(-edge**2/1.5)*np.clip(.65+noise(h,w,3)*.4,0,1)*weight
            p[:,:,:3]+=mark[:,:,None]*[32,28,21]
            p[:,:,7]+=mark*56
    if key=='shoe':
        mark=np.clip((Y-h*.53+noise(h,w,5)*4)/18,0,1)*np.exp(-((X-w/2)/130)**2)
        p[:,:,:3]+=mark[:,:,None]*66
        p[:,:,7]+=mark*30
    if key=='polish':
        p[:,:,7]-=np.exp(-((Y-9)/7)**2)*32
    put(key,650,y,p)
strip('tray',6,150,460,660,290,24,[137,135,132],124,132)
strip('steel',168,56,460,660,290,24,[132,129,126],104,152)
strip('brass',236,48,560,708,290,16,[175,139,87],102,208)
strip('polish',296,48,560,708,290,16,[189,153,95],95,213)
strip('tie',356,116,560,708,290,16,[115,92,62],135,184)
strip('post',484,66,9,10,104,200,[55,54,55],145,20)
strip('rubber',562,88,9,10,104,200,[38,37,35],196,0)
strip('shoe',662,118,9,10,104,200,[38,37,35],196,0)
write(S/'regions.json',regions)
for j,t in enumerate(['BaseColor','Normal','ORM']):
    im=bpy.data.images.new(t,1024,1024,alpha=False)
    im.colorspace_settings.name='Non-Color'
    pix=np.ones((1024,1024,4),dtype='f')
    pix[:,:,:3]=np.clip(out[::-1,:,3*j:3*j+3]/255,0,1)
    im.pixels.foreach_set(pix.ravel())
    im.filepath_raw=str(S/f'T_BankStudy_{t}.png')
    im.file_format='PNG'
    im.save()

for id in ['RiverCut','UmbrellaStand']:
    path=D/id
    data=json.loads((path/'boxes.json').read_text(encoding='utf-8-sig'))
    river=id=='RiverCut'
    write(path/'prop.json',dict(id=id,title=id,family='BankStudy',sheet='../BankStudy',size_cm=data['size'],budget=600,moves={},meshes={'':['Body']}))
    kit=Kit(str(path/'build.py'))
    bpy.context.preferences.filepaths.save_version=0
    def build(lod):
        m=kit.mesh()
        for box in data['boxes']:
            name=box['name']
            c=np.array(box['center'])*[-.01,.01,.01]
            extent=np.array(box['size'])*.01
            lo,hi=c-extent/2,c+extent/2
            bevel=0
            uv={}
            if lod and name.startswith('Foot'):continue
            if lod and name.startswith('Post'):lo[2]=0
            if lod==2 and name.startswith(('Lip','Return')):continue
            if lod==2 and name=='Tray':hi[2]=.075
            if not lod:
                if river:bevel=.003
                elif name.startswith(('Rim','Side','Spine')):bevel=.0016
                elif name.startswith('Post'):bevel=.00085
            if lod==1 and name=='Base':bevel=.003
            for face,(ax,side) in AX.items():
                if face=='-z' and lo[2]==0:continue
                if lod and name.startswith('Post') and face=='+z':continue
                if lod and name.startswith(('Bar','Side','Spine')) and ax==(1 if name=='Spine' else 0):continue
                if lod==2 and name.startswith(('Rim','Side','Spine','Bar')) and face=='-z':continue
                ua,va=[i for i in range(3) if i!=ax]
                if name.startswith('Pillar'):
                    key='split' if face==('-y' if c[1]>0 else '+y') else ('other' if (c[1]>0)==(ax==0) else 'stone')
                elif name=='Base':
                    key='front' if face=='-x' else 'base'
                    if ax==2:ua,va=1,0
                elif name=='Tie':key='tie'
                elif name.startswith('Post'):key='post'
                elif name.startswith('Foot'):key='shoe' if face=='-x' and min(box['center'][:2])>0 else 'rubber'
                elif name.startswith(('Bar','Rim','Side','Spine')):
                    key='polish' if name=='Rim1' and face=='-x' else 'brass'
                elif name=='Tray' and face=='+z':key='tray'
                else:key='steel'
                if not river and key!='shoe' and extent[ua]<extent[va]:ua,va=va,ua
                rev=face=='-x' or key=='tray'
                uv[face]=kit.planar(key,ua,va,hi[ua] if rev else lo[ua],hi[va],su=-1 if rev else 1,fit=(hi[ua]-lo[ua],hi[va]-lo[va]))
            kit.box(m,lo,hi,bevel,uv)
        return {'Body':(m,(0,0,0))}
    kit.finish(build)
