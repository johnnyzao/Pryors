# Porto 07 cable line parts

Original scenery meshes for a decorative line. Run `python atlas.py` with Pillow and NumPy, then `blender -b --factory-startup --python-exit-code 1 -P build.py` from this folder. Blender 4.5.15 LTS saves the editable assembly with packed textures and reopens every FBX to check the pivot, dimensions, UV range, triangle areas and material order.

| Mesh | Triangles at LOD 0 / 1 / 2 | Placement in Unreal, cm |
|---|---|---|
| Cabin | 2076 / 1164 / 508 | Grip at zero, base at -388, hanger on local -Y. Uphill lane at -265, downhill at +265 with 180° yaw. |
| Shaft | 2236 / 704 / 72 | Ground origin, 1000 high. Scale Z only to cable height. Flange radius 72.5, shaft radius 55 tapering to 40. |
| Crosshead | 2344 / 1480 / 492 | Origin at cable level above shaft. Wheel centres at Y ±265 and Z -22. Orient X along the line. |

Use the base FBX followed by the separate _LOD1 and _LOD2 files. Leave Force Front X disabled. Keep moving cabins nonblocking. Provide simple tower collision during placement. The grip assembly is rigid. Check clearances at span changes and in station turns in the native scene.

Slot 0 uses Atlas on all levels. The four quadrants reuse the project’s VibeTextureDesigner 0.1.0 Dock07 steel, lamp and rubber tiles at a nominal metre per quadrant, with a second steel tint for galvanised hardware. The common library has no prepacked set combining these finishes. See [source recipes and rights](../../../../Shared/Materials/README.md) and atlas.py for the exact remap. Repeated UVs are intentional, with borders inset to limit mip bleed. Long faces fit within a quadrant. No external geometry or unique wear bake.

Use 1024² Atlas_BaseColor in sRGB, Atlas_ORM linear (occlusion, roughness, metallic), Atlas_Normal in DirectX normal mode. Atlas_OpenGL is for Blender only. Cabin slot 1 is two-sided smoked Glass, linear colour (0.034, 0.069, 0.083), roughness 0.18, opacity 0.62. Check the visibility of the seats under daylight.

Source verification only. Native material, fit, LOD transitions, circulation and frame cost remain with the map integration.
