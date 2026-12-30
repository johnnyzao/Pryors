"""Blender 4.5 source. Rebuild with --background --factory-startup -P author.py."""
from pathlib import Path
import gzip
import json
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PHARMACY = ROOT / 'Assets/Environments/Pharmacy/surfaces'
MARKET = ROOT / 'Assets/Environments/CornerMarket/Architecture'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(PHARMACY)]
from fittings import Parts
from detail_cafe import HOSTS
import surfaces

MARKET_PATH = '/Game/Pryors/Environments/Interiors/CornerMarket/M_CM_Architecture_Market'
PHARMACY_PATH = '/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_'
SLOTS = {
    'Tavern': ['Granite','Plinth','Ceramic','Iron','Steel','Canvas'],
    'CafeVilar': ['Granite','Plinth','Iron','Steel','Canvas','GreenCanvas'],
}
PBR = {}
PITCH = {}
MATERIALS = {}


def material(site, slot):
    """Match the bindings on the host. Keep one shared VTD splash course at grade."""
    if slot == 'Plinth' or (site == 'CafeVilar' and 'Canvas' not in slot):
        key = slot.lower()
        mat = surfaces.mat(key)
        assert not mat.get('construction')
        return mat, PHARMACY_PATH+key, [100*d for d in surfaces.span(key)]
    key = 'Fittings' if slot == 'Steel' else slot
    package = MARKET_PATH + key
    kit = json.loads((MARKET/'manifest.json').read_bytes())
    spec = kit['materials']['Market'+key]
    pitch = kit['projection_cm']['Market'+key]
    mat = bpy.data.materials.get('Market'+key)
    if not mat:
        mat = bpy.data.materials.new('Market'+key)
        mat.use_nodes = True
        tree = mat.node_tree
        bs = tree.nodes.get('Principled BSDF')
        link = tree.links.new
        def node(kind, x, y):
            n = tree.nodes.new('ShaderNode'+kind)
            n.location = x, y
            return n
        def tex(channel,y):
            n = node('TexImage',-1050,y)
            n.image = bpy.data.images.load(str((MARKET/spec[channel]).resolve()),check_existing=True)
            n.image.colorspace_settings.name = 'sRGB' if channel == 'base' else 'Non-Color'
            return n.outputs[0]
        tint = node('MixRGB',-480,510)
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.
        tint.inputs[2].default_value = (*spec['color'],1)
        link(tex('base',530),tint.inputs[1])
        link(tint.outputs[0],bs.inputs['Base Color'])
        n = node('NormalMap',-520,-270)
        link(tex('normal',-270), n.inputs['Color'])
        link(n.outputs[0],bs.inputs['Normal'])
        split = node('SeparateColor',-650,125)
        link(tex('orm',140),split.inputs[0])
        link(split.outputs[1],bs.inputs['Roughness'])
        link(split.outputs[2],bs.inputs['Metallic'])
        ao = node('Group',-415,135)
        ao.node_tree = surfaces._settings(bpy)
        link(split.outputs[0],ao.inputs['Occlusion'])
    return mat,package,[pitch,pitch]


def make_piece(site, collection, label, entries):
    verts,faces,slots,shifts = [],[],[],[]
    for slot, points, polys in entries:
        base = len(verts)
        verts.extend((x/100,-y/100,z/100) for x,y,z in points)
        faces.extend([base+i for i in reversed(poly)] for poly in polys)
        slots.extend([slot]*len(polys))
        # Change the cut per block, stable between LODs. Keep course heights
        # on the integrated splash strip, and an unbroken grid on the tiles.
        x = round((min(p.x for p in points) + max(p.x for p in points))/2)
        shift = ((x*13 % 47)/47,(x*23 % 31)/31)
        if slot in ('Ceramic','GreenCanvas','Canvas'):
            shift = (0.,-17/120 if slot=='Ceramic' else 0.)
        shifts.extend([shift]*len(polys))
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate(),label
    used = list(dict.fromkeys(slots))
    for k in used:
        mesh.materials.append(MATERIALS[site][k])
    layer = mesh.uv_layers.new(name='Surface')
    for f,slot,(du,dv) in zip(mesh.polygons,slots,shifts):
        f.material_index = used.index(slot)
        n = f.normal
        u = Vector((1,0,0)) if abs(n.z)>.99999 else Vector((n.y,-n.x,0)).normalized()
        v = n.cross(u)
        # World vertical must point up for both faces, including the splash course.
        if v.z<0:
            u.negate()
            v.negate()
        su,sv = PITCH[site][slot]
        for j in f.loop_indices:
            p = mesh.vertices[mesh.loops[j].vertex_index].co*100
            h = v.dot(p)/sv+dv
            if slot=='Plinth':
                h = p.z/sv if abs(n.z)<.1 else .6+(v.dot(p)-v.dot(Vector(verts[f.vertices[0]])*100))/sv
            layer.data[j].uv = (u.dot(p)/su+du,h)
    obj = bpy.data.objects.new(collection.name+' '+label,mesh)
    collection.objects.link(obj)
    obj['assembly'] = label
    return obj


