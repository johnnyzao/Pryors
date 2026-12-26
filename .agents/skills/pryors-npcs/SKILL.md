---
name: pryors-npcs
description: Create, animate, upgrade and validate PRYORS (Pryors) NPCs — from static placeholders to living characters with compositional multi-object routines, prop contacts, player reactions, gaze and performance budgets. Use for any civilian, shopkeeper, lobby or world NPC, starting with Ada at the Pipas drive-in. Excludes player combat/locomotion (pryors-animation), character body sculpting (pryors-character), hair (pryors-hair) and isolated props (pryors-decor).
---

# PRYORS NPCs

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Turn static or new PRYORS NPCs into living world characters using **compositional body-region routines, real prop contacts and reactive player beats**, without sacrificing the project's anatomy, performance or determinism rules.

Apply the [project rules](../../../AGENTS.md), [Studio](../../../Docs/Rules/Studio.md), [Animation](../../../Docs/Rules/Animation.md), [Development](../../../Docs/Rules/Development.md) and [Interface](../../../Docs/Rules/Interface.md). Speak to the user in European Portuguese.

## Boundaries and companion skills

Do not duplicate work owned by specialist skills. Reuse them directly:

| Need | Skill or doc |
| --- | --- |
| Body mesh, face type, proportions | [pryors-character](../pryors-character/SKILL.md) |
| Hair and beards | [pryors-hair](../pryors-hair/SKILL.md) |
| Saved look, face/cut/scars | [pryors-customization](../pryors-customization/SKILL.md) |
| Modular clothing and fit | [pryors-wardrobe](../pryors-wardrobe/SKILL.md) |
| Anatomy limits, rig, IK, contacts, mocap catalogue | [pryors-animation](../pryors-animation/SKILL.md) and [Animation](../../../Docs/Rules/Animation.md) |
| Counter, furniture and world props | [pryors-decor](../pryors-decor/SKILL.md) or [pryors-3d-assets](../pryors-3d-assets/SKILL.md) |
| Foley and voice/reaction sounds | [pryors-sound](../pryors-sound/SKILL.md) |
| Visible prompts, notices and PT-PT strings | [Interface](../../../Docs/Rules/Interface.md) (`PryorsPortuguese.inl`) |

## Core architecture: compositional multi-object routines

Never run generative AI motion models in Unreal runtime. Instead, apply the **compositional region + contact** principle deterministically in the engine:

1. **Base posture layer** — grounded stance, counter lean, seated stool/chair pose or slow patrol loop.
2. **Upper-body / hand object layer** — independent prop actions anchored to real world contacts (wiping a counter, holding a mug or bottle, checking notes/phone, receiving or placing an item).
3. **Gaze and reaction layer** — smooth head/eye look-at when the player approaches, plus short interruptible reaction beats tied to world events (greeting, refusal, receiving an item, reacting to nearby chaos).

Rules for layering:
- Separate layers by body region so a hand interaction or head turn never breaks foot grounding or pushes the torso into furniture.
- Use smooth blends (no snapping) and return cleanly to the base routine when a reaction finishes or is interrupted.
- Keep contacts anchored to the **real prop/counter geometry** in the scene, not floating in air.

## Offline motion sources (in priority order)

1. **Local catalogue first:** Search existing GASP, Mannequin, Lyra and Quaternius UAL clips via `python -B .agents/skills/pryors-animation/scripts/catalog.py <action>`.
2. **Authored keyframes / Control Rig:** For constrained hero contacts (leaning on a specific counter height, taking shoes from the player, exact hand-to-prop grips), author or clean up in Blender / Control Rig and retarget to the shared PRYORS skeleton (`PryorsStreet` / `PryorsRig`).
3. **Optional offline synthetic multi-object mocap (e.g. COSMI — `ptrvilya/cosmi`, MIT):** Only as an **offline blocking source** for multi-object background/civilian routines (such as seated phone + drink, carrying props, counter tasks) once public weights and code are released. Never ship raw SMPL output: always retarget to the PRYORS skeleton, re-anchor prop contacts, fix foot sliding and pass full anatomy/collision validation. *(Status as of 26 December 2026: `ptrvilya/cosmi` is MIT-licensed but its code and checkpoints are not yet publicly released.)*

