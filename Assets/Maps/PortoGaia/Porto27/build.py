"""Build the three tavern levels in Blender. Dimensions in local Unreal cm."""
from pathlib import Path
import math, json, sys, bpy
D = Path(__file__).resolve().parent
ROOT = D.parents[3]
CM = ROOT / 'Assets/Environments/CornerMarket/Architecture'
sys.dont_write_bytecode = True
sys.path.insert(0, str(CM))
import workshop as w
from workshop import block as B, bar, sloped, extrude, section

market = json.loads((CM/'manifest.json').read_text())
dest = '/Game/Pryors/Environments/Interiors/CornerMarket/'
mats = {}
for k in ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic'):
    n = 'Market'+k
    s = market['materials'][n]
    maps = [CM/s[t] for t in ('base','normal','orm')] if 'base' in s else None
    w.material(k,maps,market['projection_cm'][n],s['color'],s.get('emissive'),s.get('glass',False))
    mats[k] = s.get('unreal',dest+'M_CM_Architecture_'+n)
for n,source,scale,tint in [('Wine','white',100,(.25,.04,.055)),('Ochre','wall',300,(1,.68,.26)),('Pane','glass',160,(.29,.34,.37))]:
    w.material(n,source,scale,tint)
    mats[n] = dict(source=source,tint=tint)
S,R,E,I,G,M,V,L,A,F,T,C = ('Granite','Render','Enamel','Iron','Bottle','Fittings','Glass','Diffuser','Canvas','Floor','Roof','Ceramic')
W,O,P = 'Wine','Ochre','Pane'
name = 'SM_Porto27_Tavern'
boxes, props = [], []
def solid(x,X,y,Y,z,Z):
    boxes.append([(x+X)/2,(y+Y)/2,(z+Z)/2,X-x,Y-y,Z-z])
def prop(path,x,y,z,yaw=0,scale=(1,1,1),solid=False):
    props.append(['/Game/Pryors/Environments/'+path,x,y,z,yaw,*scale,solid])
def bottle(x,y,z,a=0):
    prop('Interiors/CornerMarket/SM_MarketBottle',x,y,z,a)
for x in (-718,-125):
    for j,y in enumerate((293,516,708)):
        prop('Interiors/SM_Table',x,y,5,90,(1,1,1),True)
        for side in (-1,1):
            for dx in (-37,37):
                prop('Homes/SM_KitchenStool',x+dx,y+side*(54+((j+dx)%7)),5,side*7,(1,1,.65),True)
        bottle(x+24,y+8,81,20+j*41)
for z in (125,168,211):
    for j in range(13):
        if (j+z)%5:
            bottle(-676+j*14,1029,z,13*j)
for x in (-634,-620,-301):
    bottle(x,826,115)
for x in (-647,-555,-250):
    prop('Homes/SM_KitchenStool',x,759,5,0,(1,1,1),True)

