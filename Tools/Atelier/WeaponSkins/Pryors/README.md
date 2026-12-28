# PRYORS firearm finishes

Use the approved painted-grip sources from 27 December 2026. The SHA-256 manifest in approved.json covers 13 sets of four sheets. Preserve the existing meshes, levels, material slots, normal maps and base materials.

## Rebuild

Keep run.py, finish.py, audit.py and approved.json together in a fresh directory under output/. From the repository root, with Pillow installed and UE_ROOT pointing to the UE 5.9 installation, run the following commands. Adjust the script folder if needed.

    python -B Tools/RunTest.py -n 1 -- output/pryors-bundle/import/run.py
    python -B output/pryors-bundle/import/audit.py

The initial run reads output/pryors-bundle/revision and output/weapon-skins/pryors-bundle. For a permanent-source rebuild use a fresh directory with no sibling revision folder and no staged weapon maps. The script then reads approved.json and Assets/Equipment/Weapons/<ID>/Skins/Pryors. It verifies both normal sheets from Base/textures (Base/MK4A/textures for MK4A). The normal used in Unreal is the existing T_<ID>_Normal with one green inversion. The skin only imports 2048 × 2048 BaseColor in sRGB and linear ORM as masks. Streaming stays enabled.

The disposable project has its own Content directory. Its shared M_PryorsFinish is a duplicate of M_TideFinish with the RM red output connected to ambient occlusion, matching the approved material study. Green drives roughness and blue drives metallic. Every MI_<ID>_Pryors overrides BaseColor, Normal and RM. Bind the instance to slot zero on the weapon and split parts. Preserve any additional lens material.

The second Development commandlet reloads the assets in a fresh process and checks the parent, occlusion connection, texture settings and bindings. verified.json records the effective texture paths. The audit checks the allowed /Game paths and resolves the relative reimport filenames against the 26 approved PNGs. Interchange stores a historical factory identifier with the import machine path. Source lookup uses RelativeFilename.

Only merge delivery/Content and delivery/Assets into the matching project folders under the coordinator's Bulk registration. Keep the scripts and approved.json for future imports. Do not copy the disposable project or its base dependencies. NullRHI verifies persistence and references. Check actual shading, selection and restoration in the rendered game.
