"""H2 static clearance study. Local centimetres. No engine dependencies."""
import json, math
from pathlib import Path
out = Path(__file__).resolve().parents[3]/'output/porto-h2-prep/Rooms'
boxes = {}
def box(name, x, y, w, d):
    boxes[name] = [x-w/2,y-d/2,x+w/2,y+d/2]
for s in (-1,1):
    box(f'outer {s}',790*s,0,20,1300)
    for t in (-1,1):
        box(f'end {s} {t}',480*s,640*t,600,20)

        box(f'jamb {s} {t}',165*s,640*t,30,20)
        box(f'inner {s} {t}',170*s,105*t,20,210)
        box(f'return {s} {t}',170*s,570*t,20,120)
    box(f'divider {s}',480*s,0,600,20)
walls=dict(boxes)
if (out/'bounds.json').exists():
    boxes.update(json.loads((out/'bounds.json').read_text()))
else:
    raise RuntimeError('Build the furnished scene first')
for k,(a,b,c,d) in boxes.items():
    assert -800<=a<c<=800 and -650<=b<d<=650
    for j,(e,f,g,h) in boxes.items():
        assert k==j or max(a,e)>=min(c,g) or max(b,f)>=min(d,h), (k,j)
def gap(p,q,r):
    a,b,c,d=r
    x,y=p
    u,v=q
    assert x==u or y==v
    return math.hypot(max(a-max(x,u),min(x,u)-c,0),max(b-max(y,v),min(y,v)-d,0))
results={}
def check(name,path,other=None):
    obstacles=list(boxes.values())
    margin=min(gap(p,q,r)-40 for p,q in zip(path,path[1:]) for r in obstacles)
    if other:
        x,y=other
        margin=min(margin,min(gap(p,q,[x,y,x,y])-80 for p,q in zip(path,path[1:])))
    results[name]=dict(path=path,stationary=other,margin_cm=round(margin,2))
    assert margin>0,(name,margin)
for s in (-1,1):
    check(f'axial {s}',[(55*s,-650),(55*s,650)])
    for t in (-1,1):
        for lane in (-55,55):
            y=(360+lane)*t
            check(f'branch {s} {t} {lane}',[(0,y),(410*s,y)])
        check(f'turn {s} {t}',[(0,0),(0,360*t),(410*s,360*t),(410*s,460*t)])
for key,x,y in [('drawers',-300,-125),('safe',-300,125),('wardrobe',300,145)]:
    sign=1 if y>0 else -1
    check(key,[(0,360*sign),(x,360*sign),(x,y)])
    check(key+' bypass',[(0,410*sign),(410*(1 if x>0 else -1),410*sign)],(x,y))
(out/'clearance.json').write_text(json.dumps(dict(rectangles_cm=boxes,checks=results),indent=2))
def area(b):
    return round(16*13-sum((c-a)*(d-b)/10000 for a,b,c,d in b.values()),3)
for s in (-1,1):
    for y in range(-400,401,25):
        for heading in [-1,1]:
            for i in range(25):
                p=(s*60*i/24,y+heading*10*i)
                assert min(gap(p,p,r) for r in boxes.values())>15
print('RESULT',len(results),area(walls),area(boxes),min(v['margin_cm'] for v in results.values()))
