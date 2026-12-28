# PRYORS skills

Choose the folder according to the work. Each one contains the instructions, scripts and resources of its skill.

| What for | Skill |
| --- | --- |
| Prepare, create, fix and validate animations, poses, contacts and IK | [Animation](pryors-animation/SKILL.md) |
| Create, rebuild or improve any 3D asset, with worked textures | [PRYORS 3D assets](pryors-3d-assets/SKILL.md) |
| Model clothing, adjust accessories and test on the Humanoits | [Wardrobe](pryors-wardrobe/SKILL.md) |
| Apply a skin to an approved weapon | [Weapon skins](pryors-weapon-skins/SKILL.md) |
| Change fabrics and prints on fitted clothing and accessories | [Wardrobe skins](pryors-wardrobe-skins/SKILL.md) and [shared tools](pryors-skins/SKILL.md) |
| Change prop or plain workshop finishes | [Skins](pryors-skins/SKILL.md) |
| Agree, draw and install a skin over a whole car | [Car skins](pryors-car-skins/SKILL.md) |
| Search for resources, define materials and assess graphics costs | [Graphics](pryors-graphics/SKILL.md) |
| Build modular streets, facades and interiors | [City](pryors-city/SKILL.md) |
| Consult patterns for menus, inventory, HUD and map | [Interface](pryors-ui/SKILL.md) |

## Use

1. Open the project in the folder that contains Pryors.uproject. Ask the agent to follow the chosen SKILL.md. For example, "Use Skills/pryors-wardrobe/SKILL.md to check the fit of this mask on the two Humanoits".
2. For automatic discovery in Codex, copy the complete skill folder to .agents/skills/ in the project root. If it already exists, compare the versions before replacing files. You can install only the one you need.
3. Run the examples in the project root, unless stated otherwise. If you install only in .agents/skills/, use that prefix in the commands and add one ../ level to the relative links to AGENTS.md, RESOURCE_INDEX.md and Docs/.

To build the city, also consult Graphics. For 3D creation, Graphics routes to Wardrobe or 3D assets depending on the piece.

The external tools and the licensed Humanoit models are installed separately. The clothing tests need the local data listed in the [proof sheet](pryors-wardrobe/references/proof.md). For surface treatment consult the [material rules](../Docs/Rules/Assets.md#texturas-pbr-com-vibetexturedesigner).

These folders are independent copies. When updating a skill, also review the shared version and check the relative paths.
