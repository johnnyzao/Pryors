"""Install V3 on surviving scenery shells after all gameplay substitutions."""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import json
import sys
import time
import unreal as u

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
sys.path[:0]=[str(HERE),str(ROOT/'Tools')]
sys.dont_write_bytecode=True
import facades
import build_porto_gaia as city
import stone

TAG='PortoStreetV3'
ART='/Game/Pryors/Art/Town/PortoV3/SM_'
LEVEL=ROOT/'Content/Pryors/Maps/PortoGaia.umap'
RIVER=ROOT/'Assets/Maps/PortoGaia/River'
WALLS=('ivory','sand','salmon','oat','pearl')
actors=city.actors

def modules(save):
    import joinery
    import opening_assets
    result={}
    for name,faces in json.loads((HERE/'kit.json').read_text()).items():
        path=ART+name
        if name in joinery.KEYS:
            if not city.assets.does_asset_exist(path):
                assert save, path
                opening_assets.update(name,opening_assets.material())
            asset=city.load(path)
            assert asset.get_num_lods()==2
            for i in range(2):
                assert asset.get_num_triangles(i)==len(joinery.build(name,i==0)),name
                assert opening_assets.sub.get_lod_material_slot(asset,i,0)==1
            result[name]=asset
            continue
        if city.assets.does_asset_exist(path):
            asset=city.load(path)
        else:
            mesh=u.DynamicMesh()
            buf=u.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[u.Vector(x*100,y*100,z*100) for tri,uv in faces for x,y,z in tri]
            buf.uv0=[u.Vector2D(*uv) for tri,uv in faces for p in tri]
            buf.triangles=[u.IntVector(j,j+1,j+2) for j in range(0,len(faces)*3,3)]
            mesh.append_buffers_to_mesh(buf,0)
            mesh.set_per_face_normals()
            opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opt.enable_collision=False
            asset,status=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
            assert asset and status==u.GeometryScriptOutcomePins.SUCCESS
            asset.set_material(0,city.load(facades.FOZ+'M_Street'))
            if save:
                assert city.assets.save_loaded_asset(asset,only_if_is_dirty=False)
        assert asset.get_num_triangles(0)==len(faces),(name,asset.get_num_triangles(0),len(faces))
        result[name]=asset
    return result

def read_plan():
    buildings=json.loads((RIVER/'layout.json').read_text(encoding='utf8'))['buildings']
    skip=set(range(len(buildings)))-set(int(key.split('/')[0]) for key in facades.DOORS)
    assert len(buildings)==561 and len(skip)==22
    return {i:b for i,b in enumerate(buildings) if i not in skip}

def index(plan):
    centres={}
    roofs={}
    for i,b in plan.items():
        a,c,e=b['p'][:3]
        x,y=[(v+t)/2 for v,t in zip(a,e)]
        centres[round(x,1),round(y,1)]=i
        normal=(c[0]-a[0])*(e[1]-c[1])-(c[1]-a[1])*(e[0]-c[0])
        for sign in (-1,1):
            px,py=[(v+t)/2+sign*(t-q)/4 for v,q,t in zip(a,c,e)]
            roofs[round(px,1),round(py,1)]=(i,-sign if normal>0 else sign)
    assert len(centres)==539 and len(roofs)==1078
    return centres,roofs

def surfaces(plan,write):
    centres,roofs=index(plan)
    bodies=set()
    slopes=Counter()
    panes=0
    for actor in actors.get_all_level_actors():
        if not isinstance(actor,u.PryorsScenery) or actor.actor_has_tag(TAG):continue
        fields=actor.get_actor_label().split()
        if len(fields)!=4 or fields[0]!='Porto':continue
        color=fields[1]
        if color not in WALLS+('terracotta','shade'):continue
        c=actor.get_editor_property('pieces')
        count=c.get_instance_count()
        if not count:continue
        if not c.is_query_collision_enabled():
            if color=='shade':
                panes+=count
                if write:
                    actor.modify()
                    c.modify()
                    c.set_visibility(False)
                    c.set_cast_shadow(False)
                else: assert not c.get_editor_property('visible')
            continue
        if color=='shade':continue
        material=city.load(facades.TOWN+('Roof_terracotta' if color=='terracotta' else 'Wall_'+color))
        other=[]
        if write:
            actor.modify()
            c.modify()
        for j in range(count):
            t=c.get_instance_transform(j,world_space=True)
            pos=t.translation
            key=(round(pos.x/100,1),round(pos.y/100,1))
            table=roofs if color=="terracotta" else centres
            if key not in table and (color=='terracotta' or t.scale3d.z>=1):
                key=min(table,key=lambda point:dist(point,key))
                assert dist(key,(pos.x/100,pos.y/100))<.09
            if color=='terracotta':
                lot,sign=roofs[key]
                slopes[lot]+=1
                if lot in facades.RUNTIME_SITES:continue
                r=t.rotation.rotator()
                if sign*r.pitch<0:
                    assert write
                    r.pitch=-r.pitch
                    t.rotation=r.quaternion()
                    assert c.update_instance_transform(j,t,True,True,True)
            elif t.scale3d.z<1:
                assert color=='pearl'
                other.append((j,t))
            else:
                lot=centres[key]
                assert lot not in bodies and WALLS[lot%5]==color
                bodies.add(lot)
        if len(other)==count:continue
        if write:
            if other:
                # The original builder batches bridge kerbs with pearl walls.
                city.group('Access kerb '+actor.get_name(),city.load('/Engine/BasicShapes/Cube'),
                           c.get_material(0),[t for j,t in other],solid_block=True,extra=['PortoAccessKerb'])
                for j,t in reversed(other):assert c.remove_instance(j)
            c.set_material(0,material)
        else:
            assert c.get_material(0)==material and not other
    assert slopes==Counter({i:2 for i in bodies}), (len(slopes),len(bodies))
    expected=sum(2*max(1,int(dist(*plan[i]['p'][:2])/3.5))*plan[i]['floors'] for i in bodies)
    assert panes==expected,(panes,expected)
    u.log(f'V3 shells={len(bodies)} windows replaced={panes} custom lots={sorted(set(plan)-bodies)}')
    return bodies

