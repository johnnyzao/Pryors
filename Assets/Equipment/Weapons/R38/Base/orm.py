"""Keep the same single linear texture for G/B and explicitly bind red to occlusion."""
from pathlib import Path
import struct,json
D=Path(__file__).resolve().parent
if __name__!='__main__' or D.name!='R38' or 'Assets' in D.parts or (D/'READY.txt').exists():
    raise SystemExit('Run only on a fresh GLB in a scratch copy named R38')
path=D/'export/SM_R38.glb'
data=path.read_bytes()
length,=struct.unpack_from('<I',data,12)
doc=json.loads(data[20:20+length])
buf=data[28+length:]
mat=doc['materials'][0]
link=mat['pbrMetallicRoughness']['metallicRoughnessTexture']
i=doc['textures'][link['index']]['source']
image=doc['images'][i]
vi=image['bufferView'];view=doc['bufferViews'][vi]
a=view.get('byteOffset',0);b=a+(view['byteLength']+3)//4*4
orm=(D/'textures/T_R38_ORM.png').read_bytes()
pad=lambda b:b+bytes((-len(b))%4)
buf=buf[:a]+pad(orm)+buf[b:]
delta=len(pad(orm))-(b-a)
for other in doc['bufferViews']:
    if other.get('byteOffset',0)>=b:other['byteOffset']+=delta
view['byteLength']=len(orm)
doc['buffers'][0]['byteLength']=len(buf)
image.update(mimeType='image/png',name='T_R38_ORM')
mat['occlusionTexture']=dict(link)
j=json.dumps(doc,separators=(',',':')).encode()
j+=b' '*((-len(j))%4)
out=struct.pack('<4sIIII',b'glTF',2,28+len(buf)+len(j),len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
path.write_bytes(out)
print('Embedded AO, roughness and metal',len(orm),'in',path.name)
