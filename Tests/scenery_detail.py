"""Compile the production distance rule without engine headers or a game process."""
from collections import Counter
import configparser
import json
import math
import csv
import re
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/lod-consistency"
OUT.mkdir(parents=True, exist_ok=True)
implementation = (ROOT / "Source/Pryors/Visuals/PryorsSceneryDetail.cpp").read_text()
assert "BoundsScale" not in implementation, "LOD selection must preserve physical and visibility bounds"
assert "GetLodScreenSizeScale() const override" in implementation
assert "Prior ? Prior->Original" in implementation
assert "MarkRenderStateDirty()" in implementation
assert "SpillMesh" not in (ROOT / "Source/Pryors/Gameplay/PryorsFieldCache.cpp").read_text()


# Include factory calls in headers and deferred map actors. Compare multiplicities
# so a second copy of an existing constructor is also a new review item.
def plain_sites():
    base = ROOT / "Source/Pryors"
    pattern = re.compile(
        r"(?:NewObject|Create(?:Optional)?DefaultSubobject)\s*<\s*UStaticMeshComponent\s*[,>]"
        r"|UStaticMeshComponent\s*::\s*StaticClass\s*\("
        r"|SpawnActor(?:Deferred)?\s*<\s*AStaticMeshActor\s*>"
        r"|(?<!<)AStaticMeshActor\s*::\s*StaticClass\s*\("
    )
    for path in sorted(base.rglob("*")):
        if path.suffix not in {".cpp", ".inl", ".h", ".hpp"} or "Tests" in path.parts:
            continue
        source = path.read_text(encoding="utf-8-sig")
        if "StaticMeshComponent" not in source and "StaticMeshActor" not in source:
            continue
        seen = set()
        for hit in pattern.finditer(source):
            start = max(source.rfind(c, 0, hit.start()) for c in ";{}") + 1
            end = source.find(";", hit.start())
            if end in seen:
                continue
            seen.add(end)
            line = source.count("\n", 0, hit.start()) + 1
            statement = source[start:end].splitlines()
            statement = " ".join(s.strip() for s in statement if not s.strip().startswith("//"))
            yield path.relative_to(base).as_posix(), " ".join(statement.split()), line


def check_plain_sites():
    with (ROOT / "Tests/scenery_plain.csv").open(encoding="utf-8", newline="") as stream:
        allowed = list(csv.DictReader(stream))
    assert all(row["reason"].strip() for row in allowed), "Every native constructor needs a reason"
    expected = Counter((row["path"], row["statement"]) for row in allowed)
    actual = Counter()
    sites = list(plain_sites())
    report = OUT / "plain_sites.csv"
    with report.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["path", "line", "statement", "reason"])
        reasons = {(row["path"], row["statement"]): row["reason"] for row in allowed}
        for path, statement, line in sites:
            key = path, statement
            actual[key] += 1
            writer.writerow([path, line, statement, reasons.get(key, "UNREVIEWED")])
    assert actual == expected, (
        f"Unreviewed plain constructors: {actual - expected}\n"
        f"Stale exceptions: {expected - actual}\nSee {report}"
    )
    print(f"PASS: {len(sites)} reviewed native constructors in {report}")


check_plain_sites()

