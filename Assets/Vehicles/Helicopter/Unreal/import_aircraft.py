"""Import the approved three-part aircraft, preserving Blender material boundaries and local hubs."""
import json
import os
import re
import traceback
from pathlib import Path
import unreal as u

OUT = Path(os.environ['PRYORS_FLIGHT_OUTPUT'])
DEST = '/Game/Pryors/Art/Helicopter'
LIB = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
EDIT = u.MaterialEditingLibrary
SM = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
MP = u.MaterialProperty
data = json.loads((OUT / 'manifest.json').read_text())
textures, pending = {}, []
u.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')

def props(obj, **values):
    for k,v in values.items():
        obj.set_editor_property(k,v)
    return obj

def load_file(path, options=None, destination=DEST):
    task = props(u.AssetImportTask(), filename=str(path), destination_path=destination,
                 automated=True, save=False, replace_existing=True, replace_existing_settings=True)
    if options:
        props(task, options=options)
    TOOLS.import_asset_tasks([task])
    asset = LIB.load_asset(f'{destination}/{path.stem}')
    assert asset and task.get_editor_property('imported_object_paths'), path
    return asset

def create(name, typ, factory):
    path = f'{DEST}/{name}'
    asset = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(name,DEST,typ,factory())
    assert isinstance(asset,typ), name
    return asset

def texture(name,role):
    if name not in textures:
        tex = load_file(OUT / (name+'.png'))
        tc = u.TextureCompressionSettings
        props(tex, srgb=(role=='color'), compression_settings={
              'color':tc.TC_DEFAULT,'normal':tc.TC_NORMALMAP,'mask':tc.TC_MASKS}[role],
              flip_green_channel=role=='normal')
        textures[name] = tex
        pending.append(tex)
    return textures[name]

