"""Original cobalt cartoons on the project ceramic relief, VTD 0.1.0."""
from pathlib import Path
import math, random, json, os, sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
D=Path(__file__).resolve().parent
R=D.parents[2]
T=R/'output/porto14-art'
T.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(os.getenv('VTD_ROOT',R/'output/pharmacy-gaia-01/surfaces/vtd'))/'tools'))
import layer_composite as vtd
rng=random.Random(357)
rand=rng.randint
N=2048
atlas=Image.new('L',(N,N),110)
for j in range(4):
    a=Image.new('L',(1024,1024),207)
    d=ImageDraw.Draw(a)
    def line(x,y,X,Y,c=30,w=2):d.line((x,y,X,Y),c,w)
    def oval(x,y,r,h,c=220,o=25,w=3):d.ellipse((x-r,y-h,x+r,y+h),c,o,w)
    def flower(x,y,r):
        for k in range(8):
            t=k*math.pi/4
            oval(x+r*.68*math.cos(t),y+r*.68*math.sin(t),.27*r,.27*r,190,42,2)
        oval(x,y,.37*r,.37*r,82,200,2)
    for y in range(140,810,4):
        for _ in range(6):
            x=rand(110,880)
            line(x,y,x+rand(28,85),y+rand(-2,3),rand(128,217),rand(1,3))
    for k in range(45):
        x=rand(80,930)
        y=rand(205,395)
        oval(x,y,rand(18,96),rand(12,46),rand(186,239),156,2)
    for x in range(80,950,53):
        y=rand(430,580)
        d.rectangle((x,y,x+56,712),rand(116,202),68,3)
        d.polygon([(x-6,y),(x+18,y-rand(21,83)),(x+62,y)],78,44)
        for t in range(2):
            for h in range(3):d.rectangle((x+10+t*20,y+11+32*h,x+19+t*20,y+30+32*h),65)
    for k in range(275):
        x=rand(90,900)
        y=rand(684,940)
        line(x,y,x+rand(10,110),y-rand(1,10),rand(18,213),rand(1,4))
    def cypress(x,y,h):
        line(x,y,x,y-h,44,8)
        for i in range(140):
            height=rand(15,h)
            dx=int(45*math.sin(math.pi*height/h))
            u=x+rand(-dx,dx)
            oval(u,y-height,rand(6,14),rand(7,22),rand(40,158),36,1)
            line(u,y-height,u+6,y-height-9,189,2)
    if j in (0,3):
        for i in range(3):cypress(718+i*65 if not j else 197+i*55,630,rand(253,399))
    if j==2:
        for i in range(3):
            x=294+i*227
            d.arc((x-114,245,x+114,564),180,360,46,19)
            d.arc((x-105,262,x+105,548),180,360,143,6)
            for dx in (-113,113):
                d.rectangle((x+dx-12,407,x+dx+12,670),148,48,3)
                d.rectangle((x+dx-25,389,x+dx+25,423),197,38,5)
    def saint(x,y,s,side,shade,halo=False):
        def p(u,v):return x+u*s*side,y+v*s
        def stroke(u,v,U,V,c=40,w=2):line(*p(u,v),*p(U,V),c,w)
        def poly(q,c):d.polygon([p(*i) for i in q],c,20,3)
        if halo:
            for k in range(64):
                t=k*math.tau/64
                r=rand(103,155)
                stroke(math.cos(t)*55,math.sin(t)*55,math.cos(t)*r,math.sin(t)*r,rand(64,144),3)
            oval(x,y,s*74,s*74,223,56,4)
            oval(x,y,s*66,s*66,209,89,2)
        poly([(-38,40),(-89,70),(-115,181),(-83,224),(-118,421),(-42,408),(3,419),(115,408),(75,226),(96,110),(34,48)],shade)
        for k in range(24):
            v=rand(134,391)
            stroke(-78,v,76,v+17,shade-21,1)
        for k in range(24):
            u=rand(-86,76)
            v=rand(124,250)
            stroke(u*.42,v,u,rand(345,408),rand(18,shade),rand(2,7))
            stroke(u*.42+4,v,u+4,rand(313,399),min(shade+66,226),2)
        oval(x,y-6*s,47*s,60*s,37)
        for k in range(16):
            u=rand(-49,15)
            oval(*p(u,rand(-45,34)),10*s,15*s,rand(33,112),24,2)
        poly([(-12,-34),(17,-41),(33,-36),(39,-21),(42,-8),(54,8),(41,10),(37,25),(29,36),(11,40),(-15,23)],211)
        for k in range(10):
            stroke(-8+2*k,-22,-12+2*k,9,142,1)
        if j in (1,2) or s<.54:
            poly([(-15,2),(4,21),(32,26),(40,16),(36,41),(11,61),(-14,38)],64)
            for k in range(8):stroke(-10+5*k,25,-7+5*k,41,134,1)
        if j==3 and halo:
            poly([(-26,-33),(-48,-53),(-18,-87),(0,-57),(22,-89),(32,-49),(55,-60),(36,-26)],63)
            for u in (-26,-9,10,26):oval(*p(u,-45),4*s,5*s,211,45,1)
        stroke(15,-13,36,-16,28,4)
        stroke(21,-7,31,-6,38,4)
        stroke(27,20,39,19)
        stroke(3,3,14,24,138,3)
        poly([(-39,34),(7,75),(41,52),(67,75),(14,123),(-67,66)],175)
        if (j==1 and halo) or (not halo and s<.61):
            poly([(-60,73),(-125,109),(-171,51),(-198,72),(-128,173),(-65,157)],shade+31)
            oval(*p(-190,49),11*s,19*s,201,23,2)
            for k in range(9):stroke(-117,116+6*k,-67,93+6*k,rand(28,120),2)
        else:
            poly([(-65,75),(-99,143),(-81,203),(60,139),(47,107),(-26,132)],shade+14)
            for k in range(7):stroke(-87,141+8*k,43,112+4*k,rand(28,120),3)
            oval(*p(65,118),24*s,12*s,206,23,2)
            stroke(82,109,114,80,40,4)
        if halo and j==2:
            poly([(36,105),(110,133),(104,215),(29,188)],45)
            poly([(41,110),(104,136),(100,207),(33,185)],203)
            for k in range(7):stroke(44,119+9*k,93,136+9*k,76,2)
        if halo and j==0:
            stroke(93,-24,107,398,33,8)
            stroke(62,23,124,21,33,8)
    if j==1:
        line(515,150,515,752,42,32);line(351,294,679,294,42,29)
    for i in range(7):
        saint(180+i*110,rand(440,582),rng.uniform(.43,.72),1 if i<3 else -1,rand(64,157))
    saint([460,355,580,498][j],[305,402,310,285][j],[1.24,1,1.3,1.35][j],(-1)**j,[155,83,121,182][j],True)
    if j!=3:saint(689 if j!=2 else 305,534,.77,-1 if j!=2 else 1,94)
    for k in range(4):
        for t,c,w in [(0,18,14),(17,70,6),(26,24,51),(81,44,6),(94,66,4),(102,39,9)]:
            line(0,t,1024,t,c,w)
        for x in range(30,1024,64):
            flower(x,41,23)
            for i in range(50):
                t=i/8
                line(x+i,70+5*math.sin(t),x+i+1,70+5*math.sin(t+.125),188,3)
        for sign in (-1,1):
            for h in range(4):
                points=[]
                for i in range(155):
                    t=i*.061
                    r=104-i*.63+h*6
                    points.append((512+sign*(170+math.sin(t)*r),170+math.cos(t)*r*.67))
                d.line(points,fill=[36,185,69,39][h],width=7)
            for i in range(4):flower(512+sign*(42+62*i),119+int(21*math.cos(i)),19)
        oval(512,119,63,38,61,195,5)
        flower(512,118,30)
        a=a.transpose(Image.Transpose.ROTATE_90)
        d=ImageDraw.Draw(a)
    atlas.paste(a,(j%2*1024,j//2*1024))
arr=np.asarray(atlas.filter(ImageFilter.GaussianBlur(.72)),dtype='f')/255
noise=np.random.default_rng(357).normal(0,.026,(N,N)).astype('f')
arr=np.clip(arr+noise,0,1)
col=np.array([.035,.112,.29],dtype='f')+arr[:,:,None]*np.array([.91,.833,.606],dtype='f')
src=D.parent/'Pharmacy/surfaces/maps'
def ceramic(tag):
    img=Image.open(src/('azulejo_'+tag+'.png')).convert('RGB').resize((256,256),Image.Resampling.LANCZOS)
    return np.tile(np.asarray(img,dtype='f')/255,(8,8,1))
orm=ceramic('orm')
normal=ceramic('normal')
grid=np.arange(N)%32
edge=np.minimum(grid,31-grid)
joint=np.minimum(edge[:,None],edge[None,:])==0
col[joint]*=.69
orm[:,:,0][joint]*=.78
orm[:,:,1]=np.clip(.235+orm[:,:,1]*.25+noise+joint*.34,0,1)
def save(path,data):Image.fromarray(np.rint(np.clip(data,0,1)*255).astype('uint8')).save(path)
for k,b in [('basecolor',col),('normal',normal),('roughness',orm[:,:,1]),('metallic',orm[:,:,2]),('ao',orm[:,:,0])]:save(T/(k+'.png'),b)
flat=T/'flat'
flat.mkdir(exist_ok=True)
for k,c in [('ambient_occlusion',255),('curvature',128),('position',(128,128,128)),('world_space_normals',(128,128,255))]:
    Image.new('L' if isinstance(c,int) else 'RGB',(N,N),c).save(flat/(k+'.png'))
recipe=dict(size=N,bbox_size=[9.6,9.6,.001],maps='flat',ambient_occlusion='ao.png',height_normal_strength=0,microsurface=False,wear='medium',layers=[dict(name='Cobalt',textures='.',normal_strength=1)])
(D/'recipe.json').write_text(json.dumps(recipe,indent=2))
work=T/'work'
work.mkdir(exist_ok=True)
ctx,story=vtd.build_context(recipe,T,work,N)
maps,report=vtd.composite_layers(recipe['layers'],ctx,T,work,N,None,story)
for k,b in [('basecolor',maps['basecolor']),('normal',vtd.encode_normal(maps['normal'])),('orm',np.stack([orm[:,:,0],maps['roughness'],maps['metallic']],axis=2))]:save(D/('Cobalt_'+k+'.png'),b)
