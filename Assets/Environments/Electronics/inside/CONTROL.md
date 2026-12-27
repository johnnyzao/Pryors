# Shop floor technical control

Site 29 in TierTwoLayout.h, in metres, floor centre at zero. Front faces −Y. This is a fitting study for assembly, with no runtime changes here. Check from 1 to 6 m, from the entrance and the rear door. Clear the central 2.2 m, leave the first 0.87 m for the window installation and do not alter the three interactive origins.

| Component | Method | Detail and wear control |
|---|---|---|
| Cases and shelving | Use ShopShelf and GlassCase final GLBs directly. Keep each glass pane independent | Retain approved lower corner chips C1, edge wear W1, warm lining, satin steel and oiled boards from ShopFurniture. Leave the boards clear between products |
| Sales desk | Counter and CashRegister final GLBs, keep drawer intact | Preserve C1 and C2 lower edge wear and the wood bevel. Do not duplicate painted reflections |
| Partition | Reuse existing finish and steel edging | Keep clean above foot height. Do not repeat prominent chips |
| Server | Use Server/boxes.json as dimensional control, with clear infill at the moving door for a view of equipment | The block supplies no damage reference. Use SteelProps charcoal, black, steel and grille regions for equipment, with no additional bare metal or random damage. Door fits and rack faces inferred |
| Equipment | Place local product modules on the actual shelf surfaces | Inspect depth against panes and the narrowest 24 cm shelf bay |

Reference controls are the approved ShopShelf, GlassCase and Counter concept.png and CONTROL.md files in Assets/Environments/Interiors, plus the 3D objects and world rules in Docs/Identity/README.md. Reuse shared project materials. No separately generated textures.

## Layout from room.png and street.png

The sales desk runs along the left side, with a register, writing tools and job slips on the near end. The bench in the back has a wall tool rack, parts drawers and an articulated lamp. Coils hang near the phone case. Keep glossy highlights on the metal where the light reaches it, with a clean surface between feet and corners and no new weather damage inside. The imagery shows a long glass counter with exposed edges. Use the existing functional cases at their actual sizes for the two loot locations and the long lower glazed unit ahead of the service desk. Exclude all four interactive case parts from the static Unreal export. Keep the product meshes independent.

## Assembly and evidence

Import inside.py and call build() once. The result is a Blender collection containing the fixtures. COLLISIONS contains world-space min and max corners in metres after the build. Positions use local shop coordinates. The two native cases do not appear in that list because they provide their own collision. Their bodies and panes have the native_case flag. The other glass surfaces use M_ShopGlass. The server and camera here have no script or gameplay state. Products are static dressing, including the 25 objects inside the cases.

The original left-hand partition runs to −1.0 m. It ends at −1.10 m in this assembly to preserve the central 2.2 m requested for circulation. The partition uses the existing 1.5 m Dock07/ivory VTD maps derived from the [Poly Haven plastered wall](https://polyhaven.com/a/plastered_wall), CC0. SteelProps and ShopFurniture supply the hardware, counters, tool racks and shelf bodies. The chair, stool, clock and sockets share the original HomeKitchen sheet. The mounted camera uses the local prepared LOD1 of [Security Camera 02](https://polyhaven.com/a/security_camera_02) by Garrison Gager and Yann Kervran, CC0. The electronics come from the adjacent stock module. No simulation meshes or outside source files were imported.

Run from the root with Blender 4.5 in the background.

```powershell
blender -b --factory-startup --python-exit-code 1 -P output/electronics-01/inside/check.py
```

The isolated check passed on 27 December 2026. See check.json and bounds.json for the evaluated objects, 18 obstacle boxes and bounds. All 255 products passed pairwise axis-aligned separation, height and support-level checks. Both native case groups have their correct part flags, and the closest item clears the glass by 69.1 mm. The final tested module had 300 objects, 53 mesh datablocks and 32,373 placed triangles including the native props. A handheld console sits beside the laptop in the left case to match its loot set. No object enters the central aisle or window band. The language test passed with 2,476 texts and no errors. Room lighting, reflections, native interaction, LOD transitions, frame cost and in-game appearance need checks in the assembled scene. This test makes no statement of artistic approval.
