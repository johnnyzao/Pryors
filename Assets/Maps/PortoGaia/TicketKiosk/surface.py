"""Build the kiosk's 4 x 4 trim sheet over the shared VTD surfaces."""
from pathlib import Path
import sys, json, os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
here=Path(__file__).resolve().parent
root=here.parents[3]
work=root/'output/porto31'
vtd=Path(os.environ['VTD_TOOLS'])
sys.path.insert(0,str(vtd))
import layer_composite as vt
shared=root/'Assets/Shared/Materials/Dock07'
N=512
rng=np.random.default_rng(311)
Y,X=np.mgrid[:N,:N]
def cloud(s):
    a=gaussian_filter(rng.normal(size=X.shape),s)
    return a/a.std()
def save(p,a):
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(p)
def tile(k):
    key=['lamp','navy','steel','glass','navy','navy','lamp','stone','glass','glass','ivory','ivory','ivory','ivory','ivory','lamp'][k]
    target=[(64,71,65),(89,98,87),(159,143,109),(74,90,90),(83,84,76),(80,86,79),(94,90,81),(146,140,126),(68,86,85),(61,75,74),(212,205,181),(196,192,169),(193,186,159),(216,207,181),(218,212,191),(26,29,25)][k]
    def get(s):
        return np.array(Image.open(shared/key/(key+'_'+s+'.png')).convert('RGB').resize((N,N)),float)
    c=get('basecolor')
    o=get('orm')
    n=get('normal')
    a=cloud(19);b=cloud(3);g=cloud(.55)
    col=np.clip(c-c.mean((0,1))+target+(a*3+b*2+g*1.6)[:,:,None],0,255)
    h=np.zeros(X.shape)
    o[:,:,1]=np.clip(o[:,:,1]-o[:,:,1].mean()+[141,127,95,52,157,150,155,190,57,62,165,161,182,155,173,165][k]+a*7+b*4,15,248)
    o[:,:,2]=[12,16,130,0,14,16,53,0,0,0,0,0,0,0,0,8][k]
    masks=[]
    if k in (4,5):
        d=np.minimum.reduce([X,511-X,Y,511-Y])
        for edge,height,width in [(23,4,5),(36,-2,4),(60,5,7),(72,3,4),(83,-3,3)]:
            h+=height*np.exp(-((d-edge)/width)**2)
        low=(Y/N)**4
        grime=np.clip((.7*low+.2*a+.13*b+.09*g-.27)*1.8,0,.92)
        edge=np.exp(-((d-60)/8)**2)
        chip=np.clip((.52*b+.28*g+.3*a+low+edge*.77-1.6)*2,0,1)
        masks=[('primer',(.53,.264,.198),.73,.02,grime),('abrasion',(.77,.68,.53),.54,.34,chip)]
        h-=chip*1.3
    if k==6:
        streak=gaussian_filter(rng.normal(size=X.shape),(45,2))
        col+=((.42-Y/N)*17+streak/streak.std()*3)[:,:,None]
        h+=1.3*np.exp(-((X-256)/3)**2)
    if k in (8,9,3):
        col+=np.maximum(0,(.7-Y/N))[:,:,None]*25
        col+=((X+Y*.35)%230<28)[:,:,None]*5
    gy,gx=np.gradient(h)
    n[:,:,0]-=gx*65;n[:,:,1]+=gy*65
    o[:,:,0]=np.clip(o[:,:,0]+np.minimum(0,h)*13,0,255)
    pic=Image.fromarray(np.uint8(np.clip(col,0,255)))
    d=ImageDraw.Draw(pic)
    ink=(34,50,45);red=(112,56,41);bone=(221,213,187)
    def label(x,y,t,size,color=ink,font='arialbd'):
        d.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size),anchor='mm',fill=color)
    if k in (10,11,12):
        d.rectangle((15,18,496,494),outline=ink,width=6)
        d.rectangle((26,30,485,480),outline=ink,width=2)
        text=[('RIBEIRA','GAIA'),('BATALHA','FOZ'),('PORTO','CAMPANHÃ')][k-10]
        for j,t in enumerate(text):
            label(256,151+j*205,t,min(89,533//len(t)),ink,'georgiab')
        d.line((160,254,352,254),fill=red,width=7)
    if k==13:
        d.rectangle((24,16,487,496),outline=ink,width=5)
        d.rectangle((37,28,474,95),fill=ink)
        label(256,62,'PORTO',49,bone,'georgiab')
        for j in range(3):
            p=[(65,154+38*j),(186,154+38*j),(230+j*15,112+38*j),(427,112+38*j)]
            d.line(p,fill=[red,ink,(78,100,107)][j],width=7)
            for x,y in p:d.ellipse((x-7,y-7,x+7,y+7),fill=bone,outline=ink,width=3)
        for j in range(10):
            for i in range(5):
                x=55+82*i;y=270+j*19
                d.rectangle((x,y,x+int(rng.uniform(29,70)),y+5),fill=red if i==0 else ink)
    if k==14:
        d.rectangle((8,12,503,499),outline=ink,width=12)
        for i in range(4):
            x=40+i*111
            d.polygon([(x,330),(x,187),(x+50,86+i%2*45),(x+99,187),(x+99,330)],fill=red if i%2 else ink)
            for j in range(2):
                for l in range(2):d.rectangle((x+15+l*42,198+62*j,x+34+l*42,235+62*j),fill=bone)
        for i in range(3):d.line((35,360+30*i,476,360+30*i),fill=ink,width=9)
    col=np.array(pic,float)
    if k>=10:col+=(a*2+g*2.7)[:,:,None]
    if masks:
        folder=work/str(k);folder.mkdir(exist_ok=True)
        for nm,val in [('basecolor',col),('normal',n),('roughness',o[:,:,1]),('metallic',o[:,:,2]),('ao',o[:,:,0])]:save(folder/(nm+'.png'),val)
        recipe=dict(size=N,bbox_size=[.84,.76,.001],maps=str(work/'flat'),ambient_occlusion='ao.png',height_normal_strength=0,microsurface=False,wear='medium',layers=[dict(name='base',textures='.',normal_strength=1)])
        for name,tint,rough,metal,amount in masks:
            save(folder/(name+'.png'),amount*255)
            recipe['layers'].append(dict(name=name,normal_strength=0,intensity=False,fill=dict(basecolor=list(tint),roughness=rough,metallic=metal),mask=dict(source=name+'.png')))
        (folder/'recipe.json').write_text(json.dumps(recipe))
        scratch=folder/'work';scratch.mkdir(exist_ok=True)
        ctx,story=vt.build_context(recipe,folder,scratch,N)
        maps,report=vt.composite_layers(recipe['layers'],ctx,folder,scratch,N,None,story)
        col=maps['basecolor']*255;o[:,:,1]=maps['roughness']*255;o[:,:,2]=maps['metallic']*255
    return col,n,o
# The two panel regions are planar. No shape maps or curvature from a different prop.
flat=work/'flat'
flat.mkdir(parents=True,exist_ok=True)
save(flat/'position.png',np.dstack((X*255/(N-1),255-Y*255/(N-1),X*0+127)))
save(flat/'world_space_normals.png',np.dstack((X*0+128,Y*0+128,X*0+255)))
save(flat/'ambient_occlusion.png',X*0+255)
save(flat/'curvature.png',X*0+128)
tiles=[tile(k) for k in range(16)]
for channel,name in enumerate(['Color','Normal','ORM']):
    data=np.vstack([np.hstack([t[channel] for t in tiles[row:row+4]]) for row in range(0,16,4)])
    save(Path(os.environ.get('PORTO31_SHEET_DIR',here))/f'T_Kiosk_{name}.png',data)
    if channel==0:Image.open(Path(os.environ.get('PORTO31_SHEET_DIR',here))/'T_Kiosk_Color.png').resize((600,600)).save(work/'atlas.jpg')
