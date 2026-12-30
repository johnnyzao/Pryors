"""Final PortoGaia installation pass, after the 35 site installers and street V3."""
import hashlib
from collections import Counter
import json
import importlib
import os
import runpy
from pathlib import Path
import shutil
import sys
import traceback
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'Assets/Maps/PortoGaia'
LEVEL = '/Game/Pryors/Maps/PortoGaia'
TRIAL = '/Game/Developers/PortoDistricts/PortoGaia'
REHEARSAL = ROOT/'Content'/(TRIAL.removeprefix('/Game/')+'.umap')
FILE = ROOT / 'Content/Pryors/Maps/PortoGaia.umap'
sys.dont_write_bytecode = True
sys.path[:0] = [str(p) for p in (ROOT/'Tools', ART/'River/Facades', ART/'River/Laundry',
                  ART/'Stadium/Grand', ART/'Stadium/Apron', ART/'LandmarkFinishes', ART/'StreetLinks',ART/'Districts')]
import finishes
import porto_24_boavista as junction

EDITOR = ue.EditorLoadingAndSavingUtils
ACT = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LIB = ue.EditorAssetLibrary
GRAND = '/Game/Pryors/Art/PortoGaia/Stadium/SM_StadiumGrand'
DETAILS = (
    ('StationHall','detail_station'),
    ('LandmarkFinishes','trim'),
    ('Boavista/Detail','detail_boavista'),
    ('CasaDaMusica/Detail','detail_music'),
    ('MarketsDetail','detail_markets'),
    ('QuayDetail','detail_quay'),
    ('LiteraryDetail/BookshopHall','detail_bookshop'),
    ('LiteraryDetail','detail_literary'),
    ('BridgeDetail','detail_bridges'),
    ('SerraDetail','detail_serra'),
    ('FozDetail','detail_foz'),
    ('GuindaisDetail','detail_guindais'),
    ('CafeDetail/Expanded','detail_cafe'),
)


def districts(mode,report):
    import courts, music_walk, fronts, forecourt
    modules = [courts,music_walk,fronts,forecourt]
    for folder,name in [('Districts','avenue'),*DETAILS,
                        ('Districts','music_square'),('Districts','station_walk'),
                        ('Districts','arcades'),('Districts','market_walk'),
                        ('Districts','morro_walk'),('Districts/Blocks','blocks'),
                        ('Districts/Plaster','plaster'),('Districts/Depth','install_depth'),
                        ('Districts/Shore','coast_rim'),('Selling','selling'),
                        ('Districts','lighting')]:
        directory=ART/folder
        if mode=='trial' and (not (directory/(name+'.py')).exists() or
              (name.startswith('detail_') and not (directory/'HANDOFF.md').exists()
               and not (name=='detail_bookshop' and (directory.parent/'HANDOFF.md').exists()))):
            report.setdefault('pending',[]).append(name)
            continue
        sys.path.insert(0,str(directory))
        module=importlib.import_module(name)
        assert Path(module.__file__).parent.resolve()==directory.resolve()
        modules.append(module)
    if mode=='trial' and (not (ART/'Districts/stock.json').exists()
            or any(not (ART/folder/'interior.json').exists() for folder in
                   ('StationHall','CasaDaMusica/Detail','Stadium/Grand'))
            or any(m in report.get('pending',[]) for m in ['detail_music','detail_station'])):
        report.setdefault('pending',[]).append('interiors')
    else:
        import interiors
        modules.append(interiors)
    return modules


def round_stadium():
    import import_grand
    export=ART/'Stadium/Grand/Grand.json.gz'
    package=ROOT/'Content/Pryors/Art/PortoGaia/Stadium/SM_StadiumGrand.uasset'
    if not package.exists() or export.stat().st_mtime>package.stat().st_mtime:
        import_grand.build()
    bounds=LIB.load_asset(GRAND).get_bounding_box()
    return abs(bounds.max.x-3300)<.5 and abs(bounds.max.y-3900)<.5


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assets():
    import import_grand
    ue.log('LANDMARKS stadium')
    stadium = import_grand.build()
    ue.log('LANDMARKS junction')
    ring = junction.build(ue,central=True)
    ue.log('LANDMARKS materials')
    surfaces = finishes.build(ue,rebuild=True)
    ue.SystemLibrary.execute_console_command(None,'AssetCompilingManager.FinishAllCompilation')
    return dict(stadium=stadium.get_path_name(),junction=ring.get_path_name(),materials=surfaces)


