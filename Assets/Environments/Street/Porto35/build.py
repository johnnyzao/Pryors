"""Build the four static Porto pieces with Blender 4.5 in background mode."""
import sys,json,random,bpy
from pathlib import Path
from math import pi,cos,sin,sqrt
from mathutils import Matrix
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'StreetLamp/final'))
from street_kit import Street
random.seed(35)
def build(l):
    m=k.mesh()
    def bar(x,y,z,d,w,h,r,c=0,T=None):
        k.bar(m,(x,y-w/2,z),(x,y+w/2,z),(d,h),r,chamfer=c if not l else 0,turn=T,ppm=9000)
    def lat(rings,n,r,T=None):
        k.lathe(m,(0,0),rings,n,r,T,phase=.5 if n in (4,6) else 0,soft=15)
    def disc(x,y,z,r,reg,T,n):
        M=T@Matrix.Translation((x,y,z))@Matrix.Rotation(pi/2,4,'Y')
        lat([(r,0),(r,2),(0,2)],n,reg,M)
    if name=='Corujeira':
        bar(0,0,40,49,248,13,'stone',1.8)
        for y in (-99,0,99):k.bar(m,(0,y-13,16.75),(0,y+13,16.75),(39,33.5),'foot',chamfer=1 if not l else 0,sides='fk' if l==2 else 'tbfk')
    if name=='Cathedral':
        rings=[(18,0),(18,9),(15,11),(17,14),(12,18),(9,40),(12,44),(9,50),(7,97),(9,100),(7,104),(6,174),(8,177),(6,181),(5,247),(7,250),(5,253),(5,269),(15,274)]
        if l:rings=[rings[i] for i in ([0,1,4,5,6,7,9,10,14,17,18] if l==1 else [0,1,5,7,14,17,18])]
        lat(rings,[8,6,5][l],['flute' if b[1]-a[1]>30 else 'iron' for a,b in zip(rings,rings[1:])])
        lat([(0,274),(22,274),(22,278),(29,316),(33,316),(33,319),(12,327),(0,328)],4,['iron','iron','light','iron','iron','iron','iron'])
        lat([(5,327),(3,332),(5,334),(0,341)],6 if not l else 4,'iron')
        for s in (-1,1):
            for t in (-1,1):
                k.pipe(m,(s*15,t*15,277),(s*20,t*20,317),1.6,1.9,4,'iron')
            if l<2:
                p=[(4,251),(9,264),(17,271),(21,269),(21,264),(20,261),(19,263)]
                if l:p=p[:3]
                for a,b in zip(p,p[1:]):k.pipe(m,(0,s*a[0],a[1]),(0,s*b[0],b[1]),1.45,1.45,4,'iron')
    if name=='Pedro':
        if not l:
            for i in range(6):
                edges=[-83,-36,24,83] if i%2 else [-83,-57,-3,51,83]
                for a,b in zip(edges,edges[1:]):bar(-23,(a+b)/2,14.4+i*28,36,b-a-.1,27.9,'foot' if not i else 'stone',.38)
        else:bar(-23,0,84.25,36,166,167.5,'stone')
        bar(-23,0,5,41,173,10,'foot',.8)
        bar(-23,0,171,42,174,6,'stone',.8)
        bar(-23,0,178,48,182,8,'stone',1.2)
        bar(22,0,7.6,57,111,14.8,'foot',.7)
        bar(45,0,28,10,110,26,'foot',.8)
        for s in (-1,1):bar(17,s*49.7,28,46,10,26,'foot',.7)
        bar(-4.85,0,57,.4,42,81,'wet')
        disc(-5,0,110,32,'flower',Matrix.Identity(4),[32,16,10][l])
        disc(-3,0,110,8,'brass',Matrix.Identity(4),[14,8,6][l])
        path=[(-2,110),(13,110),(19,108),(22,103),(22,98)]
        for a,b in zip(path,path[1:]):k.pipe(m,(a[0],0,a[1]),(b[0],0,b[1]),3,3,[10,6,4][l],'brass')
        k.pipe(m,(22,0,97),(22,0,100),3.7,3.7,8,'brass',True)
    if name=='Carlos':
        lat([(125,0),(125,16),(118,18),(118,207),(136,209),(136,215),(0,215)],6,['foot','stone','paint','paint','paint','paint'])
        for i in range(6):
            T=Matrix.Rotation(i*pi/3,4,'Z')
            def b(x,y,z,d,w,h,r,c=0):bar(x,y,z,d,w,h,r,c,T)
            for y in ([-37,0,37] if l<2 else [0]):b(102.5,y,57,1.5,34 if l<2 else 105,67,'panel')
            b(104,0,151,2,104,99,'glass')
            for s in (-1,1):
                if s==1:b(102,s*58.8,112.3,8,8,191.3,'cream')
                if not l:b(106.35,s*18,178,2,2,44,'cream')
            if l<2:b(106.5,0,156,3,106,4,'cream')
            b(106,0,99,19,108,5,'cream',.5)
            if not l:
                for s in (-1,1):b(109,s*42,92,9,4,9,'paint')
            A=(118,-68,215);B=(118,68,215);C=(118,0,285);H=(0,0,301)
            def tri(pts,r):
                x,y,w,h=k.regions[r]
                k.add(m,pts,[(x,y+h),(x+w,y+h),(x+w/2,y)],turn=T)
            tri([A,B,C],'paint')
            tri([A,C,H],'tile')
            tri([C,B,H],'tile')
            for a in (A,B):
                sg=1 if a==B else -1
                k.quad(m,(121,sg*68,215),(121,sg*3,285),(121,sg*3,277),(121,sg*61,215),'cream',turn=T) if sg<0 else k.quad(m,(121,sg*3,285),(121,sg*68,215),(121,sg*61,215),(121,sg*3,277),'cream',turn=T)
            if l<2:
                disc(118,0,238,13,'cream',T,16 if not l else 6)
                disc(120,0,238,10,'vent',T,16 if not l else 6)
            if l==2 and i in (0,3):disc(118,0,238,12,'cream',T@Matrix.Translation((2,0,0)),4)
            if not l:lat([(3,284),(1,288),(3,292),(0,299)],6,'cream',T@Matrix.Translation((118,0,0)))
    return {'Body':(m,(0,0,0))}
for name,limit,boxes in [
 ('Corujeira',600,[(0,0,23,49,248,46)]),
 ('Cathedral',600,[(0,0,132,26,26,264),(0,0,298,39,39,55)]),
 ('Pedro',1200,[(-23,0,91,40,170,182),(23,0,20,54,110,40)]),
 ('Carlos',2500,[(0,0,108,211,142,216),(0,0,108,150,206,216),(0,0,238,166,166,48)])]:
    ID='Porto'+name
    folder=D/ID
    folder.mkdir(exist_ok=True)
    spec=dict(id=ID,title=name,family='Porto35',sheet='..',atlas=1024,content='Interiors/Porto35',mount='floor',budget=limit,moves={},meshes={'':dict(collision=[dict(centre_cm=b[:3],size_cm=b[3:]) for b in boxes])})
    file=folder/'prop.json'
    file.write_text(json.dumps(spec))
    k=Street(str(file))
    k.finish(build)
    a,b,c=json.loads((folder/'report.json').read_text())['LOD0']['size_cm']
    spec['size_cm']=[b,a,c]
    file.write_text(json.dumps(spec,indent=2))
    exec((D.parents[3]/'.agents/skills/pryors-decor/scripts/export_prop.py').read_text(),{'__name__':'__main__'})




