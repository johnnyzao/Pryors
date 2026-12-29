# Chestnut cart — photo study
Player-selected Agenda Porto photographs at https://www.agenda-porto.pt/media/olha-as-castanhas-quentes-e-boas/ (source0 to source3, private inspection only). No photographic pixels in the asset. Front and tray from 1730193748467-5.jpg, pan handles and collars from amerca_vendedores_de_castanhas_2024_9.jpg and amerca_vendedores_de_castanhas_2024_21.jpg, burrs from 1730196917308-2.jpg. One static cart, floor pivot, close inspection from 1 m. Wheels, back, feet, canopy outline and dimensions inferred. No service interaction. Original front illustration and English lettering. No reproduction of prices, brands or people.

| Part | Geometry | Atlas detail and imperfection map |
|---|---|---|
| Counter | rim, frame, feet and axles | quiet brushed steel with friction on the lip, underside dark |
| Roasters | two different heights, perforated basket, lugs and rolled rings | soot concentrated around bottom third of upper sleeve, pitted edges, small bright welds around joint, dark heat stain on one side |
| Canopy | four cloth panels, short valance, pole and braces | off-white weave, tension creases along seams, grime at bottom hem only |
| Service | easel, wood chest with straps, paper, piled tray | split skins with ash, chalk chestnut sketch, no invented prices |
| Burrs | separated shells, chestnut core | directional spines, ochre tips and exposed tan interior |
| Front | recessed printed panel | original cream and chestnut print, edge scuffing, restrained ink fade |

Dock07 steel, rubber, ochre VTD maps reused via atlas compositing. SteelProps lacks the food, roast patina, banner, burrs and canopy seams. Custom height and wear masks in textures.py. Original graphics. Shared project sources only. 1024 square, tangent normal OpenGL, linear ORM. No Tripo.
## Review and handoff
Build from this folder with python textures.py and blender -b --factory-startup --python-exit-code 1 -P build.py. Render with blender -b ChestnutCart.blend -P render.py and run the decoration skill export_prop.py against that blend for FBX. The one closed part uses four simple collision proposals. The canopy is overhead and the pole is inside the counter. Verify collision in Unreal.

Revision 2 compared against Before.png and BeforeCounter.png. Separated the canopy faces and the inside wall of the roasters, resolved the overlapping rim and base faces, reduced the brace span to fit the reservation and replaced cone-like fruit with asymmetric shells. Cart.png shows the full front, Counter.png the open burrs and handle assembly. Back.png and Side.png document inferred geometry. Distance0 through Distance2 are identical isolated Blender camera positions, not Unreal. Wheel facets and burr spines simplify at distance. Player approved the model on 29 December 2026. Validate placement independently in Unreal.

The project geometry checker passed with 2330 / 1158 / 266 triangles and a 260 x 190 x 253 cm envelope. Verified all three PBR channels on each GLB. The area-weighted 5th to 95th percentile AO spread is 0.04 against the 0.12 general guide. Retained deliberately. Both faces of the plain canvas, the printed board and stainless panels are broad, exposed surfaces. The concentrated crevices between fruit occupy less than five percent. Darkening the open cloth to meet this threshold would bake dirt into the canopy. Check actual contact shadows in daylight in Unreal. The original drawing and lettering use the same muted palette as the reference street and the decoration method of the approved DrawerChest. No AI image, paid service or external mesh.

