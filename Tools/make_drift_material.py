"""Build the approved Natural masks, then import with the Unreal Python commandlet."""
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / "Assets/Vehicles/Effects/T_DriftSurfaces.png"
if "unreal" not in sys.modules and __name__ == "__main__" and sys.executable.lower().endswith("python.exe"):
    import numpy as np
    from PIL import Image
    # Reproduce the study's seeded noise field and mask sampling order.
    seed = 314
    def random(count):
        global seed
        for _ in range(count):
            seed = (1664525*seed + 1013904223) & 0xffffffff
            yield seed / 4294967296
    def rand():
        return np.fromiter(random(256*256), float).reshape(256,256)
    rand()
    rand()  # The road paint consumes two samples per pixel.
    grid = np.fromiter(random(128*128),float).reshape(128,128)
    y, x = np.mgrid[0:256, 0:256] / 256
    def field(w,h):
        u,v = x*w,y*h
        i,j = u.astype(int),v.astype(int)
        a,b = smooth(u-i),smooth(v-j)
        return ((1-a)*grid[j,i]+a*grid[j,i+1])*(1-b)+((1-a)*grid[j+1,i]+a*grid[j+1,i+1])*b
    def smooth(a):
        a = a.clip(0,1)
        return a*a*(3-2*a)
    noise = sum((field(i,i)-.5)*(3/i)**.72 for i in [3,6,12,24,48,96])
    smoke = smooth(1-2*np.hypot(x-.5,y-.5)) * (.65+noise*1.35).clip(0,1)
    grooves = np.minimum.reduce([abs(x-z) for z in [.19,.42,.63,.82]]) < .017
    marks = smooth(np.minimum(x,1-x)*12)*(.45+.44*field(90,7)+.22*rand())*np.where(grooves,.38,1)*(.72+.38*field(4,13))
    source.parent.mkdir(parents=True,exist_ok=True)
    edge = np.minimum(x,1-x)
    stone = smooth(edge*10)*(.32+.45*field(90,7)+.21*rand())*smooth((field(4,13)-.15)*2.1)

    def furrow(grain, shoulder):
        r = field(11,21)
        cut = smooth((edge-.03+grain*(r-.5))*11)
        tread = np.sin(6.283*(y*9+1.5*abs(x-.5)))>.53
        return cut*(.29+shoulder*np.exp(-390*(edge-.16)**2)+.25*r+.16*rand()+.17*tread)

    grass = smooth((edge+.18*(field(5,37)-.5))*9)*(.22+.39*field(24,8)+.2*rand())*smooth((field(6,22)-.11)*2.6)
    dirt, sand = furrow(.14,.26), furrow(.08,.47)
    # Horizontal tiles leave V free to repeat. Red separates clouds from ground and debris.
    pixels = np.zeros((256,2048,4),dtype=np.uint8)
    pixels[:,:,3] = 255*np.hstack([marks,stone,dirt,sand,grass,smoke,np.ones_like(x),np.zeros_like(x)]).clip(0,1)
    pixels[:,1280:1536,0] = 255
    Image.fromarray(pixels).save(source)
else:
    import unreal as ue
    dest = "/Game/Pryors/Effects/Drift"
    tools = ue.AssetToolsHelpers.get_asset_tools()
    task = ue.AssetImportTask()
    for key,value in dict(filename=str(source),destination_path=dest,automated=True,replace_existing=True,save=True).items():
        task.set_editor_property(key,value)
    tools.import_asset_tasks([task])
    lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    name = "M_DriftSurfaces"
    mat = lib.load_asset(dest+"/"+name) if lib.does_asset_exist(dest+"/"+name) else tools.create_asset(name,dest,ue.Material,ue.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode",ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model",ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided",True)
    vc = edit.create_material_expression(mat,ue.MaterialExpressionVertexColor,-600,0)
    tex = edit.create_material_expression(mat,ue.MaterialExpressionTextureSample,-600,250)
    tex.set_editor_property("texture",lib.load_asset(dest+"/T_DriftSurfaces"))
    mul = edit.create_material_expression(mat,ue.MaterialExpressionMultiply,-250,200)
    assert edit.connect_material_expressions(vc,"A",mul,"A")
    assert edit.connect_material_expressions(tex,"A",mul,"B")
    # The preview blends in display space. Compensate for linear blending before
    # Unreal's tonemapper, using the light smoke and dark rubber vertex values.
    response = edit.create_material_expression(mat,ue.MaterialExpressionLinearInterpolate,-440,-220)
    response.set_editor_property("const_a",1.0)
    response.set_editor_property("const_b",.47)
    assert edit.connect_material_expressions(vc,"R",response,"Alpha")
    opacity = edit.create_material_expression(mat,ue.MaterialExpressionMultiply,-145,40)
    assert edit.connect_material_expressions(mul,"",opacity,"A")
    assert edit.connect_material_expressions(response,"",opacity,"B")
    shade = edit.create_material_expression(mat,ue.MaterialExpressionMultiply,-160,-220)
    shade.set_editor_property("const_b",.72)
    assert edit.connect_material_expressions(vc,"",shade,"A")
    assert edit.connect_material_property(shade,"",ue.MaterialProperty.MP_EMISSIVE_COLOR)
    # Only smoke intersects the ground softly. Keep even pale sand imprints visible.
    distance = edit.create_material_expression(mat,ue.MaterialExpressionMultiply,-250,480)
    distance.set_editor_property("const_b",43.0)
    assert edit.connect_material_expressions(tex,"R",distance,"A")
    fade = edit.create_material_expression(mat,ue.MaterialExpressionDepthFade,-75,250)
    assert edit.connect_material_expressions(opacity,"",fade,"Opacity")
    assert edit.connect_material_expressions(distance,"",fade,"FadeDistance")
    assert edit.connect_material_property(fade,"",ue.MaterialProperty.MP_OPACITY)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat)
    print("DRIFT MATERIAL PASS")