def buffers(site, objects):
    """Convert Blender metres to host axes. Export the visible faces and UV0 only."""
    data = {k: [] for k in SLOTS[site]}
    names = {m.name:k for k,m in MATERIALS[site].items()}
    counts = {}
    coords = []
    for obj in objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        counts[obj['assembly']] = len(mesh.loop_triangles)
        uv = mesh.uv_layers.active.data
        for tri in mesh.loop_triangles:
            slot = names[mesh.materials[tri.material_index].name]
            assert tri.area > 1e-10,(obj.name,tri.index,tri.area)
            a,b,c = (uv[j].uv for j in tri.loops)
            assert abs((b-a).cross(c-a))>1.e-10,(obj.name,tri.index)
            nx,ny,nz = tri.normal
            for j in reversed(tri.loops):
                x,y,z = mesh.vertices[mesh.loops[j].vertex_index].co * 100
                u,v = uv[j].uv
                p = [round(x,4),round(-y,4),round(z,4)]
                coords.append(p)
                data[slot].extend(p+[round(nx,7),round(-ny,7),round(nz,7),round(u,7),round(1-v,7)])
    assert all(data.values())
    bounds = [[fn(col) for col in zip(*coords)] for fn in (min,max)]
    return data,counts,bounds


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.unit_settings.system = 'METRIC'
    data,sites = {},{}
    for site,(tag,host) in HOSTS.items():
        PBR[site],PITCH[site],MATERIALS[site] = {},{},{}
        for slot in SLOTS[site]:
            mat,ref,pitch = material(site,slot)
            assert (ROOT/'Content'/(ref[6:]+'.uasset')).is_file(),ref
            mat.use_backface_culling = True
            PBR[site][slot],PITCH[site][slot],MATERIALS[site][slot] = ref,pitch,mat
        data[site] = []
        sites[site] = dict(host=host, tag=tag, materials=PBR[site], pitch_cm=PITCH[site],
                           triangles=[], assemblies=[])
        for lod in range(3):
            parts = Parts(lod)
            if site == 'Tavern':
                parts.tavern()
            else:
                parts.vilar()
            group = bpy.data.collections.new(site+' LOD'+str(lod))
            bpy.context.scene.collection.children.link(group)
            group.hide_viewport = group.hide_render = lod>0 or site=='CafeVilar'
            objects = [make_piece(site,group,k,v) for k,v in parts.groups.items()]
            rows, counts, bounds = buffers(site,objects)
            data[site].append(rows)
            count = sum(counts.values())
            sites[site]['triangles'].append(count)
            sites[site]['assemblies'].append(counts)
            if lod==0:
                sites[site]['bounds_cm'] = bounds
            print(site,lod,count,bounds)
    # Retain relative paths to the shared source maps instead of cloning texture sets.
    for image in bpy.data.images:
        if image.source=='FILE':
            image.filepath = bpy.path.relpath(image.filepath,start=str(HERE))
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'CafeDetail.blend'),compress=True,relative_remap=False)
    payload = json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    (HERE/'CafeMeshes.json.gz').write_bytes(gzip.compress(payload,compresslevel=7,mtime=0))
    manifest = dict(blender=bpy.app.version_string, units='cm', sites=sites)
    (HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()

