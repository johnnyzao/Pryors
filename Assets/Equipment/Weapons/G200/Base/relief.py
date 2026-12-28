"""G-200. Second surface pass on a copy of the archived UV and mesh.
All distances below are in the local coordinates of the approved drawing.
Restrict writes to the selected metal charts and their padding.
"""
from paint import W,cv2,json,np,ss,bleed,blur,noise,sheet,field,distline,stroke,pattern,raised,band,layers
from pathlib import Path
import hashlib,sys
BASE=W.parents[1]/'G200'
SIZE=2048
def selected(name):
    return name in {'socket','casing','lid','ridge','rear','cuff','post','pipe','tip'} or name.startswith(('boss','lidStud','socketUpper','socketLower','postPin','hinge','cuffPin','rearPin','bridge','face','crown','fold','shoe'))
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def control():
    assert not (W/'READY.txt').exists()
    assert W.parent.name=='DetailPass' and W.name=='G200' and W.resolve()!=BASE.resolve()
    checks=json.loads((W/'control/checksums.json').read_text())
    for k in ('levels.npz','uv.json','box.json','base.blend'):
        assert digest(W/k)==checks[k]==digest(BASE/k)
    for k,v in checks.items():
        if k.startswith('textures'):assert digest(BASE/k)==v
    assert digest(BASE/'bake/contact.npy')==digest(W/'bake/contact.npy')

# Linear reflectance, roughness and fraction of bare metal.
finishes={
    'coat':(.031,.505,.02), 'cap':(.042,.445,.18), 'oxide':(.023,.565,.14),
    'blued':(.063,.385,.74), 'black':(.031,.455,.66), 'iron':(.111,.365,.89),
    'bright':(.179,.31,1.), 'anodised':(.045,.375,.42), 'recess':(.014,.63,.24)}
