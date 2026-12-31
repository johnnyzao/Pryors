from pathlib import Path
import numpy as np,struct,zlib,json
from shape import warp,normal
H=Path(__file__).resolve().parent
A=H.parents[2]/'Assets/Equipment/Weapons/MX7'
D=dict(np.load(A/'Base/levels.npz'))
out=H/'export'
out.mkdir(exist_ok=True)
report={'files':{},'width_cm':{},'axis_yz_cm':{}}
def box(p):return np.ptp(p.reshape(-1,3),0).round(6).tolist()
def center(p):
    p=p.reshape(-1,3)
    return (p.min(0)+p.max(0))/2
def checks(a,b,n,m):
    def cross(p):return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    return dict(before=box(a),after=box(b),triangles=[len(a),len(b)],flipped=int(((cross(a)*cross(b)).sum(1)<0).sum()),normal_flips=int(((n*m).sum(-1)<0).sum()),nonfinite=sum(int((~np.isfinite(x)).sum()) for x in (b,m)))
def key(p):return np.rint(p*1000).astype('i').tolist()
def process(f):
    data=f.read_bytes()
    assert struct.unpack_from('<I',data,23)[0]==7400
    buf=bytearray(data[:27])
    def node(pos):
        end,count,size,length=struct.unpack_from('<IIIB',data,pos)
        if not end:
            buf.extend(bytes(13))
            return pos+13
        start=len(buf)
        name=data[pos+13:pos+13+length]
        p=pos+13+length
        buf.extend(data[pos:p])
        raw=data[p:p+size]
        if name in (b'Vertices',b'PolygonVertexIndex',b'Normals',b'NormalsIndex'):
            length,enc,sz=struct.unpack_from('<III',raw,1)
            arr=np.frombuffer(zlib.decompress(raw[13:]) if enc else raw[13:],dtype='<d' if raw[:1]==b'd' else '<i')
            if name==b'PolygonVertexIndex':
                self.idx=np.where(arr<0,-1-arr,arr)
                assert np.all(arr[2::3]<0)
            elif name==b'Vertices':
                self.a=arr.reshape(-1,3)*100
                ids=np.array([lookup.get(tuple(v),-1) for v in key(self.a)])
                for shift in (0.00002,-0.00002):
                    missing=np.flatnonzero(ids<0)
                    ids[missing]=[lookup.get(tuple(v),-1) for v in key(self.a[missing]+shift)]
                ids[(ids<0)&(self.a[:,0]>22.85)]=-2
                self.ids=ids
                self.b=transform(self.a,ids)
                arr=self.b/100
                self.old.append(self.a)
                self.new.append(self.b)
            elif name==b'NormalsIndex':
                arr=np.arange(length,dtype='<i')
            else:
                n=arr.reshape(-1,3)
                i=self.idx
                if len(n)!=len(i):
                    off=data.index(b'NormalsIndex',p+size)+12
                    num,compressed,total=struct.unpack_from('<III',data,off+1)
                    block=data[off+13:off+13+total]
                    n=n[np.frombuffer(zlib.decompress(block) if compressed else block,'<i')]
                arr=transform(self.a[i],self.ids[i],n)
                self.stats.append(checks(self.a[i].reshape(-1,3,3),self.b[i].reshape(-1,3,3),n,arr))
            packed=zlib.compress(arr.tobytes(),2)
            raw=raw[:1]+struct.pack('<III',arr.size,1,len(packed))+packed
        buf.extend(raw)
        p+=size
        while p<end:p=node(p)
        struct.pack_into('<III',buf,start,len(buf),count,len(raw))
        return end
    class self:
        old,new,stats=[],[],[]
    pos=27
    while data[pos:pos+4]!=bytes(4):pos=node(pos)
    buf.extend(data[pos:pos+33])
    buf.extend(bytes(16-len(buf)%16))
    buf.extend(data[-140:])
    (out/f.name).write_bytes(buf)
    a,b=map(np.vstack,(self.old,self.new))
    report['files'][f.stem]=dict(before=box(a),after=box(b),meshes=self.stats)
    return a,b
def transform(p,ids,n=None):
    q=np.empty_like(p)
    for i in np.unique(ids):
        mask=ids==i
        args=parts[i]
        q[mask]=warp(p[mask],*args) if n is None else normal(p[mask],n[mask],*args)
    return q
for l in range(4):
    p,n,ids,c=[D[k+str(l)] for k in ('p','n','part','chart')]
    parts={-1:('',None),-2:('muzzle',None)}
    lookup={}
    for i in np.unique(ids):
        m=ids==i
        t=p[m].reshape(-1,3)
        name=c[m][0].split('/')[0]
        parts[i]=(name,center(t))
        lookup.update((tuple(v),i) for v in key(t))
    j=ids.repeat(3)
    q=transform(p.reshape(-1,3),j).reshape(p.shape)
    r=transform(p.reshape(-1,3),j,n.reshape(-1,3)).reshape(n.shape)
    D['p'+str(l)],D['n'+str(l)]=q,r
    report['LOD'+str(l)]=checks(p,q,n,r)
    if not l:
        for label,name in zip(('stock','grip','magazine','handguard','receiver','neck'),('pad','grip','mag','siderail','cover','magstub')):
            m=np.char.startswith(c,name if label in ('handguard','receiver') else name+'/')
            report['width_cm'][label]=[box(v[m])[1] for v in (p,q)]
        for name in ('barrel','can0','can2','mouth','bore','frame','frontpost','peep'):
            report['axis_yz_cm'][name]=[center(v[np.char.startswith(c,name+'/')])[1:].round(5).tolist() for v in (p,q)]
    pairs={}
    for folder in ('Base','Levels'):
        for f in (A/folder/'export').glob(f'*_LOD{l}.fbx'):
            pairs[f.stem[:-5]]=process(f)
    for suffix in ('','_L0','_L1','_L2'):
        k='SM_MX7'+suffix
        fixed=pairs[k+'_Fixed']
        piece=pairs[k+'_Piece' if suffix=='_L2' else 'SM_MX7_Piece']
        report[k+'_'+str(l)]=[round(float(a[:,2].min()-b[:,2].max()),6) for a,b in zip(fixed,piece)]
    print(l,report['LOD'+str(l)],report['files'][f'SM_MX7_LOD{l}'],flush=True)
np.savez_compressed(H/'fina.npz',**D)
(H/'result.json').write_text(json.dumps(report,indent=2))
