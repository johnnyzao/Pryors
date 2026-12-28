---
name: pryors-wardrobe-skins
description: Create fabric, dye, print and wear variants for fitted PRYORS clothing, bandanas and wearable accessories on Raven and Hush. Preserve fit, UVs and rig.
---

# PRYORS Wardrobe Skins

Read [PRYORS identity](../../../Docs/Identity/README.md) first. Follow [project rules](../../../AGENTS.md) and [preview permissions](../../../Docs/Rules/Previews.md). For a new cut, fit or attachment use [Wardrobe](../pryors-wardrobe/SKILL.md). For surface work read the [shared Blender workflow](../pryors-skins/SKILL.md) and keep that sibling skill installed.

1. Check the actual Unreal import source for both bodies. Work on private copies under a new output folder. Record hashes, slots, UVs and shape keys. Compare per-corner coordinates and physical panel placement on both sizes.
2. Before drawing, offer three or four written styles and wait for the player's selection. Follow the art direction authorisation in the project rules. Keep the approved cut and existing fit.
3. Check [shared materials](../../../Assets/Shared/Materials/README.md) and Content first. Record what the existing base cannot do before adding maps. Use [VTD](../../../Docs/Rules/Assets.md#texturas-pbr-com-vibetexturedesigner) for compositing and wear. Keep textile relief independent of printed colour.
4. Inspect the material overrides in PryorsFitting.cpp. M_StreetFit can replace every slot with a flat tint. For authorised integration verify the actual material after equipping, swapping body and reopening in Unreal Development. Check the match separately.

## Prints on a complete outfit

Use the [complete outfit comparison](../pryors-wardrobe/SKILL.md#complete-outfits) for a layered look. Check how much of the graphic remains visible around the opening of a jacket, a pocket or a bag strap. Compare placement and contrast on each requested body at full length and at game distance. Route changes to the cut, cuffs or pocket geometry to Wardrobe before painting.

## Textureholic

The [player's reference](https://x.com/swzydzn/status/2136799616368595199) points to [Textureholic](https://textureholic.com/). Two Neutral sources checked on 27 December 2026 are [46](https://files.textureholic.com/originals/30aa992d88616f79cf5ae7d31d43ed129399d986a508912ed826b61925b87bb0.png) and [47](https://files.textureholic.com/originals/0c4386157ee1b54e53d38f182aa8bab28110e1c9e41906a851be0a98bd2fe876.png). Both are 4000 × 4000 PNGs. Each filename stem is its SHA-256.

Check License on each item. These two allow commercial creative use without attribution and prohibit resale or redistribution of the originals. Keep originals private and outside Git and packaged content. Record the source, terms, crop, scale and blend in the recipe. Ship only the composed garment material.

Treat each image as a 2D layer. Test repetition, isolate useful variation with masks and remove baked lighting. Do not infer physical scale, seam continuity, normal, AO or roughness from brightness.

## Fitted garments

- Bandana. The December 24 refit has five panels on both bodies. Follow the [2048 × 512 textile profile](../pryors-skins/SKILL.md#approved-textile-profile). Check the nose, nape join and hem on both faces. Supply an explicit ink mask for dark pigments.
- Jacket. The same refit has one slot, overlapping UVs and collapsed triangles on both bodies. Verify repeat placement before committing to a pattern. For local marks use a separate placement mask independent of overlapping UVs or defer the mark. Preserve the original UVs.
- Wave. Inspect each size separately. Matching face counts do not guarantee matching UVs. Keep rigid finishes separate from fabric.
