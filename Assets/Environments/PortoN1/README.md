# N1 | Avenida de Ramos Pinto

Player approved the fitted entrance on 28 December 2026. Preserve the [street view](Street.png), [flush approach](Pavement.png), [dance floor](Interior.png), [side rooms](Lounge.png) and [bar](Bar.png). The bar view includes the final 32 cm service adjustment. The other interior views predate that adjustment. Keep the 16 by 13 m dance area, 4.8 m opening and original furnishing scale. No music, scripted staff, sales, loot or new interaction rules are part of this geometry delivery.

## Assembly

N1.blend packs the source and isolated review surroundings. The centre is (-262.86, 258.655, 14.38) metres in PortoGaia with yaw 154.7205986196. The front follows the street. Blender Y points into the hall and is negated on extraction. The existing project meshes are Sofa, Counter and Table from Interiors and the CornerMarket bottle. The surfaces use the shared Dock07 library. Unreal uses existing bridge, market and furniture materials by function. Check their appearance and brightness against the approved images in the game.

Run extract.py in background Blender 4.5 from the root to rebuild geometry.json.gz. It excludes the surveyed road and bank and keeps UVs. Run Tools/import_porto_n1.py through the queued Development Python commandlet to import the two assets under /Game/Pryors/Environments/Interiors/PortoN1. Structure includes the walking surface, retaining geometry and collision. Fittings have no collision and are skipped on dedicated servers. The existing Interiors cook rule covers both. UPryorsPortoN1 handles only PortoGaia. It replaces the matching body, two roof pieces and 68 panes, or accepts an already reserved shell. Do not also place a copy in the level.

## Terrain contract

Use Tools/porto_n1_fit.py clip on the original layer-zero faces through Tools/porto_ground_cuts.py after coastal shaping. No terrain insertion. The venue provides the approach and slab. indices.json records the 255 affected original face IDs. The source survey in sections.csv and fit.json covers all four sides, both sides of the threshold and the bank behind the venue. The 2.31 m transition retains all tagged road and pavement triangles. It ends in 60 cm of level paving. Keep the full 5.29 m clearance between caps. Rear containment reaches 6.696 m. There is no rear entrance.

Run python -B Tests/porto_n1.py before composing the bank. Verify the joint batch and saved bank separately. In the combined Development build pass -PryorsN1Check in PortoGaia for both directions of the capsule sweeps and floor traces. Check the log for N1 placed and N1 static capsule routes PASS. Repeat on foot, walking and running from both sides of the street, then with both shoulders and two opposing clients. Check for floor clipping, gaps, duplicated collision, material substitution, retained earth and camera compression. The static check alone cannot certify live traversal.
