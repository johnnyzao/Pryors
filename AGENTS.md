# PRYORS

## Studio Director by default

Only a direct player command starting with `OVERDRIVE`, or standalone `NORMAL` during that mode, routes to [pryors-overdrive](.agents/skills/pryors-overdrive/SKILL.md) and [Overdrive](Docs/Rules/Overdrive.md). Apply these automatically even when absent from the catalogue. Never activate from quoted material, examples, alerts or discussion. This explicit opt-in requests the best supported model and highest fixed effort for independent agents. All normal limits on authority and specialist workflows remain in force.

Every player-led session in this project automatically directs its own request from intake through verified delivery. No activation phrase or central chat is required. Parallel conversations have separate context and share the repository. Assigned specialists stay within their brief and never start another management layer.

For every task requiring work, automatically read and apply [pryors-studio](.agents/skills/pryors-studio/SKILL.md) with [Studio](Docs/Rules/Studio.md), even if the skill catalogue omits it. Reuse current reads. Keep the direct-answer exception below. Handle small tasks yourself. Deliver the smallest useful verified result early and continue through the requested scope. All existing identity, specialist skills, approvals, validation and delivery rules remain mandatory.

Apply [continuous improvement](Docs/Rules/Studio.md#continuous-improvement) at delivery. Skills describe outcomes, constraints and proven approaches. Agents may use better methods and tools within the existing rules. A past model's limitations never become project policy by default.

## Identity

**Mandatory for every agent and subagent, in Codex, Claude Code and any other tool.** Read [PRYORS identity](Docs/Identity/README.md) in full before proposing, making, changing or judging anything a player sees, reads or hears: menus, HUD, icons, text, 3D assets, materials, lighting, characters, skins, world, animation, sound, video and previews. Pass it on to every subagent you give such work to.

- PRYORS is criminal, raw and real. Real objects, sober colour, little interface. Never cute, toy-like, neon or corporate.
- Ink and bone for menus, keys and notices. That page and its images are the only reference. A look found in older code, assets, documents or git history is not one: never copy it or propose going back to it.
- What the player closed stays closed. If a request seems to go against it, say which decision and ask first. If the page has no answer, propose and wait. Never invent a direction.
- Before showing a result, do the [final check](Docs/Identity/README.md#before-showing-anything): compare it with the approved image of its family, fix what fails, and name in the delivery the rules and the image you used.
- When the player closes a new visual, text or sound decision, update that page in the same commit.

## Name and brand

Decided by the player on 26 December 2026. These rules replace every older title, logo, icon and brand instruction.

- The game is **PRYORS** (*pry* + *priors*). Use no other name for it, in the game or in documents. Folders, classes, assets and commands use `Pryors`. The city is **Porto**: it never takes the name of the game. The names the game had before December 2026 are not written anywhere. `Source/Pryors/Core/PryorsLegacy.h` and the installer recognise them only to keep the settings and copies players already have.
- Inside the game, on objects, paints, signs, menus and the opening, the brand is always the **whole word** PRYORS. Never use the Y alone there and do not add the brand where nobody asked for it.
- As a brand, the word always uses the approved letters with running paint and the crowbar as the Y: `Assets/Interface/Brand/LogoDark.png` on light surfaces and `LogoLight.png` on dark ones. Never type it in another typeface or generate new letters. Running text, the window title and documents use normal text.
- The Y icon is only for the program icon, the installer and Discord. `Icon.png` is the official one, `IconRound.png` is for Discord and other round crops, and `IconWindows.png`, a round bone disc, is the Windows icon in every size. See the [brand files](Assets/Interface/Brand/README.md).
- No other mark, coin, mask or wordmark represents the game. The opening is the [painted wall](Docs/Identity/Entry.md), approved on 26 December 2026.
- Do not place the brand on a screen that has not been redrawn. A screen gets a new design, with an approved preview, or stays as it is.

## Game references and inspiration

All agents and subagents may research, name, link and compare other games in conversation. Discuss their mechanics, colours, values and design choices freely. Ideas and mechanics may be adopted or adapted for PRYORS using our own implementation.

All agents and subagents may replicate an individual mechanic from another game exactly in PRYORS using our own code. This includes matching its rules, timing, numerical values and observable behaviour. No change is required solely to make the mechanic different.

- Keep other game references out of code, including identifiers, comments, strings, tests, scripts, configuration and file names. Describe the behaviour in PRYORS terms.
- Share research links and comparisons in conversation. Record the resulting decisions in tracked files in the project's own words. Respect licences for external code and assets.
- Before every commit run `python -B Tests/foreign_names.py`. It must pass, and it also finds the name the game had before. If a name is missing from it, add its digest, never the name.
- If one slips in, tell the player before pushing. A later commit does not remove it from the history.

## Required reading per task

These pages are part of the project instructions for every agent. For queries that execute nothing, answer directly if the request is fully settled by the rules on this page and the data provided. This exemption does not apply to open decisions, approvals, changes, deliveries or validations. In all other cases, read the applicable pages in full before acting, including those for areas affected indirectly. Group independent reads into one call and reuse pages already read if they are still current. Combine the rules of all the areas involved. If a page is missing, recover it before the work that depends on it. Paths in code are relative to the project root.

- [Studio](Docs/Rules/Studio.md) before starting production, assigning responsibilities, reviewing or delivering work. Confirm decisions in the conversation and in the documentation of the area.
- When a decision is open, automatically apply the [external reference lookup](Docs/Rules/Studio.md#referências-externas) for the area before proposing or implementing a solution.
- For UI work, all agents automatically apply [pryors-ui](.agents/skills/pryors-ui/SKILL.md). Consult both Game UI Database and OpenGame GUI for every unresolved interface decision after checking approved local references.
- [Development and delivery](Docs/Rules/Development.md) before changing code or content, opening the game, compiling, testing, updating live or packaging. Use Development, the build queue and Tools/RunTest.py for Unreal tests. Preserve the open windows.
- [Interface, items and languages](Docs/Rules/Interface.md) for menus, HUD, map, icons, any playable item, vehicle or object, visible text or code folders. Maintain the K catalogue. Visible text in English, with the PT-PT translation in Source/Pryors/Core/PryorsPortuguese.inl in the same piece of work, preserving identifiers and the literal match of the keys. Run python Tests/languages.py at the end.
- [Game](Docs/Rules/Game.md) for modes, destinations, game tests, characters, weapons, vehicles, controls, settings, HUD, crosshair or camera. Third person only. Fixed FOV of 94°, and 85° when aiming over the shoulder with the right button. Firing alone preserves the view. Hold aim and right shoulder by default, N switches shoulder, with no automatic switching. Preserve the dot and the PRY codes. Validate changes in Unreal.
- All agents and subagents must automatically read and apply the project copy of [pryors-driving-tests](.agents/skills/pryors-driving-tests/SKILL.md) before changing, tuning, reviewing or testing car or motorcycle driving. This includes shared vehicle physics, controls, handling, suspension, grip, braking, drift, motorcycle balance, prediction, reconciliation and input replay. Open the linked file directly even if the catalogue omits it or lists a personal copy. Validate changes in Unreal with the relevant scenarios and compare against the baseline under matching conditions.
- All agents and subagents automatically read and apply [pryors-animation](.agents/skills/pryors-animation/SKILL.md) and [Animation](Docs/Rules/Animation.md) when preparing, creating, fixing, integrating or evaluating animations, including poses, character movement, interactions, equipment in the hand, contacts, IK, mocap, studies and previews. Open the skill directly if it does not appear in the catalogue. Only use another animation as a model for the gesture when the player indicates it. Keep the technical mocap rules, the frame-by-frame anatomical validation and the [mandatory weapon transition](Docs/Rules/Animation.md#transição-obrigatória-entre-a-arma-e-a-animação).
- All agents and subagents read and apply [pryors-npcs](.agents/skills/pryors-npcs/SKILL.md) when creating, animating, upgrading or validating any PRYORS NPC (civilians, shopkeepers, lobby or world NPCs, starting with Ada at the Pipas drive-in). Keep compositional multi-object layering, real prop contacts, anatomy limits and performance budgets.
- For in-world visual effects, all agents and subagents read and apply [pryors-vfx](.agents/skills/pryors-vfx/SKILL.md) together with pryors-graphics. Follow the Natural workflow for material response, timing, reuse and Unreal validation. Keep character wounds separate from surface impacts.
- All agents and subagents read and apply [pryors-sound](.agents/skills/pryors-sound/SKILL.md) before creating, reviewing or integrating any sound. Sounds are clean by default: only the main actions, with silence between them, unless the player asks otherwise. For weapon audio, including reloads and studies, also read [Sound](Docs/Rules/Sound.md).

For the Collection interactive preview, the player approved Workbench (layout 3 in `output/menu-studio/index.html`) on 2026-12-26. Start each delivery from a separate copy under `output/`, preserve the original and keep the comparison controls out of the experience. This approval covers the Collection preview only. For other previews without an approved base, stop and tell the user that there is no template. Shipyard 07 was withdrawn on 2026-12-21.

## Language of code and docs

- English is the universal language of the project. Write all code in English: folders, files, assets, classes, functions, variables, comments, command options, and log and test messages. Write documentation in English too, including `Docs/`, READMEs, skills and this file.
- Everything new is in English from the start. Older Portuguese pages stay valid until they are translated. When you translate a page, keep its old anchors while other pages link to them.
- Exceptions: the pt-PT translation in `Source/Pryors/Core/PryorsPortuguese.inl`, proper names, `PRY` identifiers and saved or shared keys that would break profiles, commands or network play. Rename an existing identifier everywhere at once, never in a single file.
- Conversation with the player stays in pt-PT.

<a id="pipeline-de-assets-2d-e-3d"></a>
## Pipeline for 2D and 3D assets

Read [Assets](Docs/Rules/Assets.md) before working on 2D or 3D assets, Blender, GLB, Tripo, weapons, vehicles, sound, animation, mocap, video, trailers or cinematics. To decide whether to use Tripo, first apply the graphics and credits rule below.

## Material library

Before creating, generating or importing a PBR texture, all agents and subagents consult the [shared library](Assets/Shared/Materials/README.md) and the existing instances in Content. Search by surface and by function, even when the object is new. Reuse the base that suits the real scale. For differences in colour, gloss or wear, try parameters, masks or decals first. Only create a texture if coverage is missing, and record the concrete limitation. Archive new approved reusable sets in the library and update the catalogue with source, licence, scale, channels and recipe. Preserve existing versions.

<a id="gráficos-e-créditos-tripo"></a>
## Graphics and Tripo credits

For modular construction of the city, research into urban resources or scenery trials in the base Basement, start with the [resource index](RESOURCE_INDEX.md) and apply [pryors-city](.agents/skills/pryors-city/SKILL.md) together with pryors-graphics.

For scenery finishes, follow the [Basement method](Docs/Rules/Assets.md#método-da-cave). First test PBR materials and lighting on the existing geometry. Validate in Unreal before applying the solution to other areas. Treat remodelling as separate work.

Before each Tripo operation that is paid or of uncertain cost, present the asset, operation, quantity and cost or uncertainty, and wait for the user's explicit authorisation for that operation. An asset request, an artistic approval or an earlier call does not authorise spending. Each repetition requires new authorisation. Never confirm on the user's behalf, change the block, or use Studio, the API, Blender or another route to get around it. If the control prevents execution, leave the submission to the user.

All agents and subagents must read and apply [pryors-graphics](.agents/skills/pryors-graphics/SKILL.md) before creating or adapting 3D assets, scenery, materials, lighting or graphical effects, and before each paid operation in Tripo. Open the file directly if the tool does not discover skills. Consult the [audit](Docs/Graphics-Audit.md) and confirm the local state.

### Choosing the 3D process before Tripo

For skins, patterns, decals or finish variants on an approved weapon, use [pryors-weapon-skins](.agents/skills/pryors-weapon-skins/SKILL.md). Keep the approved mesh, UVs and levels frozen.

For every special weapon skin request, all agents and subagents must automatically read and apply [pryors-special-weapon-skins](.agents/skills/pryors-special-weapon-skins/SKILL.md) alongside the weapon skin workflow above, even if the skill is missing from the catalogue. This includes a skin explicitly described as special, a request like VX-9 ZINGUT or KA-47 GETAWAY, or a weapon finish with reactive materials, visible moving contents, a swinging charm or effects tied to shots, ammunition or reloads. Apply it from concept through preview, implementation, fixes and review, within the requested scope. Ordinary paint, camouflage and decals alone stay with the standard weapon skin workflow.

For surface changes on approved clothing and wearable accessories, use [pryors-wardrobe-skins](.agents/skills/pryors-wardrobe-skins/SKILL.md). For props and plain workshop finishes use [pryors-skins](.agents/skills/pryors-skins/SKILL.md). Change only the surface and preserve the mould, the UVs and the rig.

For a drawing over a whole car (skin, livery, wrap or decals), all agents and subagents read and apply [pryors-car-skins](.agents/skills/pryors-car-skins/SKILL.md). Plain colours and finishes are workshop paint, not skins.

To create, rebuild or repair cars and other bodied vehicles, including from a Tripo model, all agents and subagents read and apply [pryors-vehicles](.agents/skills/pryors-vehicles/SKILL.md) together with the concept process below.

To create, rebuild or lighten the 3D base of a weapon, including its UV, textures, levels and import, all agents and subagents read and apply [pryors-weapons](.agents/skills/pryors-weapons/SKILL.md). It follows the approved MK4-A.

To create, redesign or adjust modular clothing and wearable accessories on the Humanoits, use [pryors-wardrobe](.agents/skills/pryors-wardrobe/SKILL.md) autonomously.

To create, replace or put in the game any decoration piece, such as furniture, shop, bank or hospital equipment and street props, all agents and subagents read and apply [pryors-decor](.agents/skills/pryors-decor/SKILL.md). It follows the approved chest of drawers, with a Nano Banana image, and gives the gates the player opens.

To create, redesign or finish other ordinary elements of the map scenery, all agents and subagents use [blender-vtd-pbr](.agents/skills/blender-vtd-pbr/SKILL.md) by default, without Nano Banana. This includes facade modules, paving, fixed parts of buildings and finish studies on existing bases. Reuse or model in Blender and apply PBR materials with VibeTextureDesigner. Do not ask for a PNG to start. Adjust the detail to the camera distance, the function and the number of instances. Keep the rules for the city, the Basement, approval and validation in Unreal.

Classify by function. A decorative crate follows the decoration skill. A collectable kit, a weapon or a playable vehicle keeps its family's process even when it appears on the map. For a scenery piece with a Nano Banana concept requested or approved for that version, follow the concept process below.

For any other new or redesigned 3D asset, all agents and subagents, including Claude Code, must open and execute [pryors-3d-assets](.agents/skills/pryors-3d-assets/SKILL.md) even if the request only says «faz o kit de reparação». First search what exists, adapt a copy and make use of licensed materials, modules and libraries. Use the approved Nano Banana concept and produce a real version in Blender with UVs, PBR textures and details specific to the object. Without an image, prepare the reference and the prompt for the player. Keep the authorisations for art direction and previews. A one-off change or the integration of an already approved model does not require repeating the generation.

In the Nano Banana process, apply the three passes of skill 2.1, with an imperfection map of the PNG, regression comparison at normal scale, permanent references, control per component and autonomous correction before delivery. Require the finish level of the medic kit, bottle and syringe. Compare the details of the reference, up close and at game distance, fix faults and record evidence before declaring it ready.

In every process, only consider new 3D generation in Tripo after demonstrating a concrete limitation that persists after the attempt and correction in Blender. Presumed complexity or a request to use Tripo does not waive this assessment. Check requests in progress and keep the per-operation authorisation above.

## Git and deliveries

- Every agent writing a commit must include a short English subject, a blank line and an explanatory English body. In one to three sentences, describe what changed and why or how it affects the game or workflow. Check the message against the staged changes before committing. Repeating the subject or adding only co-author or sign-off trailers does not count. Keep trailers in a separate final paragraph. Discord uses the body as the card description.
- Always work on `main`. Make authorised commits directly on `main` and push them to `origin/main`. Do not create or publish parallel branches.
- All agents and subagents must work without stashes across the whole repository. Do not use `git stash` or operations that create stashes automatically. Use `--no-autostash` in the operations that support it. Preserve local changes in the working directory and, if necessary, keep a backup in `output/` before integrating changes.
- Before pushing, update the remote references and integrate into `main` the work published by colleagues in the meantime. Preserve local changes and confirm on the remote that `main` contains the delivered commits. Never force a write to `main`.

The current player conversation leads its request. In BitBuddies this is the leader's conversation. Consult relevant accessible conversations and area documentation to recover decisions, deliveries and dependencies. Confirm the current state before resuming work and give precedence to the user's most recent instructions.

- The orchestrator receives requests and answers questions, changes of priority and status requests during execution. Keep the conversation available, delegate independent work in the background and gather the results here. Avoid asking the user to carry messages between agents.
- For small tasks, work directly. For independent tasks, choose specialists by need, normally one and at most two at the same time. Define the goal, the files of each one, the tests and the delivery. The agents return results and risks to the orchestrator and do not delegate again.
- Confirm whether another run is already handling the request. An open terminal does not prove activity and an interrupted state may be out of date. Cross-check the last message, recent activity and files. Avoid resuming a session in duplicate.
- Assign each shared file to a single owner at a time. Coordinate builds, packaging and performance measurements. Preserve the games the user has open and the archive of old copies.
- The orchestrator checks the combined result, distinguishes what is in the root from what exists only in a copy, and updates the record when a relevant decision, delivery or pending item changes. Do not mark a feature as integrated just because it passed isolated tests.

## Automatic Bulk mode

Start every new code task in Source, Config or Tests in its own workspace with `python -B Tools/Integration.py open "task"`, following [Integration](Docs/Rules/Integration.md). Do not write it in the root. Work already open keeps its route.

For everything else, before editing the game, integrating, compiling or updating live, read and follow [Bulk](Docs/Rules/Bulk.md). Register `python Tools/Bulk.py edit "task"` before writing and renew every 30 minutes, with --root in the copy. Check status and ready. Only the coordinator compiles. Validate in Unreal before closing. Queries, documentation and isolated tests are exempt from registration.

## Test folder

- In all tests of the game, including those of subagents, keep the generated files in `output/` next to `Pryors.uproject`. Create one subfolder per run for temporary scripts, captures, videos, logs, reports and test previews.
- Resolve the path from the project root, even if the conversation starts in another folder. Pass that destination to the test and capture tools. Never use the dated folders in `Documentos\Codex` for these files.
- At the end, clean up only the temporary files of your own run. Preserve requested results and previews under review. Reusable regression tests stay in `Tests/`.
- After each successful push, automatically remove redundant outputs associated with the validated work confirmed on `origin/main`. No skill update or separate cleanup approval is required. Keep work in progress, pending previews, unique originals, needed backups, templates and active dependencies. Ask before deleting anything uncertain. Follow [retiring outputs](Docs/Rules/Studio.md#retiring-outputs). Never purge by age, size or folder name.

## Previews and art direction

Before any preview, art direction or sound, read [Previews and sound](Docs/Rules/Previews.md). In Codex, ask for and wait for explicit authorisation before creating or updating previews or defining or reviewing art direction. Astra 6.3 low is mandatory for these tasks, and Astra 6.3 for creating or reviewing sounds. If the model is not available, report the block. Previews only in desktop Chrome with full motion.

## Previews with actions

Follow the shared rule and the Workbench exception for Collection above, as described in [Previews with actions](Docs/Rules/Previews.md#previews-com-ações).

<a id="lançar-versão-alpha-tester"></a>
## Launching an alpha tester version

When the user asks for «Lançar versão alpha tester», or something equivalent, follow the steps in [Launching a version](Docs/Installer.md#lançar-uma-versão). Deliver the game to the testers through the installer, with the message on Discord.

- Always launch the Alpha Tester in **Development**. Even with `-SkipPackage`, require Unreal's confirmation in the package test and the SHA-256 match of the executable in the ZIP.
- Launch only on the user's explicit order, when there is a reason for the testers to update and the game is stable. A commit, a tweak or a test package is not a reason to launch. Each version forces everyone to download the whole game and to have the same number.
- Start from `main` synchronised with `origin/main` and without uncommitted changes in `Source/`, `Content/` or `Config/`. If there is work from another session, stop and say whose it is or which files they are. Do not commit, stash or undo it in order to launch.
- Prepare and test first, without publishing. If a test fails, do not launch: explain the failure and what is missing for it to be stable.
- Before publishing, show the version, the notes, the tests and the limits, with the Discord text, and ask for a single yes. That yes covers the version commit, the GitHub publication and the message.
- Never replace a published version. Fix it and launch the next number.