def facade(lod):
    section('Foundations')
    B(S,-1042,1042,2,1982,-56,3)
    B(F,-874,32,104,1063,3,5)
    B(S,-534,-306,2,105,3,5)
    B(O,-1042,-870,94,1982,3,342)
    B(O,30,1042,94,1982,3,342)
    B(R,-870,30,1060,1982,3,342)
    for x,X in [(-870,-716),(-538,-523),(-317,-302),(-124,30)]:
        B(S,x,X,94,115,3,342)
    B(O,-870,30,94,115,275,342)
    for x,X in [(-716,-538),(-302,-124)]:
        B(W,x,X,98,112,3,64)
        B(V,x,X,102,104,64,275)
        for a in (x+3,(x+X)/2,X-3):
            B(W,a-3,a+3,95,115,61,275)
        for z in (64,220,269):
            B(W,x,X,93,115,z,z+6)
        for a in (x+45,X-45):
            B(I,a-38,a+38,94,98,10,57)
            B(W,a-35,a+35,92,95,13,54)
    for x in (-529,-311):
        B(W,x-6,x+6,91,118,5,279)
    B(W,-535,-305,91,118,263,276)
    B(V,-523,-317,102,105,249,263)
    B(W,-523,-317,95,114,243,249)
    if not lod:
        for x in (-521,-319):
            B(W,x-2,x+2,116,216,5,58)
            for y in (119,212):
                B(W,x-3,x+3,y-4,y+4,58,242)
            B(W,x-3,x+3,116,216,233,242)
            B(V,x-1,x+1,123,208,58,233)
            bar(M,(x,201,101),(x,201,123),2)
    section('Porch')
    sloped(A,-740,-100,24,94,277,309,5)
    B(A,-740,-100,22,26,260,278)
    for x in (-733,-107):
        bar(I,(x,25,273),(x,94,315),1.8)
        bar(I,(x,25,273),(x,92,242),1.4)
    # Enamel hanging sign with a stemmed glass and grapes in relief.
    B(I,-852,-846,12,95,264,271)
    for y in (27,71):
        B(I,-851,-847,y-1,y+1,248,264)
    B(W,-853,-845,16,82,185,249,2)
    for x in (-854,-844):
        B(E,x-1,x+1,20,78,189,245)
        extrude(
                [(x-1.6,29,239),(x-1.6,57,239),(x-1.6,52,219),(x-1.6,43,214),(x-1.6,34,219)],
                [(x+1.6,29,239),(x+1.6,57,239),(x+1.6,52,219),(x+1.6,43,214),(x+1.6,34,219)],W)
        B(W,x-1.7,x+1.7,41,45,199,217)
        B(W,x-1.7,x+1.7,33,53,197,200)
        for y,z in [(60,215),(69,215),(64,206)]:
            bar(G,(x-1.8,y,z),(x+1.8,y,z),4,8)
    section('Upper floors')
    B(O,-1042,1042,94,1982,342,1395)
    for y,z in [(94,341),(1982,341)]:
        B(S,-1047,1047,y-8,y+8,z,z+15)
    for x in (-1025,90,1025):
        B(S,x-17,x+17,78,95,3,1395)
        for z in (6,300,1356):
            B(S,x-21,x+21,69,96,z,z+28)
    for k in range(3):
        z=385+335*k
        for j,x in enumerate((-855,-565,-275,15,305,595,885)):
            for y,d in [(94,-1),(1982,1)]:
                if d==1 and lod==2: continue
                def panel(m,a,b,h,H,t):
                    B(m,x+a,x+b,y,y+d*t,z+h,z+H)
                panel(S,-76,76,0,208,7)
                panel(I,-64,64,8,198,10)
                panel(P,-58,58,14,192,11)
                panel(E,-3,3,12,196,13)
                panel(E,-60,60,143,148,13)
                panel(S,-83,83,-8,3,11 if d>0 else 31)
                if d<0 and lod<2:
                    panel(S,-80,80,203,215,16)
                    for side in (-1,1):
                        if (j+k*3+side)%5<2:
                            a=side*(88 if (j+k)%3 else 32)
                            panel(G,a-27,a+27,10,198,19)
                            if not lod:
                                for h in (24,169):
                                    panel(I,a-26,a+26,h,h+5,21)
    # Both gables overlook open lanes. Keep every reveal inside the lot.
    for sign in (-1,1):
        def wall(mat,y,z,width,height,depth):
            B(mat,sign*1042,sign*(1042+depth),y-width/2,y+width/2,z,z+height)
        wall(S,1038,3,1888,72,3)
        for y in (190,1888):
            wall(I,y,6,9,1364,6)
            if not lod:
                for h in (118,413,748,1083):
                    wall(M,y,h,13,6,7)
        for j,y in enumerate((346,686,1026,1366,1706)):
            wall(S,y,148,182,88,3)
            wall(I,y,154,168,75,4)
            if lod==0:
                for dy in range(-72,73,18):
                    wall(M,y+dy,154,3,75,5)
            for k in range(3):
                z=385+335*k
                wall(S,y,z,154,206,2)
                wall(P,y,z+10,134,182,3)
                if lod<2:
                    wall(I,y,z+10,5,182,4)
                    wall(I,y,z+143,134,5,4)
                    wall(S,y,z-6,165,11,7)
                    if (k+j+sign)%3==0:
                        wall(G,y+32,z+9,65,186,5)
        wall(S,1034,1472,112,83,3)
        wall(I,1034,1479,98,68,4)
        for y in range(995,1078,16):
            wall(M,y,1479,3,68,5)
    B(S,-1042,1042,1982,1986,4,77)
    for x in range(-895,930,300):
        B(S,x-84,x+84,1982,1987,116,211)
        B(I,x-78,x+78,1987,1989,124,202)
        if not lod:
            for a in range(-70,72,17):
                B(M,x+a-1.6,x+a+1.6,1989,1992,124,202)
    for x,X in [(-959,101),(211,994)]:
        B(S,x,X,6,97,346,363)
        for z in (374,455):
            B(I,x,X,9,14,z,z+5)
            for a in (x,X):
                B(I,a-2,a+2,9,94,z,z+5)
        for a in range(x,X,17 if lod<2 else 42):
            B(I,a-1.5,a+1.5,10,13,363,455)
            if not lod and (a-x)%34==0:
                B(I,a-3,a+3,8,15,395,406)
    for x in (296,562,829):
        B(S,x-85,x+85,75,95,0,285)
        B(W,x-70,x+70,69,77,5,272)
        B(P,x-64,x+64,66,70,211,266)
        for a in (-35,35):
            for z in (15,113):
                B(I,x+a-31,x+a+31,65,70,z,z+90)
                B(W,x+a-27,x+a+27,62,66,z+4,z+86)
        B(M,x-8,x+8,55,66,98,102)
    B(S,-1046,1046,64,1993,1371,1395)
    def gable(x):
        return [(x,74,1395),(x,1034,1690),(x,1994,1395)]
    extrude(gable(-1042),gable(1042),R)
    for y in (74,1994):
        sloped(T,-1047,1047,y,1034,1411,1706,17)
    bar(T,(-1047,1034,1704),(1047,1034,1704),10)
    for x in (-927,775):
        B(R,x-33,x+33,680,747,1570,1770)
        B(S,x-39,x+39,674,753,1760,1775)
        for a in (-17,17):
            bar(T,(x+a,712,1775),(x+a,712,1801),12)

