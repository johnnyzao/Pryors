# Exchange truck

Original fixed scenery model, built in Blender 4.5.15 for the TestZone on 26 December 2026 from the supplied and approved flat-front concept, archived here as concept.png. The shell changes to black at the player's request. No third-party model, Tripo scan or generated vehicle geometry. Dock07 project materials are recoloured and packed by atlas.py. See ../../Shared/Materials/README.md. The opposite side, roof, rear and underbody were inferred. This is a fixed booth with opaque tinted cab glazing and an open staffed compartment. It has no driver controls, skeletal rig, doors that operate, NPC, cash piles or external tables.

## Rebuild

From the repository root, run python -B Assets/Equipment/TradeTruck/atlas.py then blender -b --factory-startup --python-exit-code 1 -P Assets/Equipment/TradeTruck/build.py. The script saves a packed, five-assembly BLEND and one joined FBX and GLB, then renders inspection views under output/trade-truck/body. The GLB uses OpenGL normals. Do not use the GLB to import the DirectX normals into Unreal.

## Import

Use SM_TradeTruck.fbx with scale 1, rotation zero, no extra front-axis conversion. Unreal centimetres, +X nose, service side -Y. Origin is the ground point under the front edge of the service counter. X [-339,312.43], Y [-82.5,266.1], Z [0.02,287.8]. Use separate simplified collision for the hull, keep the space underneath the canopy free. Counter top Z 127, width 266 and depth 52. Stool centre (0,77), top Z 92, 41 by 36. Floor Z 43. Pendant centres (+/-76,55,225). Use a weak warm light below the cages for the occupant.

One slot M_TradeTruck with T_TradeTruck_BaseColor and T_TradeTruck_Emission in sRGB (emission multiplier 3.5), T_TradeTruck_ORM in linear RGB (occlusion, roughness, metallic), T_TradeTruck_NormalDX as normal without another green flip. UV0 reuses 16 swatches intentionally. Use separate engine-generated lightmap UVs if baking static lights.

## Checks and boundaries

44,348 triangles. All five assemblies and the combined FBX have positive signed volume, zero open/non-manifold edges and zero zero-area triangles in the Blender reopen check. Reopened GLB, FBX and BLEND agree on the bounds and triangle count. Geometry is composed of closed intersecting manufactured parts. The first inspection identified a dark seam at the rear roof joint and low UV density. The final pass unifies the roof, adds wheel well liners and sizes projections by solid. See initial-quarter.png and quarter.png, with hatch, back, profile, wheel and front in the same run folder.

verify.py and validate-materials.py confirm the three PBR channels. detail.py measures 290 texels/m (initial 110), gloss 0.33 and colour 0.54. The 1.19 degree relief and 0.00 shade range remain below its generic thresholds. The truck uses smooth intact enamel, steel and glass, with physical rather than baked grille, armour joints, studs, drawer locks, tread and lighting cages. The GLB does not bake cavity shadows. Inspect these in the engine's actual lighting before approving. Runtime collision, shadow quality, NPC fit, LOD setup and deployment belong to the Unreal integration.
- SHA-256 concept.png BA28910E8956AA8219F2B2E27EF38A95183A90CE2689AD7F7E343B9ECBF1C5E7
- SHA-256 SM_TradeTruck.fbx 861FE2C9C7591A6D90A6134CB7EF49C54DBD68993A7B043AD5B1E33BEB1CEB4E
