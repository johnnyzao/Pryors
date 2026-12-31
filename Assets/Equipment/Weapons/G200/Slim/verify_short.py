"""Read the FBX control points directly and check rigid shifts against the thin exports."""
from pathlib import Path
import numpy as np, struct, json, zlib
H=Path(__file__).resolve().parent
def xyz(path):
    b=path.read_bytes()
    arrays=[]
    for chunk in b.split(b'Verticesd')[1:]:
        n,enc,size=struct.unpack_from('<III',chunk,0)
        data=chunk[12:12+size]
        arrays.append(np.frombuffer(zlib.decompress(data) if enc else data,'<f8').reshape(-1,3))
    return np.concatenate(arrays)
if __name__=='__main__':
    p=np.load(H/'short.npz')['p0']
    assert p.shape==(14768,3,3) and np.array_equal(p[:,:,1:],np.load(H/'thin.npz')['p0'][:,:,1:])
    assert np.allclose(np.ptp(p.reshape(-1,3),0),np.ptp(xyz(H/'export_short/SM_G200_LOD0.fbx')*100,0),atol=.00001)
    report=json.loads((H/'result_short.json').read_text())
    for file in (H/'export').glob('*.fbx'):
        a,b=[100*xyz(H/folder/file.name) for folder in ('export','export_short')]
        x,y,z=a.T
        assert np.array_equal(a[:,1:],b[:,1:])
        dx=a[:,0]-b[:,0]
        level=next((k for k in ('L0','L1','L2') if '_'+k+'_' in file.name),'base')
        d=report['front_shift_cm'][level]
        front=x>57.14
        err=np.minimum(abs(dx),abs(dx-d))
        assert np.all(err[front]<.00001),(file, a[front&(err>.00001)][:5])
        if 'Piece' in file.name:continue
        gas=(x>58.9)&(x<61.06)&(z<8.05)&(np.hypot(y,z-7.07)<.98)
        if level!='L2':assert np.max(abs(dx[gas]),initial=0)<.00001
        assert np.max(abs(dx[x>61.5]-d),initial=0)<.00001
        if level=='L2':
            jacket=front&(np.hypot(y,z-9.466)>1.65)&(z>8.1)
            assert np.all(abs(dx[jacket]-d)<.00001)
            gap=x[jacket].min()-d-x[x<57.14].max()
            assert gap>.07
        if level=='L1':
            gap=x[(x>60.73)&(z>8.05)].min()-d-x[(x<60.11)&(z>8.05)].max()
            assert gap>.08
        info=report['files'][file.name]
        info['rigid_front_error_cm']=float(err[front].max())
        if level in ('L1','L2'):info['clearance_cm']=float(gap)
    print('PASS',len(report['files']))
    (H/'result_short.json').write_text(json.dumps(report,indent=2))
