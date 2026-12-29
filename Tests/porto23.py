from pathlib import Path
import gzip,json,math,ast
root=Path(__file__).resolve().parents[1]
src=root/'Assets/Maps/PortoGaia/Stadium'
for f in [src/'build.py',src/'import_stadium.py',root/'Tools/porto23.py',root/'Tests/porto23_views.py']:
    ast.parse(f.read_text(encoding='utf-8-sig'))
levels,boxes=json.loads(gzip.decompress((src/'Stadium.json.gz').read_bytes()))
counts=[]
for level in levels:
    assert all(level.values())
    vertices=[]
    for slot,flat in level.items():
        assert len(flat)%24==0 and all(map(math.isfinite,flat))
        for i in range(0,len(flat),24):
            a,b,c=[flat[i+j:i+j+8] for j in (0,8,16)]
            vertices.extend([a,b,c])
            uv=abs((a[6]-b[6])*(a[7]-c[7])-(a[7]-b[7])*(a[6]-c[6]))
            assert uv>1e-10,(slot,a,b,c)
            assert abs(math.hypot(*a[3:6])-1)<.001
    bounds=[(min(p[j] for p in vertices),max(p[j] for p in vertices)) for j in range(3)]
    assert bounds[:2]==[(-1300,1300),(-2400,2400)],bounds
    counts.append(len(vertices)//3)
    print(counts[-1],bounds)
assert counts[0]>counts[1]>counts[2]
assert all(x<X and y<Y and z<Z for x,y,z,X,Y,Z in boxes)
for y in range(-460,461,5):
    for x0,y0,z0,x1,y1,z1 in boxes:
        if z1<=18:continue
        assert math.hypot(max(0,x0+1120,-1120-x1),max(0,y0-y,y-y1))>42,(y,x0,y0,x1,y1)
print('PASS UV areas, normals, footprint, LODs, west passage and',len(boxes),'collision boxes')