def place(save=False):
    plan=read_plan()
    kit=modules(save)
    granite=stone.build(save)
    previous=[a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    if previous:assert actors.destroy_actors(previous)
    active=surfaces(plan,True)
    reserved=set(json.loads((RIVER/'game.json').read_text(encoding='utf8'))['reserved'])
    # Some gameplay lots retain a source shell until their own installer runs.
    active=facades.active_lots(active,reserved)
    u.log(f'V3 scenery={len(active)} dedicated={sorted(set(plan)-active)}')
    groups=defaultdict(list)
    for i in sorted(active):
        for name,params in facades.parts(i,plan[i]):
            x,y=params[:2]
            groups[name,int(x//320),int(y//320)].append(city.transform(*params))
    totals=Counter()
    for (name,x,y),items in groups.items():
        cube=name in ('Stone_granite','Trim_cloud')
        mesh=city.load('/Engine/BasicShapes/Cube') if cube else kit[name]
        mat=granite if name=='Stone_granite' else city.load(facades.TOWN+name if cube else facades.FOZ+'M_Street')
        city.group(f'Street {name} {x} {y}',mesh,mat,items,shadow=False,
                   reach_m=0 if name in ('Gable','Stone_granite') else 180,extra=[TAG])
        totals[name]+=len(items)
    actors.select_nothing()
    u.log(f'V3 groups={len(groups)} totals={dict(totals)}')
    return totals

def verify(totals):
    plan=read_plan()
    centres,_=index(plan)
    coverage=defaultdict(set)
    active=surfaces(plan,False)
    active=facades.active_lots(active,json.loads((RIVER/'game.json').read_text(encoding='utf8'))['reserved'])
    actual=Counter()
    for a in actors.get_all_level_actors():
        if not a.actor_has_tag(TAG):continue
        c=a.get_editor_property('pieces')
        assert not c.is_query_collision_enabled() and c.get_material(0)
        name=a.get_actor_label().split()[1]
        actual[name]+=c.get_instance_count()
        if name in ('Stone_granite','Gable','Trim_cloud'):
            for j in range(c.get_instance_count()):
                pos=c.get_instance_transform(j,world_space=True).translation
                xy=(pos.x/100,pos.y/100)
                key=(round(xy[0],1),round(xy[1],1))
                if key not in centres:key=min(centres,key=lambda point:dist(point,xy))
                lot=centres[key]
                assert dist(key,xy)<.09 and lot in active and lot not in coverage[name],(lot,name)
                coverage[name].add(lot)
    for name in ('Stone_granite','Gable','Trim_cloud'):
        assert coverage[name]==active,(name,active-coverage[name])
    assert 15 not in coverage['Stone_granite']
    u.log(f'V3 exact coverage={len(active)} C1 clear')
    assert actual==totals and actual['Gable']==actual['Stone_granite']==len(active)
    u.log('V3 VERIFIED '+str(dict(actual)))

def install():
    stamp=LEVEL.stat().st_mtime_ns
    assert city.levels.load_level(city.MAP)
    retained={a.get_name() for a in actors.get_all_level_actors() if not a.actor_has_tag(TAG)}
    totals=place(True)
    verify(totals)
    assert retained.issubset({a.get_name() for a in actors.get_all_level_actors()})
    for attempt in range(24):
        if LEVEL.stat().st_mtime_ns!=stamp:
            raise RuntimeError('Concurrent Porto update. Reload before saving.')
        if city.levels.save_current_level():
            break
        time.sleep(5)
    else:
        raise RuntimeError('The Porto level is still locked')
    assert city.levels.load_level(city.MAP)
    verify(totals)
    u.log('V3 INSTALLED')

if __name__=='__main__':
    install()

