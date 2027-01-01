"""Generate the Pipas hill C++ include from the design owner's zone.json."""
from pathlib import Path
import math
import json

HERE = Path(__file__).resolve().parent
ZONE = HERE / "zone.json"

def generate(folder):
    z = json.loads(ZONE.read_bytes())
    edge = z["edge"]
    ring = z["ring"]
    rows = z["rows"]
    way = z["way_up"]
    steps = [s for s in z["stairs"] if s["name"].startswith("approach")]
    for row in rows.values():
        assert row["places"] == len(row["positions"])
    assert len(steps) and all(s["direction"] == [1,0] for s in steps)
    assert all(a != b for a,b in zip(edge,edge[1:]+edge[:1]))
    assert sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(edge,edge[1:]+edge[:1])) > 0
    # The long axis-aligned sides of the retained apron meet the extension here.
    joins = [i for i,p in enumerate(edge) if p[1]==edge[0][1] and edge[(i+1)%len(edge)][1]<p[1]]
    assert len(joins)==1
    right = edge[-2][0]
    top = next(i for i,p in enumerate(edge) if p[0]==right and edge[i-1][0]>right)
    assert top > joins[0]
    # One vehicle-only barrier from the first tread to the far side of the lobe.
    # Neither a slot along a bank nor a blind gap between separate blockers.
    cut = min(s["foot"][0] for s in steps)
    assert min(p[0] for p in edge[joins[0]:top+1]) >= cut
    assert min(p[0] for p in z["fighters_way"]["centreline"]+z["second_exit"]["centreline"]) >= cut
    assert z["hollow"]["floor"][3]+z["hollow"]["bank_run"] <= edge[top][1]
    def number(x):
        assert math.isfinite(x)
        return repr(float(x))
    def point(p):
        return "{"+",".join(map(number,p))+"}"
    def array(t,name,seq):
        return f"constexpr {t} {name}[]={{"+",".join(map(point,seq))+"};"
    lines = ["// Derived from zone.json by Assets/Environments/Pipas/Hill/zone.py. Regenerate when the plan changes.",
             "namespace Hill", "{",
             "struct FLevel { double X,Y,Z; };",
             "struct FDeck { double X0,Y0,X1,Y1,Z; };",
             array("FSpot","Edge",edge),
             "constexpr int Count=sizeof(Edge)/sizeof(*Edge);",
             f"constexpr int LowerJoin={joins[0]},UpperJoin={top};",
             "constexpr FSpot Min"+point(map(min,zip(*edge)))+",Max"+point(map(max,zip(*edge)))+";",
             "constexpr FHouse Centre"+point([*ring["centre"],math.radians(ring["turn_degrees"])])+";",
             f'constexpr double SandZ={number(ring["height"])},SandRadius={number(ring["sand_radius"])};',
             f'constexpr double CarLimit={number(cut)},CarTop=Edge[UpperJoin].Y;',
             f'constexpr double PathWidth={number(way["width"])};',
             array("FLevel","Climb",way["centreline"]),
             array("FLevel","Fighters",z["fighters_way"]["centreline"]),
             array("FLevel","Exit",z["second_exit"]["centreline"]),
             array("FLevel","Waiting",z["fighters_way"]["waiting"]),
             array("FLevel","Lower",[[*p,rows["lower"]["height"]] for p in rows["lower"]["positions"]]),
             array("FLevel","Upper",[[*p,rows["upper"]["height"]] for p in rows["upper"]["positions"]]),
             array("FDeck","Decks",[[*r,row["height"]] for row in rows.values() for r in row["rectangles"]]),
             array("FDeck","Flights",[[x,y-s["width"]/2,x+s["direction"][0]*s["steps"]*s["tread"],y+s["width"]/2,h]
                                       for s in z["stairs"] for x,y,h in [s["foot"]]]),
             "}"]
    assert all(s["direction"][1]==0 for s in z["stairs"])
    (folder/"PryorsHill.inl").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return z


if __name__=="__main__":
    generate(HERE.parents[3] / "Source/Pryors/Visuals")
