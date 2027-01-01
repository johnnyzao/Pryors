"""Emit checked mesh bounds and plant relocations beside the exported files."""
from sample import HERE
import json

def runtime():
    plants=json.loads((HERE/"plants.json").read_text())
    lines=["// Generated hill relocations. Draw index and plan metres, including the final root inset."]
    for info in plants:
        x,y,z=info["new"]
        lines.append(f'    {{{info["draw"]}, {x:.7f}, {y:.7f}, {z:.7f}}},')
    (HERE/"Exports/PryorsHillPlants.inl").write_text("\n".join(lines)+"\n",encoding="utf-8")
    report=json.loads((HERE/"report.json").read_text())
    data={"hulls":0,"SM_Pipas_Miradouro_Contact":report["collision"]["triangles"]}
    for kind,src,stride,key in (("land","surface",4,"triangles"),("cards","cards0",8,"card_triangles")):
        v=json.loads((HERE/(src+".json")).read_text())["vertices"]
        data[kind]=[op(col) for op in (min,max) for col in zip(*v)]+[]
        if stride==4:data[kind]=data[kind][:3]+[0]+data[kind][3:]+[0]
        data["SM_Pipas_Miradouro_"+kind.title()]=[l[key] for l in report["levels"]]
    (HERE/"Exports/HillBounds.json").write_text(json.dumps(data,indent=2),encoding="utf-8")

runtime()