def room(lod):
    section('Dining room')
    B(R,-870,30,115,1060,331,342)
    for x in (-870,26):
        B(C,x,x+4,115,1060,5,144)
        B(G,x-1,x+5,115,1060,142,149)
        B(S,x-1,x+5,115,1060,5,17)
    for y in (133,323,515,707,891,1039):
        B(I,-870,30,y-9,y+9,309,331)
    for x in (-645,-215):
        for y in (323,707):
            bar(I,(x,y,265),(x,y,311),1.2)
            rings = [[(x+r*math.cos(i*math.tau/12),y+r*math.sin(i*math.tau/12),z) for i in range(12)] for r,z in [(6,270),(23,241)]]
            extrude(*rings,E)
            bar(L,(x,y,238),(x,y,241),21,12)
    B(S,-738,-133,805,868,5,108,3)
    B(I,-743,-128,799,873,108,111,3)
    B(E,-744,-127,797,875,111,115,3)
    B(I,-738,-133,801,806,5,18)
    B(C,-740,-120,1054,1060,5,270)
    for z in (120,163,206):
        B(G,-705,-460,1018,1057,z,z+5)
    for x in (-710,-460):
        B(G,x,x+5,1018,1057,101,261)
    B(G,-708,-455,1018,1057,257,262)
    B(S,-735,-130,988,1056,5,94)
    B(M,-740,-126,985,1058,94,99)
    for x in range(-697,-148,93):
        B(G,x-41,x+41,983,989,17,88)
        B(M,x-15,x+15,978,985,75,79)
    if lod: return
    # Fixed glass pastry case, two shelves with ceramic dishes.
    for x in (-418,-325):
        for y in (805,855):
            B(M,x-2,x+2,y-2,y+2,115,196)
    for z in (117,154,192):
        B(M,-422,-321,801,859,z,z+4)
    B(V,-417,-326,804,806,120,193)
    for z in (121,158):
        for x in (-395,-349):
            bar(E,(x,829,z),(x,829,z+3),17,12)
            for i in (-8,0,8):
                bar(A,(x+i,820,z+7),(x+i,838,z+7),4,8)
    # Framed ceramic panels, timber trim, inset dado, exposed water risers.
    for y in (285,510,732):
        B(I,21,27,y-57,y+57,167,251)
        B(E,19,22,y-51,y+51,173,245)
        B(C,17,20,y-43,y+43,181,237)
        B(I,-869,-862,y-42,y+42,176,242)
        B(A,-863,-861,y-38,y+38,180,238)
    for x in (-796,-64):
        bar(M,(x,1047,6),(x,1047,330),3)
    for x in (-549,-522):
        bar(M,(x,831,115),(x,831,158),3)
        bar(M,(x,831,156),(x,811,156),3)
        bar(I,(x,826,158),(x,826,169),2.5)
    for x in (-718,-125):
        for y in (293,516,708):
            for a,b in [(-31,-22),(31,22)]:
                B(A,x+a-21,x+a+21,y+b-14,y+b+14,81,81.4)
                bar(E,(x+a,y+b,81.4),(x+a,y+b,83),11,12)
                B(M,x+a+14,x+a+15.4,y+b-9,y+b+9,81.5,82)

solid(-1042,1042,2,1982,-56,5)
solid(-1042,-870,94,1982,5,342)
solid(30,1042,94,1982,5,342)
solid(-870,30,1060,1982,5,342)
solid(-870,-523,94,115,5,331)
solid(-317,30,94,115,5,331)
solid(-523,-317,94,115,243,331)
solid(-1042,1042,94,1982,331,1395)
solid(-744,-127,797,875,5,115)
solid(-740,-126,985,1058,5,99)
solid(-422,-321,801,859,115,196)
for x,X in [(-959,101),(211,994)]:
    solid(x,X,6,94,346,363)
    solid(x,X,9,14,363,459)
triangles=[]
for lod in range(3):
    w.parts.clear()
    facade(lod)
    if lod<2: room(lod)
    obj=w.mesh(name if not lod else name+'_LOD'+str(lod),[p for group in w.parts.values() for p in group])
    w.select([obj])
    if not lod:
        bpy.ops.wm.save_as_mainfile(filepath=str(D/'Tavern.blend'),compress=True)
    if not lod:
        def pitch(x):
            return [(x,74,1395),(x,1034,1706),(x,1994,1395)]
        extrude(pitch(-1042),pitch(1042),None,'roof')
        roof = w.mesh('UCX_'+name+'_00',[w.solids[0][1]],False)
        w.select([obj,roof])
    triangles.append(len(obj.data.loop_triangles))
    bpy.ops.export_scene.fbx(filepath=str(D/(obj.name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,bake_anim=False,mesh_smooth_type='FACE',path_mode='STRIP')
(D/'manifest.json').write_text(json.dumps(dict(materials=mats,boxes=boxes,triangles=triangles),indent=2))
(D/'placements.json').write_text(json.dumps(props,indent=2))
print('TAVERN',triangles,len(props))



