# Digital camera

PRYORS shelf loot, kind 116. Built for the purple key house study in TestZone. The existing inventory icon and item rules remain in use. The camera is freestanding and uses the shelf's existing pickup behaviour. It has no animation or sound of its own.

| Property | Value |
|---|---|
| Unreal package | /Game/Pryors/Environments/Interiors/SM_HouseCamera |
| Object | 13 cm wide, 8 cm deep, 7.8 cm tall, centred on the floor, +X facing the viewer in Unreal |
| Levels | 396, 198, 66 triangles. Native screen sizes 1, 0.032, 0.012 |
| Surface | One opaque material, one 512 × 512 sheet. Base Color in sRGB, tangent normal in OpenGL, linear occlusion, roughness and metallic in RGB |
| Collision | One bounding box in the package. Display on the shelf disables collision |
| Input | Inventory V3 Digital camera, GPT Image turnaround in concept.png and its instructions in prompt.txt |
| Provenance | Original PRYORS geometry, technical proportions adapted from Assets/Interface/Menu/Basement/Shelf/objects.py. Dock07/steel and Dock07/rubber from the project library. No imported third-party shapes. Blender 4.5.15 LTS and VibeTextureDesigner 0.1.0, MIT |

## Reproduce

Use the project root and a copy of this folder in output/. Set VTD_HOME to the unpacked VibeTextureDesigner revision from Docs/Rules/Assets.md. Use a Python environment with Pillow, NumPy, OpenCV and SciPy. Blender 4.5 must be on PATH.

Run `python -B run.py prepare build check render` from the copy. The first step creates the neutral geometry and maps. panel.py creates temporary high-detail relief in Blender. textures.py applies the height maps and handling mask with the VTD Python compositor, packing the final linear ORM directly. Delta wear and the unaffected areas are in CONTROL.md. For the Khronos pass, run `node validate.cjs <path-to-gltf-validator-package>`.

Run the project decoration importer through the Unreal test queue with PRYORS_PROP set to the absolute path of the final folder. Use -RenderOffscreen -AllowCommandletRendering for material compilation. The recipe and atlas are specific to this item. Never invert the green channel before that import.

## Review

The Blender diagnostics compare the neutral and finished mesh, three levels, turned light, macro views, rear controls and equivalent shelf framing. The V3 Digital camera icon constrains the visible silhouette and the reference home.jpg guides the wear and subdued colour. The opaque lens carries a dark iris and a muted reflection.

Run `python -B Tools/RunTest.py -n 1 -- Tests/house_camera.py --development` with the house and camera packages present. The standalone fixture positions the player at the two bookcases. It checks the bounds, facing, collision state, an ordinary E pickup and a single matching item in the backpack. The second bookcase is checked after the normal distance refill. Tests/purple_house.py checks the lock and interior route independently.

The Development run on 2026-12-27 passed both shelf transfers. The native captures and log are under output/PurpleHouse/Checks/shelf-biot0fcd. The rendered import recorded 396, 198 and 66 triangles and the expected 8 × 13 × 7.8 cm XYZ bounds in output/PurpleHouse/Camera/ImportRendered.log. Approval by the player is pending.