config = configparser.ConfigParser()
config.read(ROOT / "Config/DefaultScalability.ini")
# Snapshot of explicit unit-scale package thresholds, one per world family.
cases = [
    (0.21281, 232, 0.075, 0.029),  # Art/PortoGaia SM_BridgeDetail_MariaBuffer
    (0.39211, 212, 0.12, 0.04),  # Art/Town SM_Room_Books3
    (172.91513, 21920, 0.68, 0.32),  # Environments/Arrabida SM_Arrabida
    (14.45548, 45775, 0.43, 0.19),  # Environments/CafeVilar SM_CafeVilar
    (0.17183, 118, 0.3, 0.12),  # Environments/Cave SM_CaveClock
    (25.35498, 51362, 0.51, 0.19),  # Environments/CedarEstate SM_Exterior
    (25.16293, 28577, 0.51, 0.19),  # Environments/Clerigos SM_Clerigos
    (0.10423, 752, 0.049, 0.016),  # Environments/Electronics SM_Product_camera
    (0.21523, 912, 0.22, 0.1),  # Environments/Farm SM_Coca_Cutting
    (41.23487, 44856, 0.68, 0.32),  # Environments/Felgueiras SM_Felgueiras
    (1.00381, 160, 0.1, 0.0),  # Environments/Ground SM_Kerb_C
    (1.03675, 748, 0.28, 0.1),  # Environments/Guindais SM_GuindaisAxleDown
    (3.86274, 45684, 0.32, 0.105),  # Environments/Herbarium SM_Herbarium_4_L1
    (0.06031, 10, 0.3, 0.12),  # Environments/Homes SM_HomeSocket
    (21.63291, 35982, 0.4, 0.15),  # Environments/HouseY SM_Residence
    (150.32611, 10540, 0.68, 0.32),  # Environments/Infante SM_Infante
    (0.04914, 140, 0.32, 0.12),  # Environments/Interiors SM_MarketGoods_Tangerine
    (0.07225, 892, 0.046, 0.016),  # Environments/LegendaryJeweller SM_JewellerRing
    (157.09402, 42120, 0.68, 0.32),  # Environments/MariaPia SM_MariaPia
    (0.27269, 72, 0.3, 0.1),  # Environments/Matine SM_FilmCan
    (0.07289, 76, 0.3, 0.12),  # Environments/Neighbourhood SM_PlotGateBox_Siren
    (8.38459, 29076, 0.3, 0.125),  # Environments/Pharmacy SM_Pharmacy
    (0.03442, 92, 0.02, 0.006),  # Environments/Pipas SM_BetChip
    (0.35427, 194, 0.3, 0.1),  # Environments/Plantation SM_PlantationRotor
    (2.20955, 347, 0.3, 0.09),  # Environments/Plants SM_LotOrange
    (2.25479, 2076, 0.32, 0.095),  # Environments/Porto07 SM_Cabin
    (19.25283, 91724, 0.43, 0.19),  # Environments/Porto10 SM_Bolhao
    (20.60158, 39118, 0.43, 0.19),  # Environments/Porto11 SM_Porto11
    (20.72855, 30092, 0.43, 0.19),  # Environments/Porto12 SM_PalacioBolsa
    (17.61558, 9308, 0.52, 0.23),  # Environments/Porto14 SM_Chapel
    (10.69318, 20556, 0.3, 0.125),  # Environments/PortoH2 SM_PortoH2
    (0.055, 340, 0.32, 0.12),  # Environments/PurpleHouse SM_PurpleKey
    (0.02129, 250, 0.04, 0.018),  # Environments/PurpleJeweller SM_PJ_Ring
    (20.96811, 22433, 0.51, 0.19),  # Environments/SaoBento SM_SaoBento
    (26.02936, 17714, 0.32, 0.11),  # Environments/SerraPilar SM_SerraPilar
    (0.03199, 2496, 0.1, 0.035),  # Equipment/Cocaine SM_Cocaine
    (0.28328, 10878, 0.35, 0.16),  # Equipment/Duffel SM_Duffel
    (0.22832, 33292, 0.1, 0.035),  # Equipment/SM_Jack SM_Jack
    (0.14528, 17912, 0.1, 0.035),  # Equipment/SM_Rescue SM_Rescue
    (0.15913, 80000, 0.1, 0.035),  # Equipment/SM_Teapot SM_Teapot
    (0.02805, 56, 0.3, 0.12),  # Equipment/Terminal SM_Terminal_Plug
    (3.79909, 44348, 0.42, 0.2),  # Equipment/TradeTruck SM_TradeTruck
    (21.50653, 54504, 0.43, 0.19),  # Maps/Porto18 SM_BeiraRio
    (17.14902, 15448, 0.51, 0.22),  # Maps/Porto27 SM_Porto27_Tavern
    (21.89712, 27304, 0.35, 0.14),  # Maps/PortoGaia SM_Carmo
    (0.143, 236, 0.32, 0.12),  # Market water
    (0.67, 54, 0.55, 0.2),  # GPU instance box radius
    (0.65231, 54, 0.55, 0.2),  # Ranch SM_RanchHayBale
]
source = ['#include "Source/Pryors/Visuals/PryorsSceneryRange.h"', """
using namespace PryorsSceneryRange;
constexpr bool Check(float r, int tris, float a, float b, int view, float lod, float foliage)
{
    const float normal[] = {10,11,13,15};
    const float small[] = {4,4.5f,5,6};
    const float minimum = r<=.16f ? small[view] : normal[view];
    for (int h=0; h<2; ++h)
    for (int i=0; i<3; ++i)
    {
        const float initial=i==0 ? 1.f : i==1 ? .75f : 20.f;
        const float scale=Scale(initial,r,a,b,tris,view,lod,foliage,h!=0);
        if (Scale(scale,r,a,b,tris,view,lod,foliage,h!=0)!=scale) return false;
        const auto apply=[=](int preset,float distance,float trees) {
            return Scale(initial,r,a,b,tris,preset,distance,trees,h!=0);
        };
        float current=apply(3,.8f,1.25f);
        const float epic=current;
        current=apply(0,1.6f,.625f);
        if (current*(h ? .625f : 1.f/1.6f)>epic*(h ? 1.25f : 1.f/.8f)+.001f) return false;
        current=apply(3,.8f,1.25f);
        if (current!=epic) return false;
        const float unit=1.6578046f*r*(h ? foliage : 90.f/94.f/lod);
        if (tris==54 && scale*unit/a+.001f<First(54,view)) return false;
        if (scale<initial || scale*unit/a+.001f<minimum) return false;
        if (b>0 && scale*unit/b+.001f<2*minimum) return false;
    }
    return true;
}
static_assert(Scale(3,0,.5f,.2f,20,1,1,1,false)==3);
static_assert(Scale(1,1,.3f,.25f,20,3,1,1,false)>Scale(1,1,.3f,0,20,3,1,1,false));
"""]
for q, floor in enumerate((14, 17, 21, 26)):
    section = config[f"ViewDistanceQuality@{q}"]
    lod = float(section["r.StaticMeshLODDistanceScale"])
    foliage = float(section["foliage.LODDistanceScale"])
    source.append(f"static_assert(First(54,{q})=={floor});")
    source.append(f"static_assert(First(54,{q},.1f,true)==First(5001,{q}));")
    source.append(f"static_assert(First(236,{q},.143f)=={(4,4.5,5,6)[q]});")
    for radius, triangles, first, second in cases:
        source.append(f"static_assert(Check({radius}f,{triangles},{first}f,{second}f,{q},{lod}f,{foliage}f));")
    for triangles in (200, 201, 1000, 1001, 5000, 5001):
        if q:
            source.append(f"static_assert(First({triangles},{q})>First({triangles},{q-1}));")
