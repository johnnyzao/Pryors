"""Audit FBX, PBR maps, Unreal packages and in-game placements for each supplied home."""
from pathlib import Path
import collections, json, math, re, sys
ROOT=Path(__file__).resolve().parents[1]
def audit(name):
    assets=ROOT/'Assets/Environments/Homes'/name
    content=ROOT/'Content/Pryors/Environments/Homes'/name
    code=(ROOT/f'Source/Pryors/Visuals/PryorsNeighbourhood{name}.inl').read_text(encoding="utf-8")
    meshes=json.loads((assets/'plan/build.json').read_text(encoding="utf-8"))['meshes']
    groups=collections.defaultdict(list)
    totals=collections.Counter()
    for key,spec in meshes.items():
        mesh,level=key.rsplit('_LOD',1)
        assert mesh.startswith('SM_'+name),key
        groups[mesh].append(int(level))
        assert isinstance(spec['tris'],int) and spec['tris']>0,key
        totals[level]+=spec['tris']
        assert (assets/f'fbx/{key}.fbx').stat().st_size>1000,key
        # Blender Y points away from the street. Inverting it twice places the furniture on the drive.
        lo,hi=spec['box']
        assert all(math.isfinite(x) for x in lo+hi) and all(a<=b for a,b in zip(lo,hi)),key
        if mesh in ('SM_SecondFurnish_OldHouse','SM_SecondFurnish_OldRoom'):
            assert lo[1]>=0 and hi[1]<=11.05,(key,lo,hi)
        if mesh=='SM_SecondJoinery_SecondGlass':
            assert abs(lo[1]+.5)<.05 and abs(hi[1]-11.1)<.05,(key,lo,hi)
        if mesh=='SM_Third_Town_Concrete':
            assert abs(lo[2]+3.3)<.03,(key,lo)
        if mesh.startswith('SM_FourthCellar_'):
            assert lo[1]>15 and hi[1]<42,(key,lo,hi)
        sheet=spec['sheet']
        glass=sheet.endswith('Glass') and not (assets/f'textures/T_{sheet}_BaseColor.png').exists()
        for tag in (() if glass else ('BaseColor','Normal','ORM')):
            assert (assets/f'textures/T_{sheet}_{tag}.png').stat().st_size>40,sheet
            assert (content/f'T_{name}{sheet}_{tag}.uasset').is_file(),sheet
        mat='Glass' if glass else sheet
        assert (content/f'M_{name}{mat}.uasset').is_file(),sheet
    for mesh,levels in groups.items():
        assert sorted(levels)==list(range(len(levels))) and 2<=len(levels)<=3,mesh
        assert (content/f'{mesh}.uasset').stat().st_size>1000,mesh
        assert '"'+mesh[len('SM_'+name):]+'"' in code,mesh
    assert len(set(re.findall(r'\{"([^"]+)",',code)))==len(groups),name
    assert totals['0']>=totals['1']>=totals['2']>0
    print(name,len(groups),'groups, triangles by LOD',dict(sorted(totals.items())))
if __name__=='__main__':
    for house in sys.argv[1:] or ('Second','Third','Fourth'): audit(house)
