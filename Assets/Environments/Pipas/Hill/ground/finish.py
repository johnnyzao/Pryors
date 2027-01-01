"""Audit and export after CDT in the same gated process."""
from plants import *

def write(name,data):
    (HERE/name).write_text(json.dumps(data,indent=2,default=lambda v:v.item()),encoding="utf-8")
def main():
    v,f=load(0)
    from contact import generate
    stats,mask=generate()
    report=dict(zone_version=zone["version"],zone_sha256=hashlib.sha256(ZONE.read_bytes()).hexdigest(),
        source_triangles=len(layout["landIndex"])//3,source_card_triangles=len(layout["index"])//3,
        levels=[],collision=stats,walk=routes(v,f),earth=volumes(v[f]))
    print(report,flush=True)
    records=planting()
    write("plants.json",records)
    before=json.loads((HERE/"before.json").read_text())
    report["previous_collision"]=before["collision"]
    for lod in range(3):
        p,q=load(lod)
        info=topology(p,q)
        seen={tuple(sorted(map(tuple,tri))) for tri in p[q]}
        info["changed_collision_faces"]=sum(tuple(sorted(map(tuple,tri))) not in seen for tri in v[f[mask]])
        vv,ff,details=scenery(lod)
        info["card_triangles"]=len(ff)
        info["min_card_angle_deg"]=min(d["min_deg"] for d in details)
        info["flat_cards"]=len(details)
        if lod==0:
            report["plants_moved"]=len(records)
            report["cards_moved"]=sum(d["action"]!="seat" for d in details)
            write("cards.json",details)
        (HERE/f"cards{lod}.json").write_text(json.dumps(dict(vertices=vv,faces=ff),separators=(',',':')))
        report["levels"].append(info)
        print(info,flush=True)
    write("report.json",report)
    if (HERE/"export.py").exists():
        runpy.run_path(str(HERE/"export.py"),run_name="__main__")
if __name__=="__main__":main()