# Render data from the ranch, lot plants and a parked assembly. A new
# multi-level obstacle needs no asset registration, even with a lossy LOD1.
fixtures = [
    ("fence", 3.434, 1.305, 78, 1.839, .55),
    ("hedge", 8.46, 2.47, 352, 4.45, .35),
    ("bale", 1.10, .453, 54, .67, .55),
    ("cart", 2.98, 1.27, 1068, 1.80, .55),
    ("planter", 3.06, .50, 50, 1.67, .55),
    ("bench", 1.72, .47, 72, .93, .55),
    ("oak", 4.1, 4.5, 1936, 2.619, .3),
    ("adlerBay", .1, .1, 1579, 2.26989, .363182),
    ("unreviewed obstacle", .48, .85, 9000, .50, .65),
]
source.append("""
static_assert(!Cover(.12f,.18f,0,320,false,false));
static_assert(!Cover(.6f,.45f,0,6,false,false));
static_assert(Cull(0,1,.4f)==0 && Cull(180000,1,.4f)==180000);
static_assert(Cover(30.f,1.95f,0.f,200,false,false));
static_assert(Elevated(47.2f,43.f) && !Elevated(47.2f,46.f));
static_assert(!Cover(1.92f,.136f,4.2f,88,false,false));
static_assert(Cheap(1936,1) && !Cheap(1936,1500));
static_assert(First(1579,3,2.27f,true)==15);
static_assert(!Cover(.45f,.40f,3.f,200,false,false));
static_assert(Fight==200 && Visibility==600 && Vegetation==75);
static_assert(Reach(.38f,.30f)==200 && Reach(.4f,.9f)==600);
static_assert(Reach(3.43f,.35f)==600 && Reach(.18f,4.f)==600);
static_assert(Reach(.1f,.1f,true)==600);
static_assert(Cull(50000,1,1,Fight)==50000);
static_assert(Cull(1,2,.4f,Parked)==25000);
static_assert(Cull(1,1,1,Fight)==21100);
static_assert(Cull(1,1,1,Visibility)==61100);
static_assert(!PinBatch(.2f,1));
static_assert(PinBatch(.1f,103));
static_assert(!PinBatch(.1f,102));
""")
for name, width, height, count, radius, screen in fixtures:
    assembly = "true" if name == "adlerBay" else "false"
    reach = f"Reach({width},{height},{assembly})"
    shape = "Vegetation" if name in ("oak", "hedge") else "Fight"
    source.append(f"static_assert(Cover({width},{height},0,{count},false,{assembly}));")
    for q in range(4):
        section = config[f"ViewDistanceQuality@{q}"]
        view = float(section["r.ViewDistanceScale"])
        lod = float(section["r.StaticMeshLODDistanceScale"])
        foliage = float(section["foliage.LODDistanceScale"])
        source.append(f"static_assert(Cull(13600,{radius},{view},{reach})*{view} > 100*({reach}+{radius}));")
        for hierarchical, factor in [(False, lod), (True, 1/foliage)]:
            # Both distance and projected size are monotone between endpoints.
            unit = min((16/9)/math.tan(math.radians(fov/2))/(1 if hierarchical else fov/90)
                       for fov in [*range(58,86),94])
            scale = f"CombatScale(1,{radius},{radius},{screen},{factor},{shape},{str(hierarchical).lower()})"
            source.append(f"static_assert({scale}*{unit}*{radius}/({screen}*{factor}) > {shape}+{radius});")
            source.append(f"static_assert(CombatScale({scale},{radius},{radius},{screen},{factor},{shape},{str(hierarchical).lower()})=={scale});")