def material(key, desc):
    title = re.sub('[^A-Za-z0-9_]', '_', key)
    glass = key.lower() == 'glass'
    maps = desc["maps"]
    if not maps and not glass:
        base = LIB.load_asset('/Game/Pryors/Art/Arrival/M_Arrival')
        assert base
        inst = create('MI_Flight_' + title,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
        EDIT.set_material_instance_parent(inst,base)
        assert EDIT.set_material_instance_vector_parameter_value(inst,'Cor',u.LinearColor(*desc['color']))
        for field,amount in [('Rugosidade',desc['rough']),('Metal',desc['metal'])]:
            assert EDIT.set_material_instance_scalar_parameter_value(inst,field,amount)
        EDIT.update_material_instance(inst)
        pending.append(inst)
        return inst
    mat = create('M_Flight_' + title, u.Material, u.MaterialFactoryNew)
    EDIT.delete_all_material_expressions(mat)
    if glass:
        props(mat, blend_mode=u.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
              translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
    def node(typ,y,**values):
        return props(EDIT.create_material_expression(mat,typ,-400,y),**values)
    def connect(n,pin,prop):
        assert EDIT.connect_material_property(n,pin,prop), (key,pin,prop)
    samples = {}
    def sample(field,role,y):
        tex = maps[field]
        if tex not in samples:
            s = u.MaterialSamplerType
            samples[tex] = node(u.MaterialExpressionTextureSample,y,texture=texture(tex,role),
                      sampler_type={'color':s.SAMPLERTYPE_COLOR,'normal':s.SAMPLERTYPE_NORMAL,'mask':s.SAMPLERTYPE_MASKS}[role])
        return samples[tex]
    if "Base Color" in maps:
        connect(sample("Base Color","color",0),"RGB",MP.MP_BASE_COLOR)
    else:
        connect(node(u.MaterialExpressionConstant3Vector,0,constant=u.LinearColor(*desc["color"])),"",MP.MP_BASE_COLOR)
    if "Normal" in maps:
        connect(sample("Normal","normal",280),"RGB",MP.MP_NORMAL)
    for field,value,prop,y,pin in [('Roughness',desc['rough'],MP.MP_ROUGHNESS,560,'G'),
                                  ('Metallic',desc['metal'],MP.MP_METALLIC,850,'B')]:
        if field in maps:
            connect(sample(field,"mask",y),pin,prop)
        else:
            connect(node(u.MaterialExpressionConstant,y,r=value),"",prop)
    if "Roughness" in maps and maps["Roughness"] == maps.get("Metallic"):
        connect(sample("Roughness","mask",560),"R",MP.MP_AMBIENT_OCCLUSION)
    if glass:
        connect(node(u.MaterialExpressionConstant,1000,r=desc['alpha']),"",MP.MP_OPACITY)
    EDIT.recompile_material(mat)
    pending.append(mat)
    return mat

def import_mesh(name, part):
    opts = props(u.FbxImportUI(), automated_import_should_detect_type=False,
                 mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH, import_as_skeletal=False,
                 import_materials=False, import_textures=False, import_animations=False)
    props(opts.get_editor_property('static_mesh_import_data'), combine_meshes=True, auto_generate_collision=False,
          generate_lightmap_u_vs=False, build_nanite=False,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    mesh = load_file(OUT / (name + '.fbx'), opts)
    assert isinstance(mesh,u.StaticMesh)
    box = mesh.get_bounding_box()
    u.log(f'FLIGHT_BOUNDS {name} {box.min}..{box.max}')
    for value,target in ((box.min,part['minimum']),(box.max,part['maximum'])):
        assert all(abs(n-t)<.1 for n,t in zip((value.x,value.y,value.z),target)), (name,value,target)
    return mesh

def main():
    assert SM and set(data['parts']) == {'SM_Body','SM_MainRotor','SM_TailRotor'}
    models = {n:import_mesh(n,p) for n,p in data['parts'].items()}
    materials = {k:material(k,v) for k,v in data['materials'].items()}
    report = {}
    for name,mesh in models.items():
        part = data['parts'][name]
        slots = [str(x.get_editor_property("material_slot_name")) for x in mesh.get_editor_property('static_materials')]
        assert set(slots)==set(part['materials']), (name,slots,part['materials'])
        for i,k in enumerate(slots):
            mesh.set_material(i,materials[k])
        lods = [(1.,1.),(.6,.30),(.33,.145),(.14,.06)]
        options = props(u.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
                reduction_settings=[props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=z) for p,z in lods])
        assert SM.set_lods(mesh,options)==len(lods)
        SM.remove_collisions(mesh)
        counts = [mesh.get_num_triangles(i) for i in range(len(lods))]
        assert all(c>0 for c in counts) and counts[-1]<counts[0], counts
        assert abs(counts[0]-part['triangles'])<max(10,.02*part['triangles']), (counts,part)
        report[name]=dict(levels=counts,slots=slots,pivot_cm=part['pivot'])
        u.log(f'FLIGHT_ASSET {name} {report[name]}')
    assert sum(d['levels'][0] for d in report.values()) <= 75000,report
    if os.environ.get('PRYORS_FLIGHT_IMPORT_MODE') != 'install':
        u.log('FLIGHT_DRY_OK')
        return
    for asset in pending + list(models.values()):
        assert LIB.save_loaded_asset(asset,False),asset
    (OUT / 'imported.json').write_text(json.dumps(report,indent=2))
    # Audio is supplied independently. A missing take leaves the existing bank intact.
    rotor = OUT.parents[1] / "flight-audio/HelicopterRotor.wav"
    if rotor.is_file():
        try:
            sound = load_file(rotor, destination="/Game/Pryors/Audio")
            assert isinstance(sound, u.SoundWave)
            sound.set_sound_asset_compression_type(u.SoundAssetCompressionType.PCM)
            props(sound, looping=True, volume=1.0, pitch=1.0,
                  loading_behavior=u.SoundWaveLoadingBehavior.FORCE_INLINE)
            assert sound.get_editor_property("looping")
            assert LIB.save_loaded_asset(sound,False)
            u.log("FLIGHT_AUDIO_OK HelicopterRotor looping")
        except Exception:
            u.log_warning("FLIGHT_AUDIO_FAILED " + traceback.format_exc())
    else:
        u.log("FLIGHT_AUDIO_SKIPPED No HelicopterRotor WAV supplied")
    u.log('FLIGHT_IMPORT_OK')

try:
    main()
except Exception:
    u.log_error(traceback.format_exc())
    raise
finally:
    u.SystemLibrary.quit_editor()



