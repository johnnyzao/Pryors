"""Convert assembled bodies to their textured FVC game levels. Run after build.py."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
import police_fleet as g
import police_atlas as atlas
sys.path.insert(0,str(g.TOOLS))
import light
from fvc import read,write
from soup import add,un

def well_backing():
    """Seal the inboard edge of each wheelhouse ahead of the engine and cargo tubs."""
    from soup import faces
    result=[]
    for axle in (g.F,g.A):
        for side in (-1,1):
            # The tub folds inward from the panel edge above the top of the tyre.
            # Continue the liner behind the shallow step below the opening.
            y=(g.T/2-g.R*.31-6.5)*side
            height=g.R*2+10
            width=g.R+10
            foot=g.choose(22,25,22)
            arc=np.linspace(0,np.pi,13)
            rim=[[axle+width,y,foot]]+[[axle+width*np.cos(a),y,g.R+(height-g.R)*np.sin(a)] for a in arc]+[[axle-width,y,foot]]
            centre=[axle,y,g.R]
            t=faces([[centre,a,b] for a,b in zip(rim,rim[1:]+rim[:1])],[axle,0,g.R])
            t[:,:,6:]=atlas.texel(0)
            result.append(t)
    return np.vstack(result).reshape(-1,8)


def estate_lip(pivot):
    """Body-coloured return of the long roof, carried by the tailgate."""
    from soup import faces
    sections=[]
    for y in (-49,-45,-32,-16,0,16,32,45,49):
        taper=(abs(y)/49)**2
        section=np.array([[-178,139.5],[-184,139.8],[-197,138.1],[-196,137.1],[-188,133.7],[-178,133.4]])
        section[:,1]-=3.8*taper
        section[:,0]+=2.3*taper
        sections.append(np.column_stack((section[:,0],np.full(len(section),y),section[:,1])))
    pieces=[]
    for a,b in zip(sections,sections[1:]):
        centre=np.vstack([a,b]).mean(0)
        for i in range(len(a)):
            pieces.append(faces([[a[i-1],a[i],b[i]],[a[i-1],b[i],b[i-1]]],centre))
    for cap in (sections[0],sections[-1]):
        pieces.append(faces([[cap.mean(0),cap[i-1],cap[i]] for i in range(len(cap))],[-184,0,135]))
    t=np.vstack(pieces)
    t[:,:,:3]-=pivot
    t[:,:,6:]=atlas.uv('side',np.array([[2,0,60]]))[0]
    return t.reshape(-1,8)


def rocker_returns(sections):
    """Fold the exposed sill edges into the floor and both wheelhouses."""
    from soup import faces
    outer=dict(sections)['Outer'].reshape(-1,3,8)[:,:,:3]
    edges=np.stack((outer,np.roll(outer,-1,1)),2).reshape(-1,2,3)
    keys=np.sort(edges.round(3),axis=1).reshape(-1,6)
    _,first,count=np.unique(keys,axis=0,return_index=True,return_counts=True)
    boundary=edges[first[count==1]]
    x,y,z=boundary.mean(1).T
    ends=(abs(boundary[:,0,0]-boundary[:,1,0])<.05)&(z<32.)&(
        (abs(x-g.A-g.R)<7)|(abs(x-g.F+g.R)<7))
    base=(x>g.A+g.R-3)&(x<g.F-g.R+3)&(z<g.choose(0.,22.,19.))
    contour=boundary[(abs(y)>80)&(base|ends)]
    panels=[]
    for a,b in contour:
        c,d=b.copy(),a.copy()
        c[1]=d[1]=np.sign(a[1])*73.
        panels.append(faces([[a,b,c],[a,c,d]],[0,0,52]))
    assert len(panels)>8
    return np.vstack(panels).reshape(-1,8)


def panel_finish(name,pivot,sections):
    # The glass apertures have their own fitted frames. Keep the captured glass
    # and roof rail shadows off the surrounding paint and below the sill edge.
    coat=atlas.uv('side',np.array([[2,0,60]]))[0]
    for k,v in sections:
        if name=='Body' and g.car!='stahl' and k in ('Bay242932','Bay15181C'):
            # Lifting the floor leaves a flat edge of the inner liner on the
            # wrong side of the curved skirt. Fold it towards the cabin across
            # the full distance between wheel openings, including both ends.
            x,y,z=(v[:,:3]+pivot).T
            limit=g.choose(0.,79.8,79.7)
            w=np.clip((g.choose(0.,29.,26.)-z)/5.,0.,1.)
            w*=np.clip((x-g.A-22.)/8.,0.,1.)*np.clip((g.F-22.-x)/8.,0.,1.)
            v[:,1]-=np.sign(y)*np.maximum(abs(y)-limit,0.)*w
        if k!='Outer':continue
        t=v.reshape(-1,3,8)
        x,y,z=(t[:,:,:3].mean(1)+pivot).T
        shoulder=(abs(y)>45)&(x>g.choose(-186,-132,-148))&(x<89)&(z>g.choose(96,96,94))
        roof=(z>g.choose(134,136,133))&(x>g.choose(-191,-119,-122))&(x<31)
        # Treat both triangles of a rocker panel alike. A centroid test
        # can split a long face across the floor / outer trim boundary.
        foot=t[:,:,2].min(1)+pivot[2]
        low=(x>g.A+g.R-3)&(x<g.F-g.R+3)&(foot<g.choose(25.,26.,24.))
        if g.car=='stahl':
            # Leave the continuous original rocker insert on the estate. The
            # compound rear pillar joins all three projection charts.
            low=np.zeros_like(low)
            shoulder|=(x<-150)&(z>98.5)
            if name=='Boot':
                shoulder|=z>97.5
        if name in ('Body','Rear-1','Rear1','Front-1','Front1'):
            # Continue the measured upper door colour to the lower edge of
            # the frame. Replacing alternating triangles leaves a sawtooth.
            belt=(x>-144)&(x<83)&(abs(y)>67)&(z>83)&(z<103)
            # The belt rises towards the back. Sample the clear paint strip
            # above each handle without stretching its recess up to the glass.
            band=g.choose(96.6,95.3,95.7)-g.choose(.026,.029,.032)*(t[belt,:,0]+pivot[0])
            sample=np.zeros((band.size,3))
            sample[:,2]=band.reshape(-1)
            top_uv=atlas.uv('side',sample)[:,1].reshape(band.shape)
            t[belt,:,7]=np.maximum(t[belt,:,7],top_uv)
            shoulder&=~belt
            if g.car=='adler':
                roof|=(x>-141)&(x<-112)&(z>126)
        t[shoulder|roof|low,:,6:]=coat
    if name=='Body' and g.car!='stahl':
        sections.append(('Bay15181C',rocker_returns(sections)))
    if name=='Boot' and g.car=='stahl':
        sections.append(('Mirror',estate_lip(pivot)))


def finish_part(name,sections,base):
    full,game={},{}
    for k,v in sections:
        t=v.reshape(-1,3,8).copy()
        if name.startswith('Roda_') and k=='paint':
            # Steep brake relief can point the geometric normal inwards when
            # inferred from a vector through the hub. Face the whole disc out.
            side=1 if name.endswith('D') else -1
            rev=t[:,:,4].mean(1)*side<0
            t[rev]=t[rev,::-1]
            t[rev,:,3:6]*=-1
        if k in ('Outer','Mirror','Bezel'):
            x,y=(t[:,:,6:].mean(1)*len(base)).astype(int).clip(0,len(base)-1).T
            painted=base[y,x,3]>128
            add(full,'paint',t[painted])
            add(full,'Bay232930',t[~painted])
            add(game,'paint',t)
        else:
            add(full,k,t)
            if k not in ('paint','window','glass','rubber'):
                swatch={'aluminium':3,'Bay272A30':4,'Bay414D59':6,'Bay9EAAB6':5,'Bay15181C':0,'onyx':0,'Bay131920':0}
                t[:,:,6:]=atlas.texel(swatch.get(k,1))
            add(game,k if k in ('window','glass','rubber','Bay272A30') else 'paint',t)
    return full,game

def flat(items):
    return {k:(pv,[(s,t.reshape(-1,8)) for s,t in slots.items() if len(t)]) for k,(pv,slots) in items.items()}

def reduce(items,lod,limit,bay):
    names=list(items)
    slots=['paint','window','glass','rubber','Bay272A30']
    meshes=[]
    for i,(name,(pv,parts)) in enumerate(items.items()):
        for slot,t in parts.items():
            meshes.append(dict(p=t[:,:,:3]+pv,n=t[:,:,3:6],uv=t[:,:,6:],part=np.full(len(t),i),slot=np.full(len(t),slots.index(slot))))
    m=light.outward(light.join(meshes))
    if lod and not bay:
        # Keep the inner and outer glass at close range. At distance cull the
        # inner side and the coincident underlining on the fixed body.
        body=m['part']==0
        lining=(m['uv'][:,:,0].mean(1)>0.709)&(m['uv'][:,:,0].mean(1)<.829)&(abs(m['uv'][:,:,1].mean(1)-750/2048)<1e-5)
        side=m['p'].mean(1)
        outward=(m['n'].mean(1)*(side-[0,0,65])).sum(1)>0
        keep=~(body&lining&~outward&(np.abs(side[:,1])>70)&(side[:,2]>35))
        if lod>=2:keep&=~((m['slot']==1)&~outward)
        m=light.take(m,keep)

    wheels=np.array([k.startswith(('Roda_','rod','base')) for k in names])[m['part']]
    # Keep the exterior with its UV seams intact near the camera. Interior surfaces
    # already have their own material swatches and need much less geometry.
    flat=(np.ptp(m['uv'],axis=1).max(1)<1e-6)&~wheels&(m['slot']==0)
    tx,ty=m['uv'].mean(1).T
    # The painted mirror caps and folded edges have a constant body-colour
    # sample. They are exterior parts, even though their UVs have zero area.
    folds=flat&(ty<.33)
    cap=folds&(m['p'][:,:,2].mean(1)>97)&(np.abs(m['p'][:,:,1]).mean(1)>g.T/2)
    inside=flat&~folds
    active=~wheels&~inside&~cap
    goal=limit-wheels.sum()-cap.sum()
    if len(m['p'])>limit:
        for iteration in range(6):
            cut=min(.88,max(.03,(goal-active.sum()*.99)/max(1,inside.sum())))*(.65**iteration)
            outer=min(1.,max(.08,(goal-inside.sum()*cut)/max(1,active.sum())))*(.87**iteration)
            jobs=[(inside,cut,8.+iteration*5,False,49),(active,outer,[.38,1.2,2.7,5.][lod]+iteration*.38,False,None)]
            small=light.simplify(m,jobs,weights=(.35,.35,.35,2.2,2.2),loose=True)
            print('reduce',lod,bay,len(m['p']),len(small['p']),limit,flush=True)
            if len(small['p'])<=limit+300:break
        m=small
    out={}
    for i,name in enumerate(names):
        pivot=items[name][0]
        parts={}
        for j,k in enumerate(slots):
            mask=(m['part']==i)&(m['slot']==j)
            if not np.any(mask):continue
            t=np.concatenate((m['p'][mask]-pivot,m['n'][mask],m['uv'][mask]),2)
            n=t[:,:,3:6]
            bad=np.linalg.norm(n,axis=2)<.1
            n[bad]=np.repeat(light.normals(t[:,:,:3])[:,None],3,1)[bad]
            t[:,:,3:6]=un(n)
            add(parts,k,t)
        out[name]=(pivot,parts)
    return out

def lights(items):
    # Clip narrow light strips to the triangles of the original lenses so that
    # the emissive faces open with the correct panel and never bridge a gap.
    hi,lo,back=g.choose((74,68,88),(74,70,91),(70,65,86))
    lines=[('LampRun',1,59,80,hi,1.25),('LampHead',1,62,74,lo,2.1),
           ('LampTail',-1,59,79,back+3,1.8),('LampBrake',-1,61,79,back,2.2),
           ('LampReverse',-1,46,54,back,1.4)]
    for slot,sg,a,b,z,h in lines:
        for name,(pv,parts) in items.items():
            if name not in ('Body','Boot'):continue
            v=parts['paint'].copy()
            v[:,:,:3]+=pv
            x,y,zz=v[:,:,:3].transpose(2,0,1)
            use=((sg*x).mean(1)>g.L*.5-40)&(sg*v[:,:,3].mean(1)>.38)&(zz.max(1)>z)&(zz.min(1)<z+h)
            for sign in (-1,1):
                for tri in v[use&((y*sign).max(1)>a)&((y*sign).min(1)<b)]:
                    poly=list(tri)
                    for axis,k,d in [(1,sign,a),(1,-sign,-b),(2,1,z),(2,-1,-z-h)]:
                        new=[]
                        for p,q in zip(poly,poly[1:]+poly[:1]):
                            f=k*p[axis]-d
                            e=k*q[axis]-d
                            if f>=0:new.append(p)
                            if (f>=0)!=(e>=0):new.append(p+(q-p)*(f/(f-e)))
                        poly=new
                    for j in range(2,len(poly)):
                        t=np.array([[poly[0],poly[j-1],poly[j]]])
                        t[:,:,0]+=sg*.19
                        t[:,:,:3]-=pv
                        t[:,:,3:6]=un(t[:,:,3:6])
                        if np.linalg.norm(np.cross(t[0,2,:3]-t[0,0,:3],t[0,1,:3]-t[0,0,:3]))>.001:add(parts,slot,t)

def build(slug):
    g.init(slug)
    base=np.array(Image.open(g.dst/'Atlas'/('T_'+slug.capitalize()+'_Base.png')))
    path=g.ROOT/'output'/(slug+'-body')/'carfleet'
    own=g.dst/'Plain'
    out=g.WORK/(slug+'-body')/'carfleet'
    for d in (own,out):d.mkdir(parents=True,exist_ok=True)
    for lod in range(4):
        count=0
        for bay in ('Bay',''):
            src=slug+bay+('' if not lod else 'LOD'+str(min(lod,2)))+'.fvc'
            dest=slug+bay+('' if not lod else 'LOD'+str(lod))+'.fvc'
            full,game={},{}
            source=read(path/src)
            if lod and not bay:
                # The simplified source sheets reclassify large triangles at the
                # borders of windows and paint. Decimate the full-resolution panels
                # with their original UVs instead. Wheels have their own ring counts.
                for name,piece in read(path/(slug+'.fvc')).items():
                    if not name.startswith('Roda_'):source[name]=piece
            for name,(pv,sections) in source.items():
                if name=='Body' and not bay:assert 'Outer' in dict(sections),src
                if name=='Body' and bay:
                    # Hatch side returns stop at the parcel shelf. Projecting
                    # the top edge down to the boot floor blocks the rear glass.
                    for _,v in sections:
                        rear=v[:,0]<-100
                        v[rear,2]=np.minimum(v[rear,2],g.choose(95.,94.,96.))
                if name=='Body' and not bay:
                    sections=[*sections,('Bay15181C',well_backing())]
                if not bay:panel_finish(name,pv,sections)
                a,b=finish_part(name,sections,base)
                full[name]=(pv,a)
                game[name]=(pv,b)
            write(own/dest,flat(full))
            limit=([2300,1600,860,550][lod] if bay else [42000,28000,13000,9000][lod]-count-720)
            game=reduce(game,lod,limit,bay)
            if not bay:lights(game)
            count+=sum(len(t) for pv,ss in game.values() for t in ss.values())
            write(out/dest,flat(game))
        print(slug,lod,count,flush=True)
if __name__=='__main__':
    for c in sys.argv[1:]:build(c)

