"""Read only: what the game really draws today (Nanite fallback, section by section) -> npz-like json."""
import unreal as ue, json, os
OUT=os.environ['WEAPON_OUT']
for p in os.environ['WEAPON_MESHES'].split(','):
    p='/'+p.strip('/')   # given without the first slash: Git Bash would turn it into a disk path
    m=ue.EditorAssetLibrary.load_asset(p); r=[]
    for lod in range(m.get_num_lods()):
        for s in range(m.get_num_sections(lod)):
            v,t,n,u,g=ue.ProceduralMeshLibrary.get_section_from_static_mesh(m,lod,s)
            r.append(dict(lod=lod,v=[(a.x,a.y,a.z) for a in v],t=list(t),n=[(a.x,a.y,a.z) for a in n],uv=[(a.x,a.y) for a in u]))
            ue.log_warning('WEAPON_DUMP %s lod%d %d tris'%(p,lod,len(t)//3))
    json.dump(r,open(OUT+'/'+p.split('/')[-1]+'.json','w'))
