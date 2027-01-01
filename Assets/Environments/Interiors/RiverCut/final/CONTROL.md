# River cut · candidate 1
GPT Image concept.png against reference.png. 88 × 52 × 188 cm. The two stone heights, 16 cm void, seated tie and base are measured from boxes.json. Use the same opening at all distances. Rough returns face inward. Infer the underside, concealed joints and tie depth. Floor pivot. Check at 1.5 m and from the opposite gallery.

|Mark|Location in front view|Size and treatment|
|---|---|---|
|C1|Lower left corner on front plinth|Approx. 7 cm triangular nick visible at 100%, local colour, roughness and normal|
|C2|Plinth bottom|Faint mop line across lowest 6 cm, colour and roughness|
|C3|Inside slot|Split grey stone from base to crown, deeper normal and roughness than honed faces|
|C4|Tie|Dark aged brass, polished upper arris. Upper slab faces remain clean.|

BankStudy shared sheet. Dock07 stone and SteelProps brass adapted locally because neither sheet carries both the split return and the local plinth wear. Retain all silhouettes. No in-game approval or placement.

## Isolated candidate checks

Triangle counts near / middle / far — 162 / 66 / 46. The chip is lighter and the tie more reflective than the concept under this studio light.

Blender 4.5.3, Cycles study.png, compared with concept.png and DrawerChest/final/concept.png for presentation. See check.log for check_prop.py results on each standalone GLB. The editable file packs the shared 1024 colour, OpenGL normal and ORM. Rebuild from ../build.py with the project prop_kit and source sheets. The local NumPy recipe uses existing Dock07 VTD sources and SteelProps. No new VTD bake. Texture regions overlap intentionally on repeated surfaces. The glTF exporter reports a shared sampler warning. Both scalar channels use the same ORM image and sampling settings.

Not tested here in Unreal. No approval implied. Check side and back under moving light, camera distance, LOD changes, collision, performance and actual material response before integration. See the coordinating session for separate validator results.
