---
name: pryors-3d-assets
description: Make or redo any 3D asset of the Pryors game, from a Nano Banana image to a light Blender PBR model whose detail lives in worked textures (relief, shade, wear, rust, labels) instead of triangles. Use automatically when asked for a new item, prop or model, to redo or improve one, when a model or texture looks plain, flat or blurred, or to assess 3D generation in Tripo, even with no image attached. The family skills (decoration, vehicles, clothing, scenery) also follow its detail method. Excludes isolated icons and mere import of approved models.
---

# Pryors 3D assets · 3.1

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Apply the [root rule](../../../AGENTS.md), the base selection in [pryors-graphics](../pryors-graphics/SKILL.md) and the [asset rules](../../../Docs/Rules/Assets.md). Make use of research already done. Distinguish study from implementation. In Codex confirm explicit authorisation for Astra 6.3 before art direction or preview. Do not assume authorisation from another task.

For ordinary scenery without a Nano Banana concept requested or approved for this version, use [Blender + VTD](../blender-vtd-pbr/SKILL.md) without asking for a PNG.

## Before modelling

- Identify the item in Assets, Content, Source and Docs. Recover icon, model, measurements, pivot, interaction and approved state. Keep the original as a control. For new items use the orientation and scale of the family and flag hypotheses.
- Before modelling from scratch (especially for everyday, industrial, medical, furniture or vehicle-part props), check **NVIDIA SimReady Assets** on demand with `python .agents/skills/pryors-graphics/scripts/simready.py search <terms>`, inspect with `info <asset_id>`, and pull only what is needed with `fetch <asset_id> --mode thumb` (quick visual reference) or `--mode geometry` (USD without heavy texture packs, saved to `output/simready/`). Use it in Blender as a proportion/silhouette reference, retopology base or high-poly bake source—never import raw SimReady meshes or MDL materials into Unreal, and keep `PROVENANCE.md` plus CC BY 4.0 attribution in the family README whenever geometry or textures are derived.
- Look for the Nano Banana concept approved for this version. If it is missing, deliver the best existing image and a prompt ready to paste, adapted to the object. Without an original, start from the description. Ask for the PNG before the reconstruction. Do not submit files, order 3D or spend credits.
- In the prompt specify silhouette, colours, materials per part, signs of use and details recognisable in game. Ask for the whole piece with visible contacts, uniform background, diffuse light, no hands, invented brands or interface. For complementary views follow the family. Flag inferred faces and ask for another view if an unknown changes the function.
- Visually open the PNG, the syringe as the precision standard and the relevant examples of the [material library](materials/recipes.md). The PNG of the request determines identity and condition. Zoom into each component and start the [control sheet](references/quality-control.md) in the study folder before building. Include all the requested and distinctive details. In Estiva, for example, if visible, separate the fold of the tabs, rivets, wires, ribs, grip texture, brushed finish of the rod and the three rings.

Before any change create the [imperfection map](references/quality-control.md#mapa-de-imperfeições) of the PNG and keep an initial view. Also identify what the previous version already got right. If the request is for materials only, the construction pass checks and preserves the approved base. Work on a copy, without remodelling, redoing UVs or changing pivots.

## The rule of detail

A light piece looks rich because of its textures, not its triangles. Before modelling read [Detail lives in the texture](references/detail.md) and write in the control sheet, for each part, whether its detail goes in the mesh or in the texture, and which sheet it uses. This holds for every family, including those with their own skill. For a room, cabin or any closed place, also read its sections on [light](references/detail.md#light) and [insides](references/detail.md#rooms-cabins-and-other-insides) before modelling: both are decided at the start, not added at the end.

## Pass 1 · Construction

Work on a copy at real scale in Blender. Separate moving parts, grip, pivots and transparencies. Model what changes outline, shadow, contact, clearance or parallax, including visible thicknesses and engravings. Compare the neutral mesh with the concept at the same angle and in profile and from the back. Correct the shape before texturing. If the PNG enlarges one of the parts, preserve the physical scale and also offer an individual comparison with equal framing.

## Pass 2 · Materials

Finish every piece in Blender with the [detail method](references/detail.md#make-the-surface): model the panel in detail, record its height and work relief, shade, wear and gloss from it. Flat colour with a few scratches is not a finish.

1. Adapt the library recipes in an isolated folder. Prepare UVs with margins and without overlap in the areas of unique wear. Distinguish materials, orient the grain or brushing and use the [VibeTextureDesigner procedure](../../../Docs/Rules/Assets.md#texturas-pbr-com-vibetexturedesigner) for composition and wear. Combine curvature, occlusion, position and masks with localised painting. Reproduce each distinctive mark of the reference with its own mask in UV or local coordinates, including scratches on smooth panels outside the contact areas. Separate those masks from the procedural wear, so that reducing noise or polishing the material does not erase identified marks. Place secondary wear where there is friction. Avoid uniform noise and light painted into the colour.
2. Connect to the Principled BSDF sRGB base colour, tangent normal and linear roughness/metal. In glTF use OpenGL normal, G for roughness and B for metal. Convert to DirectX exactly once at integration. Choose resolution and detail scale by family. Test each material under moving light, even in a shared atlas. Justify constant parameters for glass, paint or other simple parts.
3. Keep PNG, scripts, versions, BLEND with packed textures and standalone GLB. Reopen without depending on external paths. Check dimensions, pivots, tangents, materials, triangles and cost. Validate with Khronos, investigate warnings and run in the root with Python and Pillow, replacing the path.

```powershell
python .agents/skills/pryors-3d-assets/scripts/verify.py caminho.glb
python .agents/skills/pryors-3d-assets/scripts/validate-materials.py caminho.glb
```

## Pass 3 · Polish and rejection

Run `python .agents/skills/pryors-3d-assets/scripts/detail.py piece.glb` and correct each `LOW`, or write why it stays. Then compare with the previous version under the same light.

Run the [complete visual protocol](references/quality-control.md). The connection and pixel tests do not certify artistic quality. Correct each failure on your own initiative, repeat the affected views and the tests of the final file. Compare PNG, previous revision and result at 100% before the enlargements. If a distinctive mark visible in the reference at the same scale disappears, or a detail already achieved is lost, correct it and compare again. A visible failure blocks completion. If a concrete limitation persists, present the study as incomplete with evidence. Do not wait for the player to do the first inspection.

In the authorised preview in desktop Chrome, allow consulting the PNG, and rotating and zooming original and result in sync with equivalent light and scale. Without an original, compare the base without finish with the final piece and identify it as a study. Include macro, profile, back, mesh and an option to turn PBR off. Preserve previous versions. Keep captures in output/ per run.

For authorised implementation archive the sources in the family, follow Caldera and the rules for icons, catalogue, language, contacts and validation in Unreal Development. A preview does not prove integration. Only consider Tripo with a persistent limitation documented after correction. Show the view, impact in game, alternatives tried and expected benefit. Follow the credit control of the graphics skill. Never trigger an operation automatically.
