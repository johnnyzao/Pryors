"""Generate the shared 2048 joinery sheet. Run in an isolated work directory with VTD tools on PYTHONPATH."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageOps
from scipy.ndimage import gaussian_filter as blur
import os
sys.path.insert(0,os.environ['PYTHONPATH'].split(os.pathsep)[0])
import layer_composite as lc

root=next(p for p in Path.cwd().parents if (p/'Pryors.uproject').exists())
dock=root/'Assets/Shared/Materials/Dock07'
rng=np.random.default_rng(311226)
out=Path('sources')
out.mkdir(exist_ok=True)
sheets=[Image.new("RGB",(2048,2048)) for _ in range(3)]
rooms=Image.new('RGB',(2048,1024))
def clamp(v):return np.clip(v,0,1)
def still_life(glass,variant,x,y,cloud,noise):
    # Work in texels so leaf curvature and the turned rims have a common scale.
    X,Y=x*328,y*496
    def layer(alpha,color,light=1):
        a=clamp(alpha)[...,None]
        glass[:]=glass*(1-a)+np.asarray(color)*np.asarray(light)[...,None]*a
    def oval(cx,cy,rx,ry):
        return ((X-cx)/rx)**2+((Y-cy)/ry)**2
    if variant==7:
        u=X-231
        # Faint warm bounce on plaster, unlit linen seams and a turned foot.
        glass[:]+=np.exp(-oval(230,273,66,79))[...,None]*[27,16,6]
        top=385+.009*(X-180)
        layer((X>147)&(Y>top),(55,44,35),.9+.2*cloud+.05*noise)
        layer((X>147)&(Y>top)&(Y<top+8),(92,72,48),.82+.13*cloud)
        layer(np.exp(-oval(233,388,37,5)),(21,19,17))
        layer(oval(231,384,26,4)<1,(91,70,44),.76+.45*np.exp(-((u+10)/5)**2))
        layer((abs(u)<3)&(Y>260)&(Y<384),(113,84,53),.8+.4*(u<0))
        v=(Y-343)/34
        radius=5+11*np.exp(-((v-.35)/.57)**2)
        layer((abs(u)<radius)&(abs(v)<1),(82,64,43),
              .64+.9*np.exp(-((u/radius+.46)*4)**2)+.18*(abs(v)>.88))
        hem=Y+5*(u/39)**2
        q=u/(26+.21*(Y-221))
        layer((hem>219)&(hem<285)&(abs(q)<1),(149,113,74),
              .96-.33*q*q+.04*np.cos(31*q)+.032*noise+.05*cloud-.17*((hem<223)|(hem>280)))
        layer(oval(231,282,37,4)<1,(158,122,77),1-.42*(u/38)**2)
        return
    # Sill in shadow behind the bottom rail. Pots extend below its sight line.
    layer(clamp((Y-434)*.35),(56,53,45),1+.072*cloud+.023*noise)
    pots={6:[(99,28,47,5)],8:[(95,21,34,8),(225,30,51,13)],9:[(233,26,43,17)]}
    for cx,r,h,seed in pots[variant]:
        local=np.random.default_rng(seed)
        u=(X-cx)/r
        v=(454-Y)/h
        layer(.82*np.exp(-oval(cx+4,450,r*1.35,7)),(14,15,12))
        radius=.70+.21*v+.09*(v>.79)
        q=u/np.maximum(radius,.1)
        pot=(abs(q)<1)&(v>0)&(v<1)
        color=(97,66,50) if seed!=8 else (83,78,66)
        layer(pot,color,.54+.44*np.sqrt(clamp(1-q*q))-.2*q+.04*noise+.06*cloud
              -.24*np.exp(-((v-.76)*29)**2)+.12*(v>.91)-.29*clamp((.23-v)*5))
        rim=454-h
        layer(oval(cx,rim,r,4.7)<1,color,1.08-.17*u)
        layer(oval(cx,rim,r-3,3.8)<1,(34,31,24),1+.09*noise)
        # Curved branching stems, alternating leaves and a shaded midrib.
        for j in range(7):
            lean=(j-3)*r*.49+local.uniform(-6,6)
            rise=local.uniform(1.35,2.1)*h*(1.16-abs(j-3)*.125)
            if variant==9:rise*=1.62
            angle=local.uniform(-.6,.6)
            length=np.hypot(lean,rise)
            t=clamp(((X-cx)*lean+(rim-Y)*rise)/length**2)
            arc=angle*r*t*(1-t)
            stem=np.hypot(X-cx-lean*t-arc,Y-rim+rise*t)
            layer(clamp(1.35-stem),(60,66,40))
            for k in range(5):
                f=.28+.175*k
                a=cx+lean*f+angle*r*f*(1-f)
                b=rim-rise*f
                dx=(-1)**(j+k)*local.uniform(.38,.87)*r+lean*.19
                dy=-local.uniform(.05,.88)*r if k<4 else -.75*r
                size=np.hypot(dx,dy)
                pitch=local.uniform(-.24,.35)
                breadth=local.uniform(.13,.35) if variant!=9 else local.uniform(.11,.18)
                shade=local.uniform(.65,1.17)*(.69+.31*f)
                # Clip the work rectangle to the blade, including the arched tip.
                box=np.s_[max(0,int(b-48)):int(b+18),max(0,int(a-48)):int(a+48)]
                du,dv=X[box]-a,Y[box]-b
                s=(du*dx+dv*dy)/size**2
                bend=np.sin(np.pi*clamp(s))
                cross=(dv*dx-du*dy)/size-pitch*size*bend
                width=breadth*size*bend**.81*(1.22-.48*clamp(s))
                mask=clamp(width+.44-abs(cross))*(s>0)*(s<1)
                light=shade*(.77+.22*(cross<0)+.21*np.exp(-cross**2)+.14*s+.044*noise[box])
                color=np.array([65,80,54] if j%3 else [81,85,53])
                glass[box]=glass[box]*(1-mask[...,None])+color*(light*mask)[...,None]
    glass[:]=blur(glass,(.62,.62,0))

def tile(slot):
    variant=slot-15
    w=480 if slot==22 else 160 if slot>=20 or slot in (10,11) else 328
    left=slot%6*340
    tile_y=slot//6*512
    y,x=np.mgrid[:496,:w].astype('f')+.5
    x/=w
    y/=496
    noise=rng.normal(size=x.shape).astype('f')
    def grain(a,b):
        q=blur(noise,(a,b))
        return q/q.std()
    cloud=grain(13,9)
    fibre=grain(11,.6)
    wood=cloud*3+fibre*4+noise*2+2*np.sin(x*w*1.6+cloud*2)
    a=np.zeros((*x.shape,7),'f')
    rgb=a[:,:,:3]
    height,rough,metal,ao=a[:,:,3:].transpose(2,0,1)
    def put(mask,col,h,r=158,m=0,texture=wood):
        rgb[mask]=(np.asarray(col)+np.asarray(texture)[...,None])[mask]
        height[mask]=np.broadcast_to(h,x.shape)[mask]
        rough[mask]=r
        metal[mask]=m
    def box(cx,cy,b,h):
        return np.minimum((b/2-abs(x-cx))*w,(h/2-abs(y-cy))*496)
    def trim(d,col,z,lip=3):
        q=clamp(d/lip)
        put(d>=0,col,z-19*(1-q),texture=wood+15*(1-q)-24*np.exp(-((d-lip-1)/1.1)**2))
    brass=(152,125,83)
    iron=(55,53,49)
    def metalpart(d,col=brass):
        put(d>=0,col,200+14*clamp(d/2),83,116,noise*5+cloud*6+22*np.exp(-d*d/2))
    def stud(cx,cy,r=1.6):
        metalpart(r-np.hypot((x-cx)*w,(y-cy)*496),(174,158,121))
    edge=box(.5,.5,1,1)
    layout=slot
    if slot in (12,13,14):slot=8
    if slot<10:
        # Keep the rooms independent of the glazing bars. Tile the opaque
        # interiors at the same density as the sash, with separate padding.
        if layout<10:
            variant=slot
            # Low frequency gathers, widening under gravity with a quiet hem.
            fall=clamp((y-.075)/.84)
            drape=abs(x-.5) if variant==0 else x
            phase=drape*(1+.095*np.exp(-fall*10))
            pleat=8*np.sin(phase*105)+4*np.sin(phase*157+.6)+3*np.sin(phase*49)
            hem=clamp((.9-y)*130)
            if variant==0:
                fabric=clamp((drape-.053-.045*fall)*230)*hem
                inside=fabric*(77+pleat+cloud*1.1+noise*1.4-8*fall)
            elif variant==1:
                fabric=clamp((.58-.18*fall-x)*170)*hem
                inside=fabric*(82+pleat*.91+cloud*1.2+noise-6*fall)
            elif variant==2:
                inside=clamp((.547-y)*400)*(68+4*np.cos(y*210)-13*(np.sin(y*210)>.87)+noise)
            elif variant==3:
                joint=np.minimum((x*11)%1,1-(x*11)%1)
                inside=45+wood*.74-30*clamp((.085-joint)*19)+21*(abs(y-.67)<.036)
            elif variant==4:
                # Unfurnished room. A return wall catches the light from
                # the opening, with a dark doorway and a narrow reveal.
                corner=.31+.025*y
                wall=clamp((x-corner)*200)
                opening=clamp(box(.725,.593,.232,.553)*.55)
                reveal=clamp((box(.725,.593,.265,.596)+1)*.65)-opening
                light=clamp((.9-y-.29*x)*2.)
                inside=cloud*1.6+7+wall*(15+24*light)-opening*(23+12*light)+reveal*17
                inside-=clamp((y-(.85+.10*abs(x-corner)))*85)*15
                inside+=clamp((.76-y-.32*x)*50)*clamp((y-.15+.12*x)*50)*12
            else:
                inside=5+cloud*2+10*clamp((.9-y)*1.6)
            lighting=clamp((.89-y)*1.6)*8+cloud
            glass=np.array([41,44,45])+(lighting+8*(1-y))[...,None]+inside[...,None]*np.array([1.,.94,.76])
            if variant==3:
                glass=(glass-28)*[1.23,.99,.78]+17
            elif variant==5:
                # A brass cafe rod and scalloped, open-work linen.
                dx=x+.013*np.sin(y*12)
                lace=(y>.445)&(y<.88+.016*np.cos(x*93))&(abs(x-.5)>.02)
                pattern=np.cos(dx*115)*np.sin(y*169)
                scallop=abs(y-.833-.02*np.cos(dx*74))<.009
                glass[lace]+=((47+pleat+18*(pattern>.21)+26*scallop+22*(y<.475))[...,None]*[1,.95,.77])[lace]
                glass[abs(y-.443)<.006]=[108,87,61]
            elif variant in (6,7,8,9):
                still_life(glass,variant,x,y,cloud,noise)
            rooms.paste(Image.fromarray(np.pad(glass.clip(0,255).astype('uint8'),((8,8),(4,8),(0,0)),mode='edge')),(340*(slot%6),512*(slot//6)))
        col=np.array([148,148,148])
        trim(edge,col*.64,125)
        trim(edge-4,col,150)
        def pane(l,t,r,b,arch=False):
            cx=(l+r)/2
            d=box(cx,(b+t)/2,r-l,b-t)
            if arch:
                radius=np.hypot((x-.5)*328,(y-b)*496)
                muntin=np.minimum(abs(radius-63),abs(radius-103))
                spoke=abs(np.sin(np.arctan2(b-y,(x-.5)*.66)*6))*radius/6
                d=np.minimum(d,np.minimum(muntin,spoke)-2.55)
            trim(d+5,col*.86,131,2)
            put(d>0,(102,102,102),58,40+3*np.cos(cx*19+t*67),0,cloud*.65)
        if slot==3:
            # Double hung, eight over eight. The centre bar covers the stile.
            for cy in (.282,.718):
                trim(box(.5,cy,.879,.446),col,146)
                for j in range(4):
                    for k in range(2):
                        l=.088+j*.21+(.009 if j>=2 else 0)
                        t=cy-.191+k*.202
                        pane(l,t,l+.184,t+.181)
            trim(box(.5,.501,.89,.043),col,184)
            metalpart(box(.5,.497,.104,.019))
            for cx in (.18,.82):metalpart(box(cx,.919,.105,.017))
        else:
            top=[.084,.084,.084,0,.303,.084,.468,.321,.084,.078][slot]
            if slot in (4,6,7):
                trim(box(.5,(.05+top)/2,.89,top-.047),col,143)
                if slot==7:pane(.09,.081,.91,.30,True)
                else:
                    for j in range(4):
                        for k in range(2 if slot==6 else 1):
                            l=.09+j*.21
                            t=.084+k*.185
                            pane(l,t,l+.19,t+(.161 if slot==6 else .19))
                trim(box(.5,top-.01,.9,.032),col,166)
            for side in (-1,1):
                cx=.5+side*.222
                trim(box(cx,(.963+top-.025)/2,.438,.988-top),col,139)
                cuts=[[.084,.305,.61,.919],[.084,.31,.919],[.084,.305,.512,.717,.919],[],
                      [top,.919],[top,.919],[top,.919],[top,.919],[top,.505,.919],[top,.38,.666]][slot]
                for t,b in zip(cuts,cuts[1:]):
                    if layout in (8,13,14) and (t>.4)==(layout!=14) and side==(-1 if layout==13 else 1):
                        middle=(t+b)/2
                        for k in range(4):
                            trim(box(cx+(k-1.5)*.093,middle,.09,b-t-.025),[115,94,69],135,1)
                        for yy in (t+.047,b-.047):
                            for xx in (-.132,.132):stud(cx+xx,yy)
                    else:pane(cx-.186,t+.0105,cx+.186,b-.0105)
                if slot==9:
                    d=box(cx,.795,.352,.222)
                    trim(d+5,col,151)
                    trim(d,col*.64,109)
                    trim(d-8,col,156,6)
                for cy in (max(.19,top+.056),.81):
                    metalpart(box(.5+side*.442,cy,.024,.069),iron)
                    stud(.5+side*.442,cy)
            trim(box(.5,(.963+top-.025)/2,.039,.988-top),col,175,2)
            metalpart(box(.505,.552,.031,.087))
            metalpart(box(.529,.553,.085,.014))
            for cy in (.523,.58):stud(.505,cy)
        if slot==8:
            put((rough>110)&(cloud+noise*.57+fibre*.6>2.3-y*.65),(95,79,58),118,204)
    elif 12<=slot<20:
        col=np.array([148,148,148])
        trim(edge,col*.56,125)
        trim(edge-5,col,151)
        def panel(cx,t,b,width):
            d=box(cx,(b+t)/2,width,b-t)
            trim(d+2,col*1.13,160)
            trim(d-4,col*.62,101,2)
            trim(d-9,col*1.12,146,6)
            trim(d-16,col*.96,141,1)
        def grille(cx,cy,width,h,style):
            d=box(cx,cy,width,h)
            trim(d+6,col*.69,124)
            put(d>=0,(54,69,82),55,46,0,cloud*2+10*(1-y))
            dx,dy=(x-cx)*w,(y-cy)*496
            if style==0:
                grid=(abs(dx)<2)|(np.abs(np.cos(dx*.102)+.86*np.cos(dy*.14))<.122)|(abs((dx%38)-19)<1.4)
            elif style==1:
                grid=(abs((dx+12)%24-12)<1.35)|(abs((dy+46)%92-46)<1.35)
                grid|=abs(abs(dx%48-24)+abs(dy%92-46)*.52-23)<1.9
            else:
                grid=(abs(dx)<2)|(abs(abs(dx)-68)<2)
            metalpart(np.where((d>0)&grid,1.,-1.),iron)
        def ring(cx,cy):
            r=np.hypot((x-cx)*w,(y-cy)*496)
            metalpart(9-np.hypot((x-cx)*w,(y-cy+.032)*496))
            metalpart(3.5-abs(r-15))
            stud(cx,cy-.032,4)
        head=[.183,.168,.044,.057,.206][variant]
        if variant in (0,1,4):grille(.5,head/2+.006,.845,head-.063,[0,2,0,0,1][variant])
        trim(box(.5,head,.925,.029),col,172)
        seam=.776 if variant==3 else .5
        for side in (-1,1):
            l,r=(.066,seam) if side<0 else (seam,.934)
            cx=(l+r)/2
            trim(box(cx,(head+.973)/2,r-l-.006,.948-head),col,134)
            if variant==0:
                panel(cx,.245,.557,.326)
                panel(cx,.638,.923,.326)
            elif variant==1:
                grille(cx,.382,.313,.326,1)
                panel(cx,.636,.917,.319)
            elif variant==2:
                for j in range(5):
                    trim(box(l+(j+.5)*(r-l)/5,.507,(r-l)/5-.006,.882),col*(.92+.11*rng.random()),149,2)
                for cy in (.183,.808):
                    metalpart(box(cx,cy,.39,.036),iron)
                    for dx in (-.162,-.073,.073,.162):stud(cx+dx,cy,2.4)
            elif variant==3:
                if side<0:
                    panel(cx,.115,.526,.597)
                    panel(cx,.657,.901,.597)
                else:grille(cx,.52,.094,.745,2)
            else:
                for t in (.246,.416,.626,.79):
                    for dx in (-.093,.093):panel(cx+dx,t,t+.127,.163)
            for cy in (.264,.585,.887):
                metalpart(box(.5+side*.435,cy,.024,.063),iron)
                for e in (-.02,.02):stud(.5+side*.435,cy+e)
        trim(box(seam,(head+.97)/2,.033,.966-head),col*1.16,166)
        if variant in (0,1,3):
            cx=[.284,.284,.28,.345][variant]
            metalpart(box(cx,.595,.246,.052))
            metalpart(box(cx,.595,.197,.025),(39,34,29))
            for xx in (-.108,.108):stud(cx+xx,.595)
        if variant in (2,3,4):ring([0,0,.32,.41,.5][variant],[0,0,.49,.35,.406][variant])
        # 54 by 152 mm escutcheon. The knob itself is geometry only.
        metalpart(box(.565,.597,.036,.058),brass)
        metalpart(2.4-np.hypot((x-.565)*w,(y-.612)*496),(25,23,20))
        metalpart(box(.565,.617,.008,.01),iron)

        trim(box(.5,.981,.99,.035),(149,142,127),139)
        chips=(y>.86)&(y<.961)&(cloud+noise*.63+fibre*.35>2.9-(y-.86)*(25 if variant==2 else 17))
        if variant==2:
            # Fine nicks along the end grain, not a single exposed patch.
            chips=(y>.90)&(y<.959)&(noise+.24*fibre>2.65-17*(y-.90))
            put(chips,(127,116,102),132,164)
        else:
            put(chips,(137,107,79),119,202)
    elif slot in (10,11,20):
        col=np.array([148,148,148])
        trim(edge,col,151)
        if slot==10:
            for j in range(6):
                trim(box((j+.5)/6,.5,.164,.99),col*(.96+.06*np.cos(j*5)),142,1)
            for cy in (.112,.883):trim(box(.5,cy,.981,.085),col,176)
        for cy in (() if slot==10 else (.264,.736)):
            d=box(.5,cy,.76,.411)
            trim(d+4,col*.78,116)
            if slot==11:
                trim(d-3,col*.67,101)
                trim(d-8,col,143,6)
                trim(d-14,col*.92,138,1)
                continue
            lam=((y-cy+.206)*496)%12
            put(d>0,col,97+lam*3,166,0,wood*.75+lam*3-14-38*(lam<2))
        for cy in (.112,.883):
            metalpart(box(.19,cy,.38,.032),iron)
            for xx in (.08,.29):stud(xx,cy)
        metalpart(box(.87,.64,.06,.084),iron)
        metalpart(box(.865,.64,.16,.017),iron)
    elif slot==22:
        # Keep a continuous dressed block. This space was unused in the sheet.
        stone=np.array(Image.open(dock/'stone/stone_basecolor.png').convert('RGB'),float)[:496,:w]
        grey=stone.mean(axis=2)
        grit=blur(grey-blur(grey,3)+noise*12,.56)
        put(edge>=0,(153,149,141),120+grit*.45,203,0,grit*1.6)
    else:
        stone=np.array(Image.open(dock/'stone/stone_basecolor.png').convert('RGB'),float)[:496,:w]
        grey=stone.mean(axis=2)
        grey=grey-blur(grey,3)+noise*10
        put(edge>=0,(153,149,141),120+(grey-grey.mean())*.55,203,0,(grey-grey.mean())*2+noise*6)
        for cy in (.245,.51,.76):
            d=abs(y-cy)*496+noise*.28
            height[:]-=44*clamp(1-d/3)
            rgb[:]*=(1-.43*clamp(1-d/3))[...,None]
        rgb[:]*=(1-.13*clamp((y-.79)*5+cloud*.19))[...,None]
    slot=layout
    height[:]+=wood*.23*(rough>100)
    height[:]=blur(height,.63)
    ao[:]=255*clamp(1-np.maximum(0,blur(height,4)-height)*.013)
    rgb[:]*=(.43+.57*ao/255)[...,None]
    rough[:]+=noise*3+cloud*5
    # Composite one padded section at a time to keep memory independent of sheet area.
    sheet=np.pad(a,((8,8),(4,508-w),(0,0)),mode='edge')
    folder=Path('tiles')/str(slot)
    folder.mkdir(parents=True,exist_ok=True)
    os.chdir(folder)
    out=Path('sources')
    out.mkdir(exist_ok=True)
    for name,q in zip(('basecolor','height','roughness','metallic','ao'),[sheet[:,:,:3],*sheet[:,:,3:].transpose(2,0,1)]):
        Image.fromarray(q.clip(0,255).astype('uint8')).save(out/(name+'.png'))
    recipe=dict(size=512,maps='../../maps',ambient_occlusion='sources/ao.png',height_normal_strength=5.,layers=[dict(name='Joinery',textures='sources',height_normal=0)])
    Path('recipe.json').write_text(json.dumps(recipe))
    def pack(args):
        assert args[1:3]==['pbr','pack-orm']
        Image.merge('RGB',[Image.open(args[args.index('--'+k)+1]) for k in ('ao','roughness','metallic')]).save('packed.png')
    lc.run=pack
    sys.argv=['layer_composite.py','recipe.json','--out','vtd','--vtd','local-pack']
    lc.main()
    r,g,b=Image.open('vtd/normal.png').split()
    maps=[Image.open('vtd/basecolor.png'),Image.merge('RGB',(r,ImageOps.invert(g),b)),Image.open('packed.png')]
    for target,layer in zip(sheets,maps):
        target.paste(layer.crop((0,0,w+8,512)),(left,tile_y))
    os.chdir('../..')

for i in range(23):
    # Keep grain phasing identical on the retained door and granite tiles.
    tile(i)
    if i in (10,11):rng.normal(size=(496,168))
rooms.save('T_OpeningRoom.png')
for sheet,name in zip(sheets,('Color','DX','ORM')):
    sheet.save('T_Opening'+name+'.png')
