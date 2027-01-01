# Umbrella stand · candidate 1
GPT Image concept.png against reference.png. 72 × 32 × 56 cm. Four steel posts, rubber feet, six open brass cells, folded steel tray. Underside and tray supports inferred. Floor pivot. Check at 1 and 5 m.

|Mark|Location in front view|Size and treatment|
|---|---|---|
|S1|Across centre of tray|Three mineral rings about 8 cm across, middle faintest. Colour and roughness, visible at 100%.|
|S2|Front left rubber foot|Light scuff about 2 × 1 cm on lower face, colour and roughness. Other shoes clean.|
|S3|Front brass rail|Satin contact band, restrained polish in roughness. Charcoal posts left intact.|

BankStudy shared sheet. Adapt SteelProps brass, charcoal and steel locally to preserve the front foot and tray marks without changing the common material. No in-game approval or placement.

## Isolated candidate checks

Triangle counts near / middle / far — 568 / 196 / 130. The foot scuff remains subtle. LOD1 omits shoes, LOD2 simplifies the tray into one shallow volume and drops the underside of the top bars. Inspect at the intended transition distance.

Blender 4.5.3, Cycles study.png, compared with concept.png and DrawerChest/final/concept.png for presentation. See check.log for check_prop.py results on each standalone GLB. The editable file packs the shared 1024 colour, OpenGL normal and ORM. Rebuild from ../build.py with the project prop_kit and source sheets. The local NumPy recipe uses existing Dock07 VTD sources and SteelProps. No new VTD bake. Texture regions overlap intentionally on repeated surfaces. The glTF exporter reports a shared sampler warning. Both scalar channels use the same ORM image and sampling settings.

Not tested here in Unreal. No approval implied. Check side and back under moving light, camera distance, LOD changes, collision, performance and actual material response before integration. See the coordinating session for separate validator results.
