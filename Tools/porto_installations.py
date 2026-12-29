"""Coordinated additive installation on the current Porto level. Never regenerate the city."""
import importlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Tools'))
sys.dont_write_bytecode=True
RIVER=ROOT/'Assets/Maps/PortoGaia/River'
LEVEL=ROOT/'Content/Pryors/Maps/PortoGaia.umap'
BANK=ROOT/'Content/Pryors/Art/PortoGaia/River/SM_RiverGround0.uasset'


def place_sites(sites):
    for name in sites['placement']:
        importlib.import_module(name).place()
    for name in sites.get('remove',[]):
        importlib.import_module(name).remove_shell()


def install(api):
    ue=api['ue']
    actors,levels=api['actors'],api['levels']
    sites=json.loads((RIVER/'installations.json').read_text())
    if not sites['placement']:
        raise ValueError('No confirmed Porto installation')
    reserved=json.loads((RIVER/'game.json').read_text(encoding='utf8'))['reserved']
    if not set(sites.get('reservations',[])).issubset(reserved):
        raise RuntimeError('Missing Porto parcel reservation')
    program=ue.SystemLibrary.get_command_line().lower()
    verify_only='-portocheckonly' in program
    stamp=LEVEL.stat().st_mtime_ns
    assets=api['assets']
    for mesh in sites['requires']:
        if not assets.does_asset_exist(mesh):
            raise RuntimeError(f'Missing installation asset {mesh}')
    before=BANK.stat().st_mtime_ns
    for name in sites['placement']+sites.get('remove',[]):
        importlib.import_module(name)
    if not verify_only:
        from porto_coast import build
        existing=api['load'](api['ART']+'SM_RiverGround0')
        assert len(existing.get_editor_property('static_materials'))>=4, 'Coast must finish first'
        assert LEVEL.stat().st_mtime_ns==stamp and BANK.stat().st_mtime_ns==before
        build(api,False)
        assert BANK.stat().st_mtime_ns!=before
    assert levels.load_level(api['MAP'])
    def protected():
        return {tag:frozenset(a.get_name() for a in actors.get_all_level_actors() if a.actor_has_tag(tag))
                for tag in ('PortoSquares','PortoCoast')}
    def check_counts():
        for tag,count in sites['tags'].items():
            got=sum(a.actor_has_tag(tag) for a in actors.get_all_level_actors())
            assert got==count,(tag,got,count)
    retained=protected()
    assert all(retained.values()), 'Missing square or coastal actors'
    if not verify_only:
        place_sites(sites)
        assert protected()==retained
        check_counts()
        actors.select_nothing()
        for attempt in range(24):
            if LEVEL.stat().st_mtime_ns!=stamp:
                raise RuntimeError('Another session changed Porto, reload before saving')
            if levels.save_current_level():
                break
            time.sleep(5)
        else:
            raise RuntimeError('Level still locked')
        ue.log('PORTO_INSTALL saved level')
        assert levels.load_level(api['MAP'])
    assert protected()==retained
    check_counts()
    for name in sites['placement']:
        verify=getattr(importlib.import_module(name),'verify',None)
        if verify:
            verify()
    for name in sites.get('remove',[]):
        assert importlib.import_module(name).remove_shell()==0
    ue.log(f'PORTO_INSTALL PASS protected={sum(map(len,retained.values()))} sites={sites["tags"]}')


if __name__=='__main__':
    import build_porto_gaia
    install(vars(build_porto_gaia))