def load(level):
    world=EDITOR.load_map(level)
    assert world and world.get_path_name().startswith(level+'.')
    return world


def inventory():
    return dict(sorted(Counter(str(t) for a in ACT.get_all_level_actors()
        for t in a.tags if str(t).startswith('Porto')).items()))


def install(mode,report,out):
    failures={}
    import access
    import placement
    import plan
    if mode=='apply':
        trial=json.loads(Path(os.environ['PORTO_TRIAL']).read_bytes())
        assert trial['mode']=='trial' and trial['verified'] and not trial.get('pending')
        assert trial['baseline']==report['baseline'] and not trial.get('failures')
        assert trial['rehearsal']==digest(REHEARSAL)
    # Promote the exact reopened assembly rather than rebuilding the actors
    # against partially initialised collision on a second editor startup.
    world=load(TRIAL if mode=='apply' else LEVEL)
    ue.SystemLibrary.execute_console_command(world,'Editor.AsyncStaticMeshCompilationFinishAll')
    before=inventory()
    full=mode!='core'
    if full:
        import install_links
        import apron
        additions=districts(mode,report)
        if mode=='trial':
            ue.SystemLibrary.execute_console_command(world,'Editor.AsyncStaticMeshCompilation 0')
            # Only reuse a completed assembly. The normal verification of every
            # actor, slot and route still runs after the level is reopened.
            reuse=set()
            if os.environ.get('PORTO_REUSE'):
                previous=json.loads(Path(os.environ['PORTO_REUSE']).read_bytes())
                assert previous['verified'] and previous['mode']=='trial'
                assert previous['baseline']==report['baseline']
                assert previous['rehearsal']==digest(REHEARSAL)
                reuse={'trim','detail_boavista','detail_markets','detail_quay',
                       'detail_bookshop','detail_literary','detail_bridges',
                       'detail_foz','detail_guindais'}
                assert all(n+'_check' in previous for n in reuse)
                report['reused']=sorted(reuse)
            if not round_stadium():
                report.setdefault('pending',[]).append('Grand')
            for entry in additions:
                if hasattr(entry,'build') and entry.__name__!='coast_rim' and entry.__name__ not in reuse:
                    ue.log('LANDMARKS build '+entry.__name__)
                    try:
                        entry.build(ue)
                    except Exception:
                        key = entry.__name__+'_build'
                        failures[key] = traceback.format_exc()
                        ue.log_warning('LANDMARKS failed '+key+' '+failures[key][-600:])
    level=LEVEL
    if mode=='apply':
        assert digest(FILE)==report['baseline'] and digest(REHEARSAL)==trial['rehearsal']
        shutil.copy2(FILE,out/'PortoGaia.before.umap')
        report['source_rehearsal']=trial['rehearsal']
        report['streets']=trial['streets']
    elif mode!='check':
        level=TRIAL
        # All placement happens in memory. Keep the last working rehearsal on
        # disk until its replacement has passed the installers.
    if mode not in ('check','apply'):
        report['placement']=placement.place()
        if full:
            surface=apron.build(ue) if mode=='trial' else LIB.load_asset('/Game/Pryors/Art/PortoGaia/Stadium/SM_StadiumApron')
            assert surface
            if not placement.tagged('PortoStadiumApron'):
                actor=ACT.spawn_actor_from_class(ue.StaticMeshActor,placement.v(*plan.STADIUM[:3]),ue.Rotator(yaw=plan.STADIUM[3]))
                actor.set_actor_label('Stadium promenade')
                actor.set_editor_property('tags',['FozWorld','PortoStadiumApron'])
                actor.static_mesh_component.set_static_mesh(surface)
                actor.static_mesh_component.set_collision_profile_name('BlockAll')
            shapes=plan.outlines()
            import selling
            report['streets']=install_links.place(excluded_lots=tuple(shapes),
                exclusions=[p for p in shapes.values() if p]+selling.exclusions())
            for entry in additions:
                ue.log('LANDMARKS place '+entry.__name__)
                try:
                    report[entry.__name__]=entry.place(ue)
                except Exception:
                    if mode!='trial':
                        raise
                    key=entry.__name__+'_placement'
                    failures[key]=traceback.format_exc()
                    ue.log_warning('LANDMARKS failed '+key+' '+failures[key][-600:])
        report['materials']=finishes.install(ue)
        assert finishes.install(ue)['changed']==0
        ACT.select_nothing()
        assert digest(FILE)==report['baseline']
    if mode!='check':
        if mode=='apply':
            assert trial['actors']==inventory()
            assert placement.verify(world,True)==trial['routes']
            assert json.loads(json.dumps(finishes.verify(ue)))==trial['finishes']
            assert access.verify(world)==trial['access']
            assert json.loads(json.dumps(install_links.verify(world)))==trial['street_check']
            for entry in additions:
                result=json.loads(json.dumps(entry.verify(world)))
                assert result==trial[entry.__name__+'_check'],(entry.__name__,result)
            shutil.copy2(ROOT/'Content/Pryors/Art/HUD/PaperMap/Chart.uasset',out/'Chart.before.uasset')
            os.environ['PORTO_CHART_ONLY']='1'
            runpy.run_path(str(ROOT/'Tools/import_paper_map.py'))
            assert digest(FILE)==report['baseline'] and digest(REHEARSAL)==trial['rehearsal']
        assert EDITOR.save_map(world,level)
        world=load(level)
    after=inventory()
    report['actors']=after
    for k,n in before.items():
        if k not in ('Porto29City','PortoStreetLinks','PortoStreetPaths'):
            assert after.get(k)==n,(k,n,after.get(k))
    def checked(key,fn,*args):
        try:
            report[key]=fn(*args)
        except Exception:
            if mode!='trial':
                raise
            failures[key]=traceback.format_exc()
            ue.log_warning('LANDMARKS failed '+key+' '+failures[key][-600:])
    checked('access',access.verify,world)
    if 'Grand' not in report.get('pending',[]):
        checked('routes',placement.verify,world,full)
    checked('finishes',finishes.verify,ue)
    if full:
        checked('street_check',install_links.verify,world)
        for entry in additions:
            checked(entry.__name__+'_check',entry.verify,world)
        if 'detail_foz' in report:
            assert report.get('detail_foz_check')==report['detail_foz']
        import porto25
        checked('pier',porto25.verify,world)
    if level==TRIAL:
        report['rehearsal']=digest(REHEARSAL)
    report['failures']=failures
    report['verified']=not failures and not report.get('pending')
    if not report['verified']:
        ue.log_warning('LANDMARKS partial rehearsal '+str(report.get('pending',[]))+str(list(failures)))


def run():
    mode = os.environ['PORTO_ACTION']
    out = Path(os.environ['PORTO_REPORT'])
    report = dict(mode=mode,baseline=digest(FILE))
    if mode=='assets':
        report.update(assets())
        # Smoke-test the new assets together in a disposable copy.
        install('core',report,out)
    else:
        install(mode,report,out)
    report['final']=digest(FILE)
    if mode!='apply':
        assert report['baseline']==report['final']
    (out/'report.json').write_text(json.dumps(report,indent=2))
    if report.get('failures'):
        raise RuntimeError('Failed checks: '+str(list(report['failures'])))
    if report.get('pending'):
        ue.log('LANDMARKS incomplete '+mode)
        return
    ue.log('LANDMARKS PASS '+mode)


if __name__=='__main__':
    run()
