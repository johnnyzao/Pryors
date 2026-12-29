# Cais de Gaia | Rabelo

Original static scenery. Local X runs from stern to bow, Z up. The origin is at midships on the waterline. The 16 m hull has a 3.86 m beam including rails, 0.53 m draft, 9.50 m masthead. The steering oar projects aft to X = -11.08 m. Keep the rear clearance outside the hull collision. No vehicle gameplay, animation, embedded lights or external branding.

## Sources and construction

The local boat search returned a framed house picture, with no suitable hull. Modelled from scratch in Blender 4.5.15. Three visual references consulted on 29 December 2026, with no photographic pixels, lettering or geometry incorporated:

- [Gaia towards Ribeira](https://commons.wikimedia.org/wiki/File:Rabelo_boats_and_Ribeira_seen_from_Cais_de_Gaia,_20250605_1623_9879.jpg) for the dark sheer, cropped red strake, casks and stays.
- [Steering oar and platform](https://commons.wikimedia.org/wiki/File:Rabelo_boats_in_Cais_de_Gaia_with_the_Dom_Luis_I_Bridge_in_the_background,_Porto,_Portugal_(PPL1-Corrected)_julesvernex2.jpg) for the crossed supports, boarding ladder, exposed planking and angle of the oar.
- [Moorings](https://commons.wikimedia.org/wiki/File:Barcos_rabelos_no_Cais_de_Gaia.JPG) for two staggered rows in the level.

One opaque slot, M_Rabelo, on all three manual levels. 14,788 / 4,212 / 1,972 triangles. Use SM_Rabelo.fbx as the base and import the two suffix files as its LODs. FBX uses scene units with a metre-to-centimetre conversion. Verify X and Z on import. Do not generate collision from the rigging. Keep water traffic independent of this mesh.

## Material

The Dock07 lamp VTD maps supply painted iron variation for the cask hoops. The shared catalogue lacks pitched hull planks, stave seams, hemp and salt-worn red timber. The pharmacy and arrival wood instances cannot supply this trim layout. The single 2048-square set repeats across every boat, with a six-metre horizontal period and eight horizontal strips using 11 px inset margins. Use wrapping U. BC is sRGB, N is linear DirectX, ORM is linear occlusion, roughness and metallic. The packed Blender material converts the green channel back for its own shading. Keep the DirectX texture unchanged in Unreal.

Run surface.py with Python, NumPy, Pillow and SciPy, setting VTD_ROOT to VibeTextureDesigner 0.1.0 (revision cd2ed2f5855dc8ad30f9e803f1d6fb8758ac8a28). It generates the flat trim mask and recipe under output/porto06-model/paint, combining exposed timber along the painted plank edges with layer_composite. No unique geometry bake is needed. The paint and iron stay separate. Run Blender in background with model.py to rebuild the packed source and all three FBX files.

## Checks

The control and close inspection are in output/porto06-model. The second pass clears the ladder foot, adds thickness to the hoops, separates staves and seats the cargo on timber rails. The last pass narrows the oar blade and terminates the red band before both stems. check.py reopens the source, renders three views, reimports all FBX files and checks material count, triangle area, UV bounds and length. Native collision, scale, material and performance checks belong to the level integration.

## Native installation

Use Tools/porto06.py in the editor Python environment. build() imports the source set into /Game/Pryors/Art/PortoGaia/Rabelo. With PortoGaia loaded after the river and bridges, call place() and verify(world). Neither function saves the shared map. Only the central installation owner saves it. The standalone script stages /Game/Pryors/Maps/Porto06/PortoGaia for isolated testing. Set PORTO06_SKIP_IMPORT=1 to reuse imported content or PORTO06_VERIFY=1 to check the staged level without writing.

The five static actors tagged Porto06 use one mesh and material. Three centres follow the bank at 6.5 m, two at 15 m, Z -5 cm. Five tapered hull boxes plus platform, mast and cargo collision exclude the steering oar and lines. The isolated test installed twice and reloaded. Ten side contacts passed. The bank itself (RiverGround0) intersects the 1.7 m probe. Capsule routes at 3.4, 10.7 and 21 m remained clear along the 120 m reach. No street, terrain, water or bridge edits.

Development, 1920 x 1080, 240 frames per view on the same module and cameras. Baseline and trial median frame times in ms were 7.03 / 6.40 at the stern, 6.57 / 6.53 in profile and 6.55 / 6.51 at distance. Profile calls were 638 / 646. Concurrent sessions make small differences inconclusive. The trial added no material warning. Reports under output/porto06-model/baseline-main-9tzaarmz and rabelo-main-se93m5e5. Collision log under output/porto06-test/verify.log. These checks cover isolated placement only.
