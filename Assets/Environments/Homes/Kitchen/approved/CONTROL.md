# Kitchen studies • control 01

Player-approved geometry references only, copied into reference/. No approved colour image. Use the same paired angles and scale, nominally at arm's length. Home identity: Docs/Identity/Reference/home.jpg, everyday functional forms, sober and used. Backs and undersides not shown in the grey images are inferred. All grey surfaces have no painted damage. Preserve the clean main areas. The wear below is proposed from reference/prompts.md, not extracted from the grey PNGs.

| Part | Geometry | Surface and proposed wear | Inspection |
|---|---|---|---|
| Cooker, 60 × 63.5 × 90 cm | Keep four rings, six knobs, bottom hinge, racks, add contact rails | Hob map, baked-on 1–2 cm halo on front large ring, worn enamel nick at bottom corner, handle thumb polish. Dark enamel liner and steel racks. | Compare open door, racks, hob, handle and plinth |
| Extractor, 60 × 46.7 × 16 cm | Retain filter pair, switch count and top vents | Aluminium weave, 2 cm amber patch along one filter edge, polished switch, front edge nick. | High and low views |
| Microwave, 48.125 × 36.14 × 29 cm | Left hinge, two knobs, feet, release and plate | Screen perforations, wipe arc around lower dial, edge abrasion on release, tiny specks around tray | Open cavity and closed face |

Dock07 steel and rubber are procedural project maps. Use their local grain as a base. The library's opaque window and painted gate do not contain the controls, perforations, burner masks, enamel or filter weave at appliance scale. Derive local PBR variants from the recipes in maps.py. No external geometry or textures. Normal is OpenGL, base colour sRGB, ORM linear. These presentation meshes do not replace production LODs, UV packing, collision or Unreal checks.

## Review 02

Inspected the three full paired Cycles renders at 1920 × 960 against the grey guides and the first home reference. In pass1 the microwave fascia coincided with the carcass and went black, and the hob marks followed the wrong ring radii. Recessed the carcass, aligned the burner mask to top UV orientation, narrowed the amber filter patch and centred the hood views. Triangulated before export to keep tangents. The filter catches project 2 mm below the nominal 16 cm body. The 60 cm width retains the calculated 11 cm rough window margin, subject to trim and actual installation. No window edited.

Reopened each packed BLEND and imported each GLB in a clean Blender scene. Dimensions, file images and door pivot presence matched (reopen.log). Khronos reports zero errors and warnings across all three, informational non-power-of-two image sizes. verify.py and validate-materials.py found complete maps for 12, 9 and 10 materials. Exporter sampler warnings use the same default linear/repeat settings. Cooker 37,276 triangles, Extractor 14,876 and Microwave 19,108. These are isolated study assets.

detail.log records no low density, but 31 low shade readings, 25 relief, 13 gloss and 16 colour. These are retained for finish selection. Smooth enamel, glass, plain plastic and the unmarked areas of the trim have restrained variation. Fine local marks cover less than the percentile test measures. Cavity shadows come mainly from Cycles and the actual geometry, not a production AO bake. Recheck after atlas packing and baking before any production pass. No approval inferred for colours, rear construction or movable gameplay. No engine, animated lighting sweep, packaged performance, interaction or game-distance checks. The BLEND and GLB each contain a single closed appliance. The paired open states are demonstration poses in build.py.