boss=[(710,417,12),(775,462,8),(826,420,7),(926,420,7),(1078,475,14),(1147,481,8),(1203,422,13),(1402,421,11),(1530,398,8)]
stud=[(718,343,9),(844,342,9),(1385,344,9),(1494,345,9)]
pins={'socketUpper':(633,383,10),'socketLower':(635,464,8),'rearPin':(743,293,9),'cuffPin':(2039,410,11),'postPin':(2092,387,16),'hinge':(2072,491,18)}
pins.update({'boss%d_'%i:b for i,b in enumerate(boss)})
pins.update({'lidStud%d_'%i:b for i,b in enumerate(stud)})
def surface(name,key,p,n,ao,edge,dock):
    x=870+22*p[:,0];y=630-22*p[:,2];t=22*p[:,1]
    F=ss(.53,.87,abs(n[:,1]));z=np.zeros_like(x)
    mat='coat'
    if name in ('socket','ridge','post','rear') or name.startswith('fold'):mat='cap'
    if name=='lid':mat='cap'
    if name.startswith('face'):mat='oxide'
    if name in ('cuff','tip') or name.startswith(('bridge','shoe')):mat='blued'
    if name.startswith(('crown','pipe')):mat='iron'
    if name in ('crown1','crown3'):mat='bright'
    if name=='pipe':mat='blued'
    pin=next((k for k in pins if name.startswith(k)),None)
    if pin:mat='iron' if pin in ('boss0_','boss4_','boss6_','postPin','hinge','lidStud0_','lidStud3_') else 'blued'
    c,r,m=[z+v for v in finishes[mat]]
    h=z.copy();occ=z+1.;w=z.copy();rub=z.copy()
    # Coating, tooling and abrasion have separate scales. Noise can break a rim but cannot create a chip away from it.
    fine=noise(p,.15,4);short=noise(p,.51,17);mid=noise(p,1.9,1);slow=noise(p,6.1,14)
    tooth=ss(-.28,.84,.48*short+.34*fine+.42*mid)
    hair=ss(-.55,1.03,.54*short+.26*fine+.50*slow)
    # Protect the long, recessed runs. Only short rubs coincide with the visible returns.
    contact=ss(.06,.91,.46*mid+.32*short+.19*slow+.13*fine)
    def near(cx,cy,dx,dy):
        return ss(1.,.12,((x-cx)/dx)**2+((y-cy)/dy)**2)
    reach=z.copy()
    if name=='casing':
        for loc in [(690,476,21,14),(780,508,22,12),(1129,525,34,11),(903,484,40,13),(1069,461,18,8),(1106,435,23,9)]:
            reach=np.maximum(reach,near(*loc))
    if name=='lid':
        for loc in [(739,366,21,7),(933,369,27,6),(1235,362,14,7),(1499,363,21,10),(991 if t.mean()<0 else 1232,340,56,17)]:
            reach=np.maximum(reach,near(*loc))
    gate=np.clip(.035+.84*contact+.83*reach,0,1)
    dull=z.copy()
    def finish(q,kind):
        nonlocal c,r,m
        color,rough,metal=finishes[kind]
        c=c*(1-q)+color*q;r=r*(1-q)+rough*q;m=m*(1-q)+metal*q
    def shade(q):
        nonlocal occ
        occ*=1-np.clip(q,0,.92)
    def wear(q):
        nonlocal w
        w=np.maximum(w,q)
    def burnish(q):
        nonlocal rub
        rub=np.maximum(rub,q)
    def poly(pts):return field(x,y,pts)
    def oval(a,b,r):return r-distline(x,y,a,b)[0]
    def circle(a,b,r):return r-np.hypot(x-a,y-b)
    def step(d,depth,kind=None,lip=.45,width=2.7,power=1.,mask=1.,base=None):
        # A rounded bevel, narrow gasket and broken outer burnish. There is no directional lighting in base colour.
        nonlocal h,occ,w,rub,dull
        f=F*mask;q=raised(d,width)*f
        rim=band(d+(1.65 if depth>0 else -1.65),1.22)*f
        # A continuous overlying fitting conceals the sheet pressing beneath it.
        if base is not None:
            h=h*(1-q)+base*q
            occ=occ*(1-q)+q
            w*=1-q
            rub*=1-q
            dull*=1-q
        h+=depth*q-.53*rim
        if kind:finish(raised(d,1.2)*f,kind)
        shade(power*(.48*rim+(.12 if depth<0 else .015)*q+.16*ss(5.5,.4,abs(d+(1 if depth>0 else -1)))*f))
        side=d-(1.4 if depth>0 else -1.4)
        wear(lip*band(side+.52*fine,1.15)*f*tooth*gate)
        burnish(ss(4.5,.8,abs(side))*f*hair*gate)
        dull=np.maximum(dull,ss(width+1.4,.48,abs(d))*f*(1.-gate))
    def bead(points,width,height,edge_wear=.28,mask=1.):
        nonlocal h
        line=stroke(x,y,points,width)*F*mask
        h+=height*line
        if height<0:shade(.48*line)
        else:wear(edge_wear*line*hair*gate)
        return line
    def scratch(a,b,amp=.58,width=.78):
        nonlocal h
        dist,s=distline(x,y,a,b)
        q=F*raised(width+.24*short-dist,.88)*(.52+.48*tooth)
        wear(amp*q);h-=.64*q
    def seat(a,b,R,dark=False):
        nonlocal h
        d=circle(a,b,R)
        step(d,1.74,'black' if dark else 'oxide',.24,2.25,.78)
        shade(.53*band(d-3.25,1.2)*F)
        h-=F*band(d-3.25,1.15)*.65
        burnish(F*band(d-1.6,1.25)*gate*.45)
    if name=='casing':
        # The two original stampings. Preserve their outline while letting the lower fitting cross one end.
        upper=poly([(766,405),(1139,405),(1115,436),(765,436),(750,420)])
        lower=poly([(809,475),(820,461),(1036,461),(1013,493),(824,493)])
        step(upper,-3.35,'oxide',.42,3.8)
        step(lower,-3.16,'oxide',.37,3.6)
        step(oval((966,420),(1098,420),5.35),-1.82,'black',.27,2.2)
        bead([(784,447),(955,447),(966,443)],1.42,.96,.2)
        bead([(682,388),(682,478),(755,478),(805,515),(1171,515),(1229,465)],1.75,-1.62)
        # Rear corner wrap, rounded shoulder, stepped washer. The small heads sit in their original positions.
        d=poly([(667,375),(703,375),(703,390),(726,402),(730,430),(708,449),(708,468),(699,480),(668,480)])
        step(d,4.4,'blued',.45,base=0.)
        seat(710,417,17.4)
        step(oval((691,392),(691,449),3.7),1.65,'iron',.31,1.96)
        for i in [1,2,3,5,8]:
            a,b,R=boss[i];seat(a,b,R+3.45,True)
        # Formed return at the bottom, flush with the grip line.
        step(poly([(668,481),(759,481),(807,516),(1159,516),(1174,514),(1160,528),(802,528),(755,493),(668,493)]),2.85,'anodised',.44,2.45)
        # Overlapping pressings converge at the existing large pin. Broken edge across the return catches handling wear.
        side=t.mean()<0
        if side:
            arm=[(871,471),(876,468),(964,468),(1041,448),(1079,447),(1093,452),(1105,466),(1106,485),(1094,499),(1075,502),(1029,481),(975,494),(889,494),(876,489)]
            step(poly(arm),4.33,'black',.59,2.75,base=0.)
            step(poly([(889,476),(964,476),(1035,458),(1063,459),(1057,472),(972,488),(889,488)]),3.35,'iron',.49,2.55)
            step(oval((890,481),(933,481),10.75),3.95,'blued',.72,2.75,base=6.9)
            q=band((x-896+3.3)%6.6-3.3,1.33)*raised(oval((894,481),(930,481),6.1),1.9)*F
            h+=q*1.83;burnish(.82*q)
            scratch((1014,466),(1037,461),.57)
        else:
            step(poly([(1021,458),(1059,449),(1085,449),(1103,461),(1107,477),(1100,495),(1088,501),(1026,501),(1005,486)]),4.15,'blued',.47,base=0.)
            step(oval((836,477),(943,477),7.25),2.72,'black',.36)
            step(oval((995,416),(1087,416),9.2),4.,'anodised',.56,base=-2.8)
            bead([(1008,416),(1074,416)],1.82,1.6,.36)
        seat(1078,475,21.5)
        for a,b in [((1063,490),(1054,485)),((1080,490),(1092,484)),((722,407),(729,418)),((858,389),(918,392)),((1125,516),(1145,515)),((811,525),(837,525)),((836,527),(860,526))]:scratch(a,b)
        bead([(1513,380),(1513,475),(1491,497)],1.7,-2.)
        # Deliberately sparse witness dents along the exposed lower lip.
        for a,b,rad in [(762,491,4),(807,525,6),(1134,524,4),(1114,437,3)]:
            wear(raised(circle(a,b,rad)+fine*1.32,1.)*F*hair*.73)
    if name=='lid':
        # Return the narrow side straps across the visible crown of the cover.
        top=ss(.67,.96,n[:,2])*raised(284-y,2.1)
        for a in (913,1110,1349):
            d=7.6-abs(x-a-7.)
            q=raised(d,2.5)*top
            finish(q,'blued')
            h+=2.32*q
            shade(.47*band(d+1.75,1.3)*top)
            wear(band(d-1.,1.1)*top*gate*.28)
        seam=band(abs(t)-51,1.48)*raised(np.minimum(x-885,1350-x),1.6)*top
        h-=seam*1.35;shade(.34*seam)
        d=poly([(914,326),(1328,326),(1358,353),(885,353)])
        step(d,-4.05,'black',.46,3.2)
        # Inner runner on the floor of the recess, retained edge and a short knurled pad.
        step(poly([(930,333),(1309,333),(1322,345),(917,345)]),2.7,'blued',.34,2.7)
        offset=0 if t.mean()<0 else 241
        d=oval((971+offset,339.5),(1046+offset,339.5),12.8)
        step(d,4.35,'iron',.58,2.6,base=-1.85)
        inside=oval((977+offset,339.5),(1041+offset,339.5),7.1)
        step(inside,-1.3,'black',.28,1.64,.72)
        dots=np.hypot((x-offset+.5*(np.rint((y-339.5)/5)%2)*5.45)%5.45-2.725,(y-337.)%5.-2.5)
        q=raised(1.43-dots,.84)*raised(inside-.55,1.3)*F
        h+=1.69*q;burnish(q)
        stripe=poly([(688,357),(832,357),(852,361),(1414,361),(1431,357),(1517,357),(1517,370),(688,370)])
        step(stripe,2.78,'blued',.49,2.41)
        step(poly([(688,315),(733,315),(744,324),(768,324),(768,357),(695,357)]),3.89,'oxide',.39,2.51)
        bead([(761,330),(761,350)],1.28,1.56)
        for a,b,R in stud:seat(a,b,R+4.5,a in (844,1385))
        bead([(782,336),(814,336)],1.8,-1.32)
        bead([(782,344),(814,344)],1.8,-1.32)
        for a,b in [((721,365),(751,366)),((866,370),(940,369)),((1197,364),(1222,364)),((1231,364),(1239,365)),((1417,360),(1436,357))]:scratch(a,b,.54)
    if name=='ridge':
        step(poly([(861,306),(881,289),(1343,289),(1424,305)]),2.53,'blued',.45,2.64)
        bead([(894,303),(1332,303)],1.45,-1.12)
        for a in (913,1110,1349):
            step(poly([(a,283),(a+15,283),(a+20,311),(a+4,311)]),3.22,'iron',.48,2.62,base=1.25)
        scratch((931,298),(979,294));scratch((883,285),(904,285),.58)
    if name.startswith('face'):
        # Front return on the existing raised ear. Strap and binding below are untouched.
        step(poly([(1151,444),(1179,397),(1252,397),(1265,411),(1361,411),(1375,397),(1458,397),(1458,447)]),4.,'cap',.43,2.82)
        step(oval((1254,427),(1346,427),10.3),-3.6,'black',.39,2.72)
        step(oval((1286,427),(1342,427),5.5),2.6,'iron',.38,1.86)
        seat(1203,422,18.3,True);seat(1402,421,15.2)
        scratch((1177,398),(1219,397),.47)
    if name.startswith('bridge'):
        step(oval((1477,394),(1477,443),19.),4.88,'black',.57)
        step(oval((1477,403),(1477,436),13.1),3.55,'iron',.5)
        q=raised(oval((1477,406),(1477,433),10.5),1.15)*pattern(y-405,6.35,1.26)*F
        h+=2.06*q;burnish(q)
    if name=='socket':
        step(poly([(612,372),(630,358),(651,358),(652,482),(625,482),(612,472)]),2.87,'oxide',.41)
        bead([(626,404),(626,443)],2.14,-1.75)
        for a,b,R in [pins['socketUpper'],pins['socketLower']]:seat(a,b,R+4.6)
    if name=='rear':
        seat(743,293,13.2)
        step(oval((794,289),(834,289),5.3),-2.1,'black',.25)
    if name.startswith('fold'):
        step(poly([(1716,522),(2014,501),(2035,488),(2056,488),(2040,518),(1716,545)]),-3.22,'oxide',.41,3.45)
        bead([(1736,535),(2014,515)],2.2,1.98,.43)
        seat(2072,491,25.)
        scratch((1745,512),(1892,501),.51)
    if name.startswith('shoe'):
        step(poly([(1647,522),(1666,513),(1702,512),(1708,548),(1660,556),(1648,548)]),3.5,'black',.44)
        q=pattern(x-.21*y,8.5,1.72)*raised(oval((1668,534),(1691,534),12.2),1.34)*F
        h+=q*1.82;burnish(q)
    if name=='post':
        seat(2092,387,23.5)
        step(oval((2091,353),(2091,418),29.5),1.87,None,.24,2.8)
        step(oval((2076,430),(2108,430),5.55),-2.7,'oxide',.25)
    if name=='cuff':seat(2039,410,15.7)
    if pin:
        a,b,R=pins[pin];u=x-a;v=y-b
        if key.endswith('/cap1'):
            if pin in ('boss4_','boss6_','hinge','postPin','cuffPin','lidStud0_','socketUpper'):
                # Rolled recess on the broad caps. A dark inner finish is independent of the contact term.
                D=R*.36-np.maximum(abs(u),.5*abs(u)+.866*abs(v))
                step(D,-3.3,'recess',.72,1.73,1.18)
            elif pin in ('boss0_','boss7_','lidStud3_','lidStud1_','rearPin','socketLower'):
                D=oval((a-.49*R,b+.17*R),(a+.49*R,b-.17*R),1.74)
                step(D,-2.61,'recess',.53,1.29)
            else:burnish(.3*F)
        wear(.36*edge*tooth*F)
    if name.startswith('crown') or name=='pipe':
        bands={'pipe':(2204,2342),'crown0':(2133,2159),'crown1':(2181,),'crown2':(2362,),'crown3':(2388,2396)}[name]
        for a in bands:
            q=band(x-a,1.17);h-=1.54*q;shade(.42*q);finish(q,'black')
            wear(.46*band(x-a-2.4,1.15)*hair)
        if name=='crown0':
            q=pattern(np.arctan2(t,385-y)*39.5,6.2,1.36)*raised(11-abs(x-2146))
            h+=q*1.35;burnish(.76*q)
    if name=='tip':
        for y0 in (360,377,394):
            step(poly([(2440,y0),(2533,y0),(2522,y0+11),(2429,y0+11)]),-3.65,'recess',.23,2.4)
        for a in (2408,2549):
            q=band(x-a,1.28);h-=1.76*q;shade(.55*q)
        wear(.61*band(x-2551,1.26)*tooth)
    # Reuse the same 1 m neutral steel swatch as the base.
    u=(np.where(abs(n[:,1])>abs(n[:,0]),x,t)*1024/2200).astype('i4')%1024
    v=(np.where(abs(n[:,2])>.7,t,y)*1024/2200).astype('i4')%1024
    hairline=np.sin(1.84*(y+.017*x)+.22*mid)*.42+fine*.58
    burnish(edge*(.28+.58*gate));wear(edge*(.07+.89*tooth)*(.20+.80*gate))
    wear0=np.clip(w,0,.96)*ss(.08,.47,ao)
    dirt=ss(.56,.14,ao*occ)*np.clip(.33+.08*short+.08*mid,.06,.6)
    c*=1+.04*slow+.033*mid+.017*fine+.016*dock['steel','basecolor'][v,u]+.02*hairline
    r+=.032*mid+.021*slow+.019*fine+.018*dock['steel','roughness'][v,u]+.018*hairline
    s=wear0*.86
    c=c*(1-s)+.42*s
    r=(r-.049*rub+.126*dull)*(1-s)+.307*s+dirt*.145
    m=(m*(1-s)+s)*(1-.19*dirt)
    col=c[:,None]*np.column_stack((1-.04*(1-m),1-.014*(1-m),1.034+.078*(1-m)))
    h+=(.032*hairline+.013*fine)*(.44 if name.startswith(('pipe','crown','tip')) else 1.)-.225*wear0
    return h,col,np.stack([occ*ao,r,m],1),np.stack([wear0,dirt,z],1)

