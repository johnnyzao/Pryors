# Porto G1 · Rua de Serpa Pinto

The [approved plan](PlanV2.png) and [shop interior](Interior.png) apply to River building 393, site 9, Gaia. The site transform comes from PryorsTwinData.h. Keep its origin and yaw. TierOneLayout builds one local station per PortoGaia world at play time. There is no level actor to save, no terrain cut and no change to the Marina station.

## Geometry and access

- Plot 26 × 27 m. The 18 × 9 m shop runs from local Y −11 to −2 m. The two opposed 3 × 2.6 m doors are permanently open. Leave the 4 m central route clear and the 2.4 m workshop opening on the right. The design reserves a through lane on each side of the island.
- The source terrain at the four corners, both sides of both doors, lateral passages, forecourt and pavement measured 45 m at 4,768 samples on 28 December 2026. Street and neighbouring plots stay unchanged. The slab top and apron share +2 cm. The final 50 cm taper to the existing paving. The island stands 15 cm above the apron.
- The shop, glazing, steel canopy, dispensers, hoses, register, shelving, coolers, tools and contents share the station mesh. Goods are static dressing. The three existing replicated caches keep their original indices and rules. Their interaction points are on the register front, west shelf and workshop bench. There is no new fuel trading system.

## Rebuild

Run Blender 4.5 in the project root with `blender -b --python-exit-code 1 -P Assets/Environments/G1/build.py`. Blender uses metres and reflects local Y. The packed scene, GLB, FBX, two renders and collision data go to `output/porto-G1-build`. Keep the FBX and collision JSON together when updating the source folder. The Development editor imports them with `Tools/import_g1.py` via RunTest. The importer adds four sloped perimeter boxes to the 64 exported boxes. Check the saved mesh bounds and the material slots before testing in the city.

The Blender study reuses the project CornerMarket rows, ceramic and floor maps and the [Dock 07 library](../../Shared/Materials/README.md) at the scales in build.py. Unreal reuses the existing CornerMarket material packages and stock atlas. Its surfaces and lighting need an in-game comparison. The first fitted import reported 111,256 triangles and warnings for near-zero tangents and binormals. Check these under directional light before accepting the finish.
