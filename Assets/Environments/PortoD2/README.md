# Porto D2 | Escadas da Guarda

The player authorised the equipment shop on the Gaia frontage, River index 402. The D2 building measures 35 by 18 m. Its upper storey is exterior only. A 5.6 m covered entrance rises from the street edge to the shop floor at 41.97 m. Three double-sided islands, two side bays, a long counter and rear lockers keep the sales floor open. The shop displays equipment. No new vendor rules or pickup permissions are assigned by this placement.

## Runtime ownership

UPryorsPortoD2 runs only in PortoGaia on each world, including the dedicated server. It loads the building and native fittings before removing the exact body, roofs and panes from the generated cube batches. A future generator reservation may remove those 43 instances in advance. Do not mount the editor placement from the concept study as well. There is no ground cut and no level save. The level remains with the map coordinator.

Shell.json.gz contains 2,668 triangles in Unreal centimetres, with XYZ, normal and UV per corner. The four display streams use the source material colours on simplified meshes. They come from Assets/Equipment/Revision-03/models, processed by the isolated D2 Blender study. export.py runs on the fitted D2_Site.blend with its reduced SM_D2_* display FBXs beside it. The streams are sufficient to rebuild the native packages with Tools/import_porto_d2.py through the project test queue. Keep the output in the cooked Interiors/PortoD2 directory. The dedicated importer uses the Dock07 projection helper with a private destination and the shared shop glass and pharmacy lamp. See Assets/Shared/Materials/README.md for metres, channels and provenance. The native fixtures use Interiors meshes with floor pivots and positive X fronts.

## Verification

Run python -B Tests/porto_d2.py against the current River terrain and exports. The front ranges from 38.2157 to 39.8273 m, rear from 41.0629 to 41.9072 m. The fitted ramp follows the triangle boundaries at the public edge to within 2 mm. No rear access was assigned. Do not flatten the street. In Unreal Development run PortoGaia with -PryorsD2Check. Inspect PORTO_D2 for location, removed count and 36 shelves, then D2_RESULT for capsule sweeps in both directions and both shoulders at rest and aim. This diagnostic does not drive two pawns. Cross in both directions on two clients at walking and running speeds before gameplay sign-off.
