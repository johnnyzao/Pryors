# Porto 04 · Sé do Porto

The player selected the [Terreiro view](https://commons.wikimedia.org/wiki/File:Vista_geral_da_S%C3%A9_vista_do_terreiro.jpg) and [lateral gallery](https://commons.wikimedia.org/wiki/File:Fachada_da_S%C3%A9_Catedral_do_Porto.jpg) as visual references. No photographic pixels are embedded. This is an original reduced exterior with a closed portal. The rear elevation and gallery tile pattern are approximations.

## Rebuild

Run Blender 4.5 in background with --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Cathedral/build.py. The project Carmo loft, carved figure and material tooling are adapted here. The mesh contains 30,712 triangles. The editable file packs 24 maps across eight slots. Metric tiled UVs intentionally repeat. Dock07 stone and Pharmacy surfaces supply existing base colour, tangent normal and packed ORM maps. They retain their source recipes and licences. Unreal reuses the city granite, roof, plaster and dark glass with Pharmacy granite, wood, iron and tile. Check the engine material response separately.

## Placement

Lot 453 on Avenida de Dom Afonso Henriques. The model uses a uniform factor of 0.94 and a lateral offset of 0.80 m. The local negative X face points south and positive Y towards the avenue. Dimensions including the buried base are 24.4541 by 19.3452 by 22.95104 m. Keep the 33 by 20 m lot, pavement and neighbours 452 and 454 unchanged.

Run Tools/import_cathedral.py in a queued Unreal editor session. Tools/porto04.py place() operates on the loaded world, replacing only the matching original shell and its street pieces. Exclude 453 from subsequent V3 dressing. Verify two placements and verify(world) after reopening the isolated Porto04/PortoGaia level. The installer never saves the shared map. Central controls the combined save.

## Validation status

Blender mesh, manifold edges, metric UVs, packed file reopening and FBX round trip checked. Native material, LOD, collision, circulation, performance and camera tests pending. No shared placement cleared.