assert "Cover(Part,World,Triangles,false,I==0)" in implementation
assert "if (!Probe ||" in implementation
assert "Part.GetWorld() && Part.GetWorld()" not in implementation
assert "Row && !Row->Outline" in implementation
assert implementation.count("PryorsSceneryRange::CombatScale(") == 3
assert "Part.SetForcedLodModel(1)" in implementation
assert "SetCullDistances(" in implementation and "SetCachedMaxDrawDistance(" in implementation
compiler = shutil.which("clang++") or shutil.which("g++") or shutil.which("cl")
if not compiler:
    vs = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio"
    compiler = str(max(vs.glob("*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe")))
args = ["/nologo", "/std:c++17", "/Zs", "/I."] if Path(compiler).stem == "cl" else ["-std=c++17", "-fsyntax-only", "-I."]
with tempfile.TemporaryDirectory(dir=OUT) as folder:
    test = Path(folder) / "distance.cpp"
    test.write_text("\n".join(source), encoding="utf8")
    subprocess.run([compiler, *args, str(test)], cwd=ROOT, check=True)
print(f"PASS: {len(cases)} fixtures, four presets, both scale paths, three starting scales")
print(f"PASS: {len(fixtures)} cover fixtures, 75/200 m shape, 200/600 m visibility, 58-85 and 94 degrees, four presets")

# A new asset may have the same triangle count but a different silhouette.
# Report every new static mesh for inspection, even before its bounds are known.
inventory = OUT / "data.json"
reviewed = set(json.loads(inventory.read_bytes())) if inventory.exists() else set()
content = ROOT / "Content"
pending = sorted(
    path.relative_to(content).with_suffix("").as_posix()
    for path in (content / "Pryors").rglob("SM_*.uasset")
    if path.relative_to(content).with_suffix("").as_posix() not in reviewed
)
with (OUT / "cover_review.csv").open("w", newline="", encoding="utf8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["mesh", "review"])
    for mesh in pending:
        writer.writerow([mesh, "Check dimensions, collision, culling and both sides of each lower level"])
print(f"Cover inventory: {len(pending)} unreviewed packages in {OUT / 'cover_review.csv'}")

# Verify the generated decisions against the audited packages, including
# anonymous display geometry. The summary stores maxima over all views.
import hashlib
proof = json.loads((ROOT / "Tests/scenery_proof.json").read_text())
for path, digest in proof.items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"Repeat band audit for {path}"
print("PASS: audited source packages and generated bands")
with (ROOT / "Tests/scenery_cost.csv").open(newline="") as stream:
    samples = list(csv.DictReader(stream))
assert len({(s["scene"], s["quality"]) for s in samples}) == len(samples) == 52
failed = []
for r in samples:
    assert int(r["views"]) > 0
    divisor = 5 if r["scene"] in {"PortoGaia map", "Neighbourhood"} else 10
    for sample in ("stress", "p95"):
        for metric, minimum, scale in (("t", 30000, divisor), ("b", 25, 20)):
            baseline = int(r[f"{sample}_{metric}0"])
            current = int(r[f"{sample}_{metric}7"])
            cap = baseline + max(minimum, baseline // scale)
            if current > cap:
                failed.append((r["scene"], r["quality"], sample, metric, current, cap))
if failed:
    for scene, quality, sample, metric, current, cap in failed:
        print(f"{scene} {quality} {sample} {metric}: {current} > {cap}")
    raise SystemExit(f"FAIL: {len(failed)} budget comparisons over cap")
print("PASS: stress camera and 95th percentile budgets")
