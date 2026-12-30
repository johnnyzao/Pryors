"""Import the isolated coast mask, keeping the shared water asset tree intact."""
from pathlib import Path
import hashlib

HERE = Path(__file__).resolve().parent
DIR = '/Game/Pryors/Art/PortoGaia/CoastRim'
NAME = 'T_ShoreRim'
SOURCE = HERE / (NAME + '.png')


def verify_mask(ue):
    mask = ue.EditorAssetLibrary.load_asset(DIR+'/'+NAME)
    if not mask or (mask.blueprint_get_size_x(),mask.blueprint_get_size_y()) != (4096,4096):
        raise RuntimeError('The Porto shore mask must be 4096 pixels square')
    if mask.get_editor_property('srgb') or mask.get_editor_property('compression_settings') != ue.TextureCompressionSettings.TC_MASKS:
        raise RuntimeError('The Porto shore mask must be linear with mask compression')
    return mask.get_path_name()


def prepare_mask(ue):
    """Call on a rendering commandlet before the combined rehearsal. No level writes."""
    if '-nullrhi' in ue.SystemLibrary.get_command_line().lower():
        raise RuntimeError('Coast mask import requires -AllowCommandletRendering -RenderOffscreen')
    lib = ue.EditorAssetLibrary
    if lib.does_asset_exist(DIR+'/'+NAME):
        return verify_mask(ue)
    task = ue.AssetImportTask()
    for key,value in dict(filename=str(SOURCE),destination_path=DIR,automated=True,save=False,
                          replace_existing=False).items():
        task.set_editor_property(key,value)
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if not task.get_editor_property('imported_object_paths'):
        raise RuntimeError('Porto shore import returned no assets')
    mask = lib.load_asset(DIR+'/'+NAME)
    if not mask:
        raise RuntimeError('Porto shore import destination was not found')
    mask.set_editor_property('srgb',False)
    mask.set_editor_property('compression_settings',ue.TextureCompressionSettings.TC_MASKS)
    if not lib.save_loaded_asset(mask,False):
        raise RuntimeError('Failed to save the isolated Porto shore mask')
    ue.log('PORTO_COAST_MASK '+hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    return verify_mask(ue)
