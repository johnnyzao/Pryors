"""Verify the shell apertures and UV-independent dimensions before an Unreal walk."""
import json
from pathlib import Path
import math
import exterior


def verify():
    shell = exterior.shell(0)
    boxes = shell.boxes
    def occupied(x,y,z):
        return any(a<x<c and b<y<d and j<z<k for a,b,j,c,d,k in boxes)
    def free(box):
        x,y,z,u,v,w = box
        assert not any(max(x,a)<min(u,c) and max(y,b)<min(v,d) and max(z,j)<min(w,k)
                       for a,b,j,c,d,k in boxes), box
    free((-68,-550,4,68,-418,244))
    free((412,-300,4,475,-100,254))
    free((620,235,5,1230,425,632))
    for x in (-263,263,666,1110):
        for y in (-460,460):
            assert all(occupied(x,y,z) for z in (172,488))
    for x in range(-427,1360,9):
        for y in range(-449,450,11):
            if x not in (620,1230) and y not in (235,425):
                assert occupied(x,y,318) != (620<x<1230 and 235<y<425)
            assert occupied(x,y,640)
    result = {"boxes":len(boxes),"levels":[],"door_cm":[136,240],"passage_cm":[200,250],
              "stairwell_cm":[610,190],"upper_floor_z_cm":328}
    for level in range(3):
        model = exterior.shell(level)
        vertices, degenerate, count = [], 0, 0
        for key, data in model.faces.items():
            family, tag = key.split(":")
            if family in ("Flat","Glass","Gloss"):
                assert tag in exterior.TINT
            for i in range(0,len(data),18):
                p,q,r = [data[i+j:i+j+3] for j in (0,6,12)]
                normal = exterior.town.cross(exterior.town.sub(q,p),exterior.town.sub(r,p))
                if math.hypot(*normal)<.001:
                    degenerate += 1
                vertices.extend((p,q,r))
                count += 1
                if key == exterior.FLOOR:
                    assert p[2] == q[2] == r[2] == 328 and normal[2] > 0
                    assert not (620 < (p[0]+q[0]+r[0])/3 < 1230 and 235 < (p[1]+q[1]+r[1])/3 < 425)
        assert not any(x < -470 or x > 1400 or y < -625 or y > 490 or z < 0 or z > 870
                       for x,y,z in vertices)
        assert not degenerate
        result["levels"].append({"triangles":count,"degenerate":degenerate,
                                 "bounds":[[min(a),max(a)] for a in zip(*vertices)]})
    return result


if __name__ == "__main__":
    report = json.dumps(verify(),indent=2)
    print(report)
    (exterior.ROOT / "output/PurpleHouse/Exterior/Geometry.json").write_text(report)
