from PIL import Image,ImageDraw
import numpy as np
from scipy.ndimage import gaussian_filter as blur
from pathlib import Path
import random
out=Path(__file__).parent/'maps'
rng=np.random.default_rng(42);random.seed(42)
def run(key,col,rough,metal=0,N=512):
    y,x=np.mgrid[:N,:N]/N
    def noise(s):
        a=blur(rng.normal(size=x.shape),s,mode='wrap');return a/a.std()
    g=noise(.35);n=noise(2);b=noise(12);a=noise(34)
    c=np.zeros((*x.shape,3))+col
    h=g*.055+n*.14+b*.2
    fade=4*g+4*n+3*b+4*a
    rim=np.minimum.reduce([x,y,1-x,1-y])
    rm=rough+g*5+n*10+b*7
    if key=='Cork':
        pit=(n+.6*g<-1.6);fade=10*g+10*n+6*b+4*a-23*pit;h+=n*.17+g*.07-pit*.35
        for i in range(90):
            u,v=random.choice([.12,.88])+random.gauss(0,.046),random.gauss(.14,.044)
            p=((x-u)**2+(y-v)**2*.48)<.000002;fade[p]-=58;h[p]-=1
    if key in ['Paper','Fold','Plan','Label','Wrap']:
        fade-=np.exp(-rim*36)*(25+6*b)
        if key=='Label':
            fade-=np.exp(-((y-.86)/.09)**2)*np.maximum(0,b+1)*9
            for t in [.07,.09,.91,.93]:fade[abs(y-t)<.004]-=64
            fade-=np.maximum(0,a-1.1)*12
        if key in ['Fold','Plan','Wrap']:
            for t in [.25,.5,.75]:
                f=np.exp(-((y-t+.002*b)/.006)**2);fade-=f*22;h+=f*2.7
            if key=='Plan':
                fade-=((x*32%1<.045)|(y*26%1<.04))*19
            if key=='Wrap':h+=np.sin(53*x+8*y+b)*.8
    if key=='Glaze':
        rub=np.exp(-((y-.96)/.02)**2)*(n>-.4)
        fade=2*g+3*b+4*a+rub*48-(g>2)*21;rm+=rub*43;h=h*.35+.09*g
    if key=='Cap':
        wear=(rim<.042)&(n+.6*b>.48)
        fade+=wear*48;rm-=wear*23;h=h*.42-wear*.14
    if key.startswith('Print') or key=='Fold':
        im=Image.new('L',(512,512),220);d=ImageDraw.Draw(im)
        def rect(p,k):d.rectangle(p,fill=k)
        if key=='Print0':
            rect((0,0,511,511),160);d.polygon([(0,110),(380,24),(512,74),(512,512),(0,512)],111)
            for i in range(4):
                for j in range(3):
                    u=22+i*134;v=143+j*137-i*17;rect((u-6,v-8,u+80,v+102),184);rect((u,v,u+74,v+94),41)
                    rect((u+33,v,u+37,v+94),134);rect((u,v+30,u+74,v+34),134);rect((u-10,v+91,u+85,v+99),88)
            for j in range(6):d.line((0,112+j*4,380,26+j*4,512,76+j*4),50,3)
        if key=='Print1':
            rect((0,0,512,512),133);rect((0,0,512,280),96)
            for i in range(7):rect((i*86,0,i*86+6,280),63)
            d.polygon([(22,311),(60,278),(128,266),(189,191),(345,190),(422,263),(479,289),(490,370),(22,367)],195)
            d.polygon([(148,264),(199,202),(336,201),(397,264)],46);rect((263,198,271,265),201)
            for i in [125,387]:
                d.ellipse((i-48,313,i+48,409),24);d.ellipse((i-25,336,i+25,386),144)
            rect((35,311,462,319),66);rect((276,286,311,292),52)
        if key=='Print2':
            rect((0,0,512,512),117);rect((44,26,468,508),47);rect((61,47,449,491),146)
            for j in range(23):rect((61,50+j*19,449,55+j*19),77)
            rect((220,421,294,436),41)
        if key=='Print3':
            rect((0,0,512,512),69)
            for j in range(12):
                u=13*j;v=500-36*j;rect((u,v-32,512-u,v),102);rect((u,v-32,512-u,v-22),187)
            d.line((0,294,161,9),215,12);d.line((512,294,351,9),215,12)
        if key=='Fold':
            for j in range(33):
                for i in range(3):
                    if i==2 and j>14:continue
                    u=35+i*152;v=85+j*11
                    for k in range(9):
                        t=u+k*15
                        rect((t,v,t+random.randint(6,14),v+random.randint(2,5)),random.randint(97,168))
            rect((34,39,472,45),72);rect((34,57,254,68),95);rect((335,255,470,418),114)
            for i in range(4):rect((341+i*33,283-i*6,363+i*33,414),65)
            rect((34,465,470,467),102)
        ink=np.asarray(im.resize((N,N))).astype(float)
        fade+=ink-220 if key=='Fold' else ink-128
        if key.startswith('Print'):fade+=g*9+np.linspace(-18,10,N)[:,None]
    c+=fade[:,:,None]
    dy,dx=np.gradient(h);normal=np.stack([-dx,dy,np.ones_like(x)],2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    orm=np.stack([228+g*9+n*12+b*5,rm,metal+np.zeros_like(x)],2)
    for k,data in [('BaseColor',c),('Normal',127.5+127.5*normal),('ORM',orm)]:
        Image.fromarray(data.clip(0,255).astype('uint8')).save(out/f'{key}_{k}.png')
run('Cork',(144,99,63),195,0,1024)
for k,c,r,m in [('Paper',(220,210,182),185,0),('Fold',(217,204,173),180,0),('Plan',(215,211,185),187,0),('Ink',(47,43,38),170,0),('Label',(209,185,142),183,0),('Glaze',(91,47,29),62,0),('Cap',(53,54,51),156,112),('Wrap',(205,194,163),137,0),('Tape',(86,71,51),107,0)]:run(k,c,r,m)
for i in range(4):run('Print'+str(i),(128,124,111),135)

