---
name: pryors-weapon-skins
description: Create, adapt, review or integrate a skin, camouflage, decal, paint or finish for an approved PRYORS weapon, including its magazine, suppressor and the parts of its levels. Excludes new weapon bases, UV changes, car liveries and clothing.
---

# PRYORS Weapon Skins

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Read the [project rules](../../../AGENTS.md), [asset rules](../../../Docs/Rules/Assets.md), [preview rules](../../../Docs/Rules/Previews.md) and [shared material library](../../../Assets/Shared/Materials/README.md). Follow the required graphics and art approvals. Design approval alone does not authorise integration, publishing or spending.

## Select the approved base

1. Read the weapon HANDOFF.md under Assets/Equipment/Weapons. Confirm the current revision, finish, requested parts and reference. For changes to shape, fit, rig, UV or LOD use the weapon base workflow instead.
2. From the project root run `python -B .agents/skills/pryors-weapon-skins/scripts/check_base.py PX9S` with Pillow. Use the exact asset ID or --all. Record the hashes. A successful check verifies the inputs only. Compare against the approved revision before painting.
3. Copy the reported base into a new output/weapon-skins/<run>/<ID>/ folder. Preserve the ID, pivot, rig, UVs, tangents, slots, four levels, moving parts and original files. Never repack or regenerate a base. MK4A uses Base/MK4A. Archived TestSkin maps are optional diagnostics and must never ship.

## Paint the surface

For a full wrap, account for the grip, foregrip, receiver panels, magazine or fabric pouch and outer sight housing before painting. Include the visible grip surfaces by default unless the brief or approved reference keeps them bare. A textured grip can keep its relief under paint. Separate the controls, glass, markings and fasteners from the surrounding shell. For partial finishes keep the agreed boundaries. See the [approved PRYORS study](references/pryors-bundle.md) for shared charts, masks and before/after checks.

- Read paint.py and inspect T_<ID>_Zones.png and Mask.png against the actual mesh. Select exact RGB zone IDs before filtering. Red is body, green handguard or slide, blue stock, yellow grip, magenta magazine, cyan metal and white suppressor. Use only present zones. Preserve bare hardware, markings and unrequested surfaces. On PX9S isolate the suppressor. On GR12 inspect the drum and charging handle separately.
- Start from the approved BaseColor in sRGB and linear ORM (R occlusion, G roughness, B metallic). Preserve occlusion, wear, surface relief and normal orientation. Keep opaque paint nonmetallic and exposed metal metallic. Use Normal in Blender and NormalDX in Unreal with no second green inversion. Keep 2048 resolution, edge padding and mip coverage.
- Project continuous motifs in weapon space across seams. Compose each side separately. Check asymmetric markings for mirroring and shared UVs before adding text. If UVs prevent the design, revise the drawing or ask about the conflict. Add branding only on request using the approved whole logo.

## Paint the level parts

The parts of Standard, Enhanced and Masterwork wear the finish too, on a sheet of their own. Follow [Finish on the level parts](references/level-parts.md). It has the corrections of the player on the VX-9, the approved example: painted suppressor, detail on the drum and a drawing that connects with the magazine.

## Verify and deliver

Compare original and variant under identical light and camera in Blender and isolated Unreal Development SM5. Check both profiles, close details, grazing light, moving parts, all four levels and game distance. Verify the actual variant material is bound on both sides, including separate pieces. Check for missing paint, seam jumps, mirrored text, bleeding, changed normals and distant shimmer. Compare the source hashes again.

For authorised review label the renderer and show the original and both painted sides. Record the recipe, masks, sources, captures and limitations in the run folder. Wait for approval. When integration is requested, follow Bulk and Development, preserve the default finish and existing identifiers, test variant selection and switching back in Unreal, and report untested gameplay separately.
