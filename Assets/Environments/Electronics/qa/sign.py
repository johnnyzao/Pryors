"""Drop the unused tangent binding on the offline lettering, preserving the binary chunk byte for byte.

Run after exporting this shop. python -B output/electronics-01/qa/sign.py
"""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import time

HERE=Path(__file__).resolve().parent
ASSET=HERE.parent/'Electronics.glb'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def main():
    original=ASSET.read_bytes()
    magic,version,length,n,kind=struct.unpack_from('<4sIII4s',original)
    require((magic,version,length,kind)==(b'glTF',2,len(original),b'JSON'),'Invalid GLB header')
    raw=original[20:20+n]
    doc=json.loads(raw)
    indices=[node['mesh'] for node in doc['nodes'] if node.get('name')=='Translated sign proxy']
    require(len(indices)==1,'Expected the one offline lettering node')
    idx=indices[0]
    require(sum(o.get('mesh')==idx for o in doc['nodes'])==1,'Sign mesh is shared')
    mesh=doc['meshes'][idx]
    require(mesh.get('name')=='Shop name' and len(mesh['primitives'])==1,'Unexpected sign mesh')
    primitive=mesh['primitives'][0]
    mat=doc['materials'][primitive['material']]
    require(mat.get('name')=='ES_bone' and 'normalTexture' not in mat and 'normaltexture' not in json.dumps(mat).lower(),
            'Sign material has changed or needs the tangent basis')
    attrs=primitive['attributes']
    accessor=attrs.get('TANGENT')
    if accessor is None:
        print('Already corrected. Sign primitive has no tangent binding.',digest(original))
        return
    require(sum(p['attributes'].get('TANGENT')==accessor for m in doc['meshes'] for p in m['primitives'])==1,
            'Tangent accessor is shared')
    a=doc['accessors'][accessor]
    require(a['type']=='VEC4' and a['componentType']==5126,'Unexpected tangent encoding')
    v=doc['bufferViews'][a['bufferView']]
    offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)
    bad=[i for i in range(a['count']) if struct.unpack_from('<fff',original,offset+i*v.get('byteStride',16))==(0.,0.,0.)]
    if not bad:
        print('No zero tangent on the sign. Original file retained.',digest(original))
        return
    # Remove just this key from JSON. Whitespace has the same length so no offset or buffer can move.
    prefix=rb'"TANGENT"\s*:\s*'+str(accessor).encode()+rb'(?!\d)'
    matches=list(re.finditer(rb',\s*'+prefix,raw))
    if not matches:
        matches=list(re.finditer(prefix+rb'\s*,',raw))
    require(len(matches)==1,'Expected one tangent attribute in JSON')
    m=matches[0]
    patched=raw[:m.start()]+b' '*(m.end()-m.start())+raw[m.end():]
    del attrs['TANGENT']
    require(json.loads(patched)==doc,'Unexpected change outside the sign tangent attribute')
    result=original[:20]+patched+original[20+n:]
    require(original[20+n:]==result[20+n:] and len(result)==len(original),'Binary payload changed')
    record=dict(source=digest(original),result=digest(result),mesh=idx,material=mat['name'],
                detached_tangent_accessor=accessor,zero_tangents=bad,identical_binary_sha256=digest(result[20+n:]),
                offset=20+m.start(),original_json_fragment=m.group().decode(),new_json_fragment=' '*(m.end()-m.start()))
    folder=HERE/('sign-'+str(time.time_ns()))
    folder.mkdir()
    temp=folder/'checked.tmp'
    temp.write_bytes(result)
    require(digest(temp.read_bytes())==record['result'],'Temporary file failed verification')
    require(digest(ASSET.read_bytes())==record['source'],'Source was updated during this check')
    os.replace(temp,ASSET)
    (folder/'change.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    print(json.dumps(record),flush=True)


if __name__=='__main__':
    main()
