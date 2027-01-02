"""All gallery coordinates are local to the footprint centre in Unreal centimetres."""
import json
from pathlib import Path

FRONT = (-1210,-780,-350,350,780,1210)
CASES = (-900,-350,200)
ROOMS = (-1000,0,1000)
BALCONIES = (-1210,-780,-285,285,780,1210)
PENDANTS = [(x,y,325) for x in (-1000,-500,0,500,1000) for y in (-1040,-430,180)]
LIGHTS = PENDANTS + [(x,955,310) for x in ROOMS] + [(x,-1330,265) for x in FRONT]


def volumes():
    yield [-1500,-1410,-5,1500,1410,4]
    yield [-1500,-1390,4,-1480,1390,435]
    yield [1480,-1390,4,1500,1390,435]
    yield [-1500,1390,4,1500,1410,435]
    # Split front wall around the 6 breakable ground-floor shopfront bays (Z = 82..308).
    for a,b in [(-1500,-1390),(-1030,-960),(-600,-530),(-170,-136),(136,170),(530,600),(960,1030),(1390,1500)]:
        yield [a,-1410,4,b,-1390,435]
    for x in FRONT:
        yield [x-180,-1410,4,x+180,-1390,82]
        yield [x-180,-1410,308,x+180,-1390,435]
    yield [-136,-1410,244,136,-1390,435]
    yield [-1500,-1410,435,1500,1410,805]
    for x in ROOMS:
        for i in range(3):
            inset = i*120+62
            yield [x-500+inset,-1410+inset,805+i*56,x+500-inset,1410-inset,861+i*56]
    for x in BALCONIES:
        yield [x-124,-1490,452,x+124,-1410,586]
    for x in FRONT:
        yield [x-180,-1390,4,x+180,-1305,82]
    for s in (-1,1):
        a,b = sorted((s*1415,s*1480))
        for y in CASES:
            yield [a,y-187,4,b,y+187,83]
            yield [a,y-180,140,b,y+180,144]
            yield [a,y-187,210,b,y+187,225]
            for j in (-187,180):
                yield [a,y+j,83,b,y+j+7,210]
        yield [s*500-10,530,4,s*500+10,1390,435]
    for a,b in [(-1480,-1200),(-800,-200),(200,800),(1200,1480)]:
        yield [a,510,4,b,530,435]
    for x in ROOMS:
        # Keep the full portal width at player height. Approximate the spandrels in steps.
        for a,b,z in [(-200,-165,306),(-165,-100,345),(-100,100,361),(100,165,345),(165,200,306)]:
            yield [x+a,510,z,x+b,530,435]
        yield [x-180,1305,4,x+180,1375,99]


if __name__ == '__main__':
    data = list(volumes())
    assert all(x1>x0 and y1>y0 and z1>z0 for x0,y0,z0,x1,y1,z1 in data)
    Path(__file__).with_name('boxes.json').write_text('[\n  '+',\n  '.join(json.dumps(b) for b in data)+'\n]\n')
    print('GALLERY_BOXES',len(data))
