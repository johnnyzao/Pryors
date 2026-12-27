---
name: pryors-animation
description: Prepare, create, fix, integrate and validate PRYORS animations. Use for poses, locomotion, mocap, gestures, equipment, grips, contacts, IK, transitions, studies and movement tests of characters and animated objects.
---

# PRYORS animation

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Start from the requested action. Only look for, imitate or adapt another animation as a model if the player indicates it, and only in the aspect requested. Without an indication, go ahead without asking for a reference. When fixing an action, observe the action itself and preserve everything outside the request.

Read [AGENTS.md](../../../AGENTS.md) and the applicable rules, including [Animation](../../../Docs/Rules/Animation.md) and [Assets](../../../Docs/Rules/Assets.md). Keep the technical mocap process, the layer composition, the weapon transition and the required regression controls. None of these determines the choreography of the new gesture. Respect the limits of study, preview, art direction and integration.

## Prepare

Before animating, run from the root `python -B .agents/skills/pryors-animation/scripts/preflight.py`. Add `--unreal` to prepare tests in the engine and `--require caminho` for each necessary resource identified. The script checks files, without opening the game. Resolve relevant gaps before the dependent stage.

Fill in the [preparation sheet](references/preparation.md) in the work plan. For a localised fix it is enough to identify the defect, the phase, the layer responsible and the test that detects it. In an audit, apply the same criteria to what exists without modifying the action.

## Build and fix

For moving targets or changes of possession, plan [drivers and solver choice](references/moving-targets.md). For insertion, withdrawal or constrained travel, define the [local path](references/interaction-paths.md). For either case or runtime IK, apply [trace validation](references/ik-validation.md) alongside the existing checks below.

1. Mark the game events and the contact instants. First try the most constrained pose with the real proportions. If it is impossible, change the support, the reach or the trajectory before polishing.
2. For hands, floor, objects and pairs of characters apply [Contacts and IK](references/contacts-ik.md). For anything held, thrown, caught or turned in the hand, also follow [Hands and held objects](references/handcraft.md). For simultaneous movement, retargeting or unexpected rotations use [Layers](references/locomotion-layers.md). If the action occupies the hands with a weapon equipped, follow [Weapon transitions](references/weapon-transitions.md).
3. Connect the phases. Watch the movement at game speed and then go through the frames, including the blends. Locate the first divergence, fix the source and repeat the complete sequence and the affected cases.
4. Follow the [validation](references/validation.md). Distinguish preparation, study, integration in the root, verification in Unreal and the player's approval. Deliver the observed result, the evidence and the gaps.
