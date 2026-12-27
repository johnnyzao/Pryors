"""Cedar Estate self-checks for the shell, geometry, surfaces and entry clearances."""
import json
from math import hypot
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cedar_shell as house


def verify():
    shell = house.shell(0)
    boxes = shell.boxes
    def occupied(x,y,z):
        return any(a<x<c and b<y<d and j<z<k for a,b,j,c,d,k in boxes)
    def free(box):
        x,y,z,u,v,w = box
        blockers = [p for p in boxes if max(x,p[0])<min(u,p[3]) and max(y,p[1])<min(v,p[4])
                    and max(z,p[2])<min(w,p[5])]
        assert not blockers, (box,blockers)
    free((-68,-1530,4,68,-990,244))
    free((-180,-1530,4,180,-1050,244))
    free((-1780,-1030,4,1780,1030,700))
    for x in range(-1799,1800,7):
        assert occupied(x,1040,165) and occupied(x,-1040,509)
        assert occupied(x,-1040,165) == (abs(x)>68)
        for y in range(-1049,1050,23):
            assert occupied(x,y,710)
    for y in range(-1029,1030,9):
        for x in (-1790,1790):
            assert occupied(x,y,189) and occupied(x,y,514)
    result = {"boxes":len(boxes),"levels":[],"door_cm":[136,240],"porch_clear_cm":[360,240],
              "upper_ceiling_z_cm":700,"upper_floor_z_cm":364,"wall_thickness_cm":20}
    for level in range(3):
        model = house.shell(level)
        vertices, degenerate, count = [], 0, 0
        slots = set()
        for key,data in model.faces.items():
            family,tag = key.split(":")
            if family in ("Flat","Glass","Gloss"):
                assert tag in house.TINT,tag
                slots.add("Paint")
            else:
                slots.add(key)
            for i in range(0,len(data),18):
                p,q,r = [data[i+j:i+j+3] for j in (0,6,12)]
                normal = house.town.cross(house.town.sub(q,p),house.town.sub(r,p))
                if hypot(*normal)<.001:
                    degenerate += 1
                vertices.extend((p,q,r))
                count += 1
        assert slots == {"Paint",house.TILE,house.TRIM,house.PAVING,house.WALL,house.STONE}
        assert not any(x < -2050 or x > 2050 or y < -1530 or y > 1240 or z < 0 or z > 1120
                       for x,y,z in vertices)
        assert not degenerate,degenerate
        # The two wall lamps flank the open clearance, above the mailbox.
        for x,y,z in vertices:
            if -180<x<180 and -1530<y<-1068 and 4<z<244:
                assert 110<=abs(x)<=138 and y>=-1088 and 168<=z<=227, (x,y,z)
        result["levels"].append({"triangles":count,"degenerate":degenerate,"slots":len(slots),
                                 "bounds":[[min(a),max(a)] for a in zip(*vertices)]})
    a,b,c = (row["triangles"] for row in result["levels"])
    assert a>b>c
    return result


if __name__ == "__main__":
    report = json.dumps(verify(),indent=2)
    print(report)
    evidence = house.ROOT / "output/CedarEstate/Exterior"
    evidence.mkdir(parents=True,exist_ok=True)
    (evidence/"Geometry.json").write_text(report)