## Workflow for building or upgrading an NPC

1. **Audit current state.** Locate the NPC's spawn, mesh, look, animations, props and interaction hooks in `Source/Pryors/` and `Docs/`. Confirm whether the NPC is local-only (e.g. lobby yard) or replicated in multiplayer.
2. **Write the NPC brief (smallest testable slice).** Define:
   - Identity & anchor (where they stand/sit, exact world coordinates and nearby furniture bounds).
   - Routine states (idle base + 1–3 compositional object actions).
   - Reaction beats (approach gaze, interaction prompts, world-event triggers and interruption rules).
   - Exact files to touch and acceptance checks.
3. **Verify proportions and furniture clearance.** Check the real visible mesh (`PryorsStreet.cpp` / `PryorsBodyMesh`) against counters, chairs and held props before animating. Respect [Animation](../../../Docs/Rules/Animation.md) joint limits and the **1.2 cm** collision tolerance on the visible mesh.
4. **Implement and register Bulk.** Before editing game code or content, follow [Bulk](../../../Docs/Rules/Bulk.md) (`python Tools/Bulk.py edit "task"`). Keep all visible text in English with matching PT-PT entries in `Source/Pryors/Core/PryorsPortuguese.inl`.
5. **Respect NPC performance budgets:**
   - `VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered`
   - `SetCanEverAffectNavigation(false)` for stationary NPCs; `NoCollision` or minimal capsule only where gameplay requires it.
   - No per-frame heavy allocations or unnecessary tick work when the player is far away.
   - Validate LODs and frame-time impact when adding multiple NPCs.
6. **Validate in Unreal (Development).** Keep all run logs and captures in a dedicated subfolder under `output/`. Verify frame by frame from close-up (hands, face, prop contact, counter clearance) and gameplay distance. Run `python Tests/languages.py` and the relevant area tests. If the NPC is replicated, verify with two clients in TestZone.

## First pilot NPC: Ada (Pipas drive-in)

Ada is the first test case for this skill and will establish the reusable pattern for future PRYORS NPCs.

- **Identity:** Raven's sister, behind the snack bar counter at the Pipas drive-in ([Pipas.md](../../../Docs/Pipas.md)).
- **Current code baseline:**
  - Spawn & appearance: `MatineYard::Seller` in `Source/Pryors/Visuals/PryorsMatine.cpp` — currently a `UPryorsBodyMesh` using `PryorsStreet::Driver` (`Face=2`, `Cut=2`, `HideHeart=1`, `HideScar=1`), `NoCollision`, `OnlyTickPoseWhenRendered`, looping `/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle`.
  - Interaction hooks: `FPryorsYardGames` in `Source/Pryors/Visuals/PryorsYardGames.cpp`:
    - `Shop` — `"Talk to Ada"` (`"Ada / The counter is still closed."`) or `"Give Ada her shoes"` (`"Ada / Evie, those are mine!"`).
    - `Popcorn` — at `Loads == 4`, `"Ada / Enough. Enough!"`.
- **Pilot goals for Ada:**
  1. Replace the static `MM_Idle` loop with a grounded counter-aware routine (base stance/lean + compositional upper-body/prop action behind the snack bar).
  2. Add smooth player look-at / awareness when the player approaches the counter.
  3. Trigger visible reaction beats for her existing yard interactions (closed counter, receiving her shoes, popcorn overflow) without clipping through the counter or props.
  4. Validate in Development with `Tests/languages.py`, `Tests/matine.py`, `Pryors.TestYardGames` and native close-up/medium captures under `output/`.

## Before saying an NPC is done

- Anatomy limits and **1.2 cm** visible-mesh collision tolerance checked across base routine, prop contacts and every reaction transition.
- No floating props, no counter/chair clipping, no snapped blends.
- Performance settings (`OnlyTickPoseWhenRendered`, collision/navigation) confirmed.
- All new visible strings translated in `PryorsPortuguese.inl` and `python Tests/languages.py` passed.
- Native Unreal captures inspected and any untested areas (distance LODs, multiplayer, frame-time delta) explicitly reported.