def compose():
    control()
    print('Reading shared charts',flush=True)
    s=sheet.read(str(W),SIZE)
    charts=s['j']['charts'];valid=s['id']>=0
    table=np.array([selected(k.split('/')[0]) for k in charts]+[False])
    change=table[s['id']]
    print('Selected',int(change.sum()),'of',int(valid.sum()),'texels',flush=True)
    edge=sheet.edges(s,SIZE,16,24,.065);edge[~valid]=0
    edge=blur(edge,.52)
    dock=layers()
    for a in dock.values():a-=a.mean();a/=max(.5,a.std())
    ao=blur(np.load(W/'bake/contact.npy'),.92)/np.maximum(.001,blur(valid.astype('f4'),.92))
    ao=np.clip(ao,.04,1.)
    H=np.zeros_like(edge);scale=H.copy();conv=lambda a:(np.clip(a,0,1)*255+.5).astype('u1')
    maps={k:cv2.imread(str(BASE/f'textures/T_G200_{k}.png'))[::-1,:,::-1].copy() for k in ['BaseColor','Normal','ORM','Mask']}
    for j,(key,c) in enumerate(charts.items()):
        if not table[j]:continue
        I=np.where(s['id']==j)
        if not len(I[0]):continue
        name=key.split('/')[0]
        if j%30==0:print(j,key,flush=True)
        scale[I]=c['place'][3]*SIZE/s['j']['G']/22
        H[I],col,orm,mask=surface(name,key,s['pos'][I],s['nor'][I],ao[I],edge[I],dock)
        assert np.isfinite(col).all() and np.isfinite(H[I]).all()
        maps['BaseColor'][I]=conv(np.where(col<.0031308,12.92*col,1.055*np.maximum(col,0)**(1/2.4)-.055))
        maps['ORM'][I]=conv(orm);maps['Mask'][I]=conv(mask)
    H=blur(bleed(H,valid),.455)
    grad=np.stack(np.gradient(H)[::-1],-1)[change]*scale[change,None]
    N=np.concatenate([-grad,np.ones_like(grad[:,:1])],1)
    N/=np.linalg.norm(N,axis=1,keepdims=True)
    maps['Normal'][change]=conv(.5+.5*N)
    print('New metal relief degrees',np.percentile(np.degrees(np.arccos(N[:,2])),[25,50,90,95,99]))
    # Preserve the old lower-level hole fills and every protected texel, including padding.
    pad=bleed(change,valid)
    for k,a in maps.items():
        a[pad]=bleed(a,valid)[pad]
        if k=='Normal':
            dx=a.copy();dx[...,1]=255-dx[...,1]
            assert cv2.imwrite(str(W/'textures/T_G200_NormalDX.png'),dx[::-1,:,::-1])
        assert cv2.imwrite(str(W/f'textures/T_G200_{k}.png'),a[::-1,:,::-1])
    print('Casing maps complete',flush=True)
if __name__=='__main__':compose()
