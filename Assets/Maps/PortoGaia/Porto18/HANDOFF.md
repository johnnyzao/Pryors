# Beira-Rio market hall · Porto 18

Lot 81 only. Central installed the replacement in PortoGaia and owns the shared map and the V3 exclusion. Reapply after a V3 regeneration.

On 2026-12-29 the shared map passed 510 capsule sweeps and four counter checks after reopening (output/porto-central/batch-ut_xciax/shared.log). Run python Tools/RunTest.py -n 1 -- Tests/porto18.py review live for the two native passes. The first run used copy 2 with shared Content. See output/porto18-outside-a5ti5p46 and output/porto18-inside-1xs2b2h4 for screenshots and medians. Concurrent workloads preclude attributing the frame times to this building alone. The FBX importer reported near-zero tangents and binormals. Check small trim during future revisions.

## Reference and scope

The [river front](https://www.viveroporto.com/wp-content/uploads/2017/09/mercadobeirario-1024x682.jpg) and [hall](https://img.archiexpo.com/images_ae/projects/images-om/94835-20137735.jpg) inform the pediment, light stone, salmon bays, ornamental iron, exposed trusses and suspended rings. These photographs are references only. No photograph, external model or new texture is distributed. The relief shield is simplified. The stair flights, scale and fittings adapt the hall to the existing sloping lot. The east shop window is closed. The three public routes are north, south and west. The goods are scenery, with no interaction or new shop economy.

## Rebuild

From the repository root run Blender 4.5 in background with --factory-startup --python-exit-code 1 -P Assets/Maps/PortoGaia/Porto18/build.py. The project-owned [CornerMarket workshop](../../../Environments/CornerMarket/Architecture/workshop.py) projects UVs by actual surface size. BeiraRio.blend is the editable shell. SM_BeiraRio.fbx contains its UCX hulls. The reusable furniture and groceries are separate in placements.json for instancing. materials.json lists the existing Unreal packages verbatim.

The Town salmon plaster and clay roof use the Porto V3 palette. The other ten surfaces use the existing CornerMarket material family. See its [manifest](../../../Environments/CornerMarket/Architecture/manifest.json) for physical scales and channels and the [shared library](../../../Shared/Materials/README.md) for Dock 07 VTD sources, including the CC0 plaster scan. Preserve DirectX normals in Unreal. Granite, iron, ceramic and floor relief stay in the shared textures. Projecting sills, pier caps, eaves, rainwater fittings and sections of the windows are geometry. Do not stamp identical damage on repeated stalls. No new texture memory is allocated by the import.

The pivot is the lot centre at (-24785, 19549.35, 810) cm. Local X follows p0 to p1 and positive Y points south. The north stair climbs 298 cm, the south stair 56 cm and the western flight 108 cm. Continuous convex ramps match the steps. All floor heights are local to the pivot. Seven short-range, shadowless ring lights use 3800 K, 1250 lm and 610 cm attenuation. Props cull between 35 and 45 m. The Blender shell has 54,504 triangles before import, 177 collision hulls and 12 material sections. There are 864 placements. These counts do not measure performance.

## Native check

Through the test queue use Tests/porto18.py with stage, outside and inside. The script Tools/porto18.py imports the dedicated assets, creates /Game/Pryors/Maps/Porto18/PortoGaia from the read-only source, installs twice and reopens it. For a combined run call import_assets(), install() and verify(world). Only the explicit standalone entry saves the staged level. The route test checks capsule sweeps through the three entrances and both aisles, floor continuity and four counter approaches. Check the V3 [street](../River/Facades/Street.png) and [cellar](../River/Facades/Cellar.png) beside the native captures. No change to the shared map is part of this source.
