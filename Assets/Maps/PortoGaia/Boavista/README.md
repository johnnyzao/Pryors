# Boavista junction · Porto 24

The original Blender model is a compressed interpretation of the monument, the planted island and the traffic ring. It covers the reserved junction of Rua de Passos Manuel and Rua de Belomonte, centred on layout metres (-255, -724), at elevation 45 m. The outer pedestrian edge is 13.98 m from the centre. The granite island kerb reaches 5.85 m and the road extends to 12 m. The last 18 cm on the closed arcs are a flush stone edge. The south-west approach faces lot 241. The model leaves all original road segments, names and the coast intact.

## References and construction

The [approved photographic set](https://commons.wikimedia.org/wiki/Pra%C3%A7a_de_Mouzinho_de_Albuquerque_(Porto)) supplied views 340, 571, 569 and 171. These informed the planted circle, the lion above the eagle, the artillery and the boat respectively. No photograph, external mesh or third-party lettering is embedded. The figures, proportions and details are original and simplified for this smaller site. The daylight, stone edges and planted areas follow the [approved square studies](../Squares/README.md), especially 6-eye.jpg.

Run from the root with Blender 4.5 in background mode using `blender -b --python-exit-code 1 -P Assets/Maps/PortoGaia/Boavista/build.py`. The source uses metres, +Y north and a ground-centred pivot. The JSON exchange contains centimetres, reversed Y, metric UVs and explicit normals for the Unreal importer. The Blender file packs twelve 1024² maps for the source study. A voxel union blends individual cast figures before simplification. The assembly uses eight slots, one mesh and separate instance groups for the two shrubs and collision.

## Surfaces

No new texture set was generated. See the [Dock 07 library](../../../Shared/Materials/README.md) for licences and recipes. The source combines road at 3 m, sidewalk at 2 m, granite at 0.8 m and white paint at 1 m. The road and paving originals are CC0 Poly Haven. Granite and white come from the project VTD recipes. Blender uses OpenGL normals and linear ORM. The level uses the installed Ground road, setts and turf at the existing 4 m world UV scale, Town secondary stone, Bridge granite and paint, Porto A1 bronze and the Pipas V2 rosemary and shrub. The sculpture uses the VTD lamp textures from the existing PortoBridge packages with a subdued green cast, 0.54 metallic and a +0.18 roughness adjustment. The normal is already DirectX. The Blender source shows approximate metal and turf values. Inspect the final response in Unreal.

## Placement

In the Unreal Python environment import `porto_24_boavista` from Tools. Call `build(unreal)` to update the dedicated static mesh, then `install(unreal)` in a loaded PortoGaia world after the streets. The latter replaces only actors bearing the Porto24 tag and never saves the level. It uses 36 simple boxes for the island and monument and 54 for the raised table and apron. The raised table covers a retained 9 cm crossing kerb. Level saves and combined sightline validation belong to central integration. Do not copy the temporary Porto24 test map over the shared level.
