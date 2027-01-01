"""Independent floor probes on serialized float32 heights and the adjacent stand."""
import contextlib
import io
import sys
sys.dont_write_bytecode=True
from contact import *

report=json.loads((HERE/"report.json").read_bytes())
data=json.loads((HERE/"contact.json").read_bytes())
digest=hashlib.sha256(ZONE.read_bytes()).hexdigest()
assert digest==report["zone_sha256"]==data["zone_sha256"] and len(report["fbx"])==7

def index(tris):
    bins=defaultdict(list)
    for t in tris.tolist():
        x,y,_=zip(*t)
        for i in range(math.floor(min(x)),math.floor(max(x))+1):
            for j in range(math.floor(min(y)),math.floor(max(y))+1):
                bins[i,j].append(t)
    def sample(x,y):
        h=interpolate(bins[math.floor(x),math.floor(y)],x,y)
        assert h is not None,("missing floor",x,y)
        return h
    return sample

v,f=load(0)
v=v.astype(np.float32).astype(float)
render=index(v[f[trim(v,f)]])
physical=np.asarray(data["vertices"])[data["faces"]]
plane(physical)
contact=index(physical)

def probe(points,offsets,closed=True):
    points=[p[:2] for p in points]
    if closed:points.append(points[0])
    errors=[]
    for (a,b),(c,d) in zip(points,points[1:]):
        length=math.hypot(c-a,d-b)
        steps=math.ceil(length/.10)
        for offset in offsets:
            for j in range(steps+1):
                x=a+(c-a)*j/steps-(d-b)*offset/length
                y=b+(d-b)*j/steps+(c-a)*offset/length
                errors.append(100*abs(render(x,y)-contact(x,y)))
    assert max(errors)<=2
    return dict(samples=len(errors),missing=0,max_error_cm=max(errors))

seams=dict(yard=probe(raw[:88],[-.01,0,.01]),edge=probe(zone["edge"],[-.99*bank,-.01,0,.01,.99*bank]))
for name,line,width in zip(("way_up","fighters_way","second_exit"),tracks,radii):
    seams[name]=probe(line,[-width,0,width],False)
print("SEAMS",seams,flush=True)
report["seams"]=seams

# Cross the full transverse contact line at the base of each ground flight,
# at its return to earth and at the start of the bridge.
def transverse(x,y,h,width,direction):
    dx,dy=direction
    count=math.ceil(width/.025)
    samples=[(x-dy*w,y+dx*w) for w in np.linspace(-width/2,width/2,count+1)]
    on_screen=max(abs(render(a,b)-h) for a,b in samples)*100
    on_sheet=max(abs(contact(a,b)-h) for a,b in samples)*100
    assert max(on_screen,on_sheet)<2,(x,y,on_screen,on_sheet)
    return dict(samples=len(samples),visible_to_level_cm=on_screen,contact_to_level_cm=on_sheet)

joins=seams["earth_joins"]={}
for s in zone["stairs"]:
    if s["name"].startswith("link_"):continue # gallery to stand, verified by walk.py
    x,y,z=s["foot"]
    dx,dy=s["direction"]
    joins[s["name"]+"_foot"]=transverse(x,y,z,s["width"],s["direction"])
    if s in flights:
        run=s["steps"]*s["tread"]
        joins[s["name"]+"_top"]=transverse(x+dx*run,y+dy*run,z+s["rise"]*s["steps"],s["width"],s["direction"])
joins["bridge"]=transverse(*approach[-1],up["bridge_width"],flights[-1]["direction"])
print("EARTH JOINS",joins)

# Read the current GuardRing search spacings from the hill branch. Placement
# always comes from zone.json. This tests the ground, not pawn occupancy.
bout=ROOT/"Source/Pryors/Gameplay/Equipment/PryorsBout.cpp"
plan=ROOT/"Source/Pryors/Visuals/PryorsMatinePlan.h"
code=bout.read_text(encoding="utf-8-sig")
assert "Hill::ExitSite(K)" in code and "Base+Up,Base-Up,ECC_Pawn" in code
reach=float(re.search(r"FVector Up\(0,0,([\d.]+)\)",code)[1])
limit=float(re.search(r"Abs\(Floor.ImpactPoint.Z-Base.Z\)>([\d.]+)",code)[1])
sites=int(re.search(r"K<(\d+);.*?Hill::ExitSite\(K\)",code.split("bool APryorsBout::GuardRing()")[1],re.S)[1])
pattern=(r"return\{(-[\d.]+)-([\d.]+)\*\(I<(\d+)\?I/6:\(I-\3\)/2\),"
         r"\(I%2\?1:-1\)\*\(I<\3\?([\d.]+)\+([\d.]+)\*\(\(I%6\)/2\):([\d.]+)\)\};")
params=re.search(pattern,re.sub(r"\s+","",plan.read_text(encoding="utf-8-sig")))
assert params,"Review updated exit site formula"
start,spacing,pivot,lane,pitch,wing=map(float,params.groups())
ring=zone["ring"]
cx,cy=ring["centre"]
theta=math.radians(ring["turn_degrees"])
cs,sn=math.cos(theta),math.sin(theta)
candidates=[]
for k in range(sites):
    u=(start-spacing*(k//6 if k<pivot else (k-pivot)//2))/100
    w=(1 if k%2 else -1)*(lane+pitch*((k%6)//2) if k<pivot else wing)/100
    # Actor yaw is 90 degrees minus the plan angle. World axes swap in yard space.
    x,y=cx+cs*u+sn*w,cy+sn*u-cs*w
    visual,actual=[100*(fn(x,y)-ring["height"]) for fn in (render,contact)]
    assert abs(visual-actual)<=2
    candidates.append(dict(k=k,visual_cm=visual,contact_cm=actual,in_range=abs(actual)<=min(reach,limit)))
report["guard_ring"]=dict(in_range=sum(p["in_range"] for p in candidates),points=candidates,
    max_error_cm=max(abs(p["contact_cm"]) for p in candidates),
    inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (bout,plan)})
print("GUARD_RING",report["guard_ring"]["in_range"],"/",sites,report["guard_ring"]["max_error_cm"],flush=True)
assert all(p["in_range"] for p in candidates),[p for p in candidates if not p["in_range"]]

# Run the stand owner's read-only tests against the same contact.json.
stand=HERE.parent/"stand"
paths=[stand/name for name in ("walk.py","model/prop.json","model/stairs.json","model/audit.json")]
def inputs():
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
files=inputs()
log=io.StringIO()
try:
    with contextlib.redirect_stdout(log):
        runpy.run_path(str(paths[0]),run_name="__main__")
except SystemExit as result:
    assert not result.code,"Stand contact checks failed"
finally:
    output=log.getvalue()
    print(output)
    (HERE/"walk-contact.log").write_text(output,encoding="utf-8")
assert files==inputs() and hashlib.sha256(ZONE.read_bytes()).hexdigest()==digest
assert f"Ground contact triangles {len(physical)}" in output
routes=dict(re.findall(r"^PASS (.*?) samples (\d+)",output,re.M))
assert routes and "FAIL" not in output
seams["stand"]=dict(inputs=files,paths=len(routes),samples=sum(map(int,routes.values())),
    foot_error_cm=float(re.search(r"Maximum foot contact error cm (\S+)",output)[1]))
(HERE/"report.json").write_text(json.dumps(report,indent=2))
print("GROUND_CHECK_PASS",digest)
