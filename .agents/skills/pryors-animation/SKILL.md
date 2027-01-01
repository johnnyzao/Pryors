---
name: pryors-animation
description: Prepare, create, fix, integrate and validate PRYORS animations. Use for poses, locomotion, mocap, gestures, equipment, grips, contacts, IK, transitions, studies and movement tests of characters and animated objects.
---

# PRYORS animation

Read [PRYORS identity](../../../Docs/Identity/README.md) first. It decides the look, the words and the sound. This skill only says how to make it.

Start from the requested action. Only look for, imitate or adapt another animation as a model if the player indicates it, and only in the aspect requested. Without an indication, go ahead without asking for a reference. When fixing an action, observe the action itself and preserve everything outside the request.

Read [AGENTS.md](../../../AGENTS.md) and the applicable rules, including [Animation](../../../Docs/Rules/Animation.md) and [Assets](../../../Docs/Rules/Assets.md). Keep the technical mocap process, the layer composition, the weapon transition and the required regression controls. None of these determines the choreography of the new gesture. Respect the limits of study, preview, art direction and integration.

## Prepare

For motion availability or an authorised source search, use the [offline catalogue](references/catalog.md) from the project root. Run `python -B .agents/skills/pryors-animation/scripts/catalog.py jump` with the requested action. Report local candidates separately from reference paths. Preserve GASP priority for full-body work and the existing Lyra/Mixamo fallback. Use Quaternius UAL Standard as a supplementary source for missing interactions or gestures when indicated by the player. A search result never grants approval to model a gesture on a clip.

Check the current visible bodies and driving rig separately in PryorsStreet.cpp and PryorsRig.cpp before retargeting. Verify the loaded meshes and proportions for the requested build. Never infer the target from an old export name or a catalogue entry.

Before animating, run from the root `python -B .agents/skills/pryors-animation/scripts/preflight.py`. Add `--unreal` to prepare tests in the engine and `--require caminho` for each necessary resource identified. The script checks files, without opening the game. Resolve relevant gaps before the dependent stage.

Fill in the [preparation sheet](references/preparation.md) in the work plan. For a localised fix it is enough to identify the defect, the phase, the layer responsible and the test that detects it. In an audit, apply the same criteria to what exists without modifying the action.

## Build and fix

For moving targets or changes of possession, plan [drivers and solver choice](references/moving-targets.md). For insertion, withdrawal or constrained travel, define the [local path](references/interaction-paths.md). For either case or runtime IK, apply [trace validation](references/ik-validation.md) alongside the existing checks below.

Build and judge every new body or arm gesture as bones first. This is the approved method of the loot gesture. [Skeleton first](references/skeleton-first.md) has the tool and the details. The rules that always apply:

- **Draw the skeleton** (left limbs amber, right limbs blue, trunk bone) in place of the skin or beside it. Clothes and muscles hide a wrong shoulder or a chest that never turns.
- **From the trunk outwards:** feet and hips, spine, chest, collarbone, upper arm, elbow, forearm, wrist, fingers. A hand in the right place does not make a right pose. The hips, the chest and the shoulder work for it, slightly ahead of it.
- **Look from the side, the back, the front and the top** before accepting a pose. One good view proves nothing.
- **Freeze the bones** once approved. Work on the hands must leave every joint from the pelvis to the wrist where it was.
- **Hands last, in this order:** forearm twist, wrist, fingers. Compute where the palm points, never guess it from an axis. Crooked fingers are nearly always a wrong twist or a wrong palm, not wrong fingers.
- **Fingers** fold round their own local -Z on both hands. Reaching, they are almost straight and slightly apart, with a small negative bend, because the rest pose is already curled. They close little finger first and open in the opposite order. In close-up hand checks, overlay `fingerMarkers` (red dorsal/palmar midline dots + blue joint landmarks) beside clean skin to spot finger twist and surface penetration at a glance.
- **Then the skin, the clothes and the equipment**, with contacts and joint limits on every body. Before showing any picture of a two-handed edge grip, pass the [solid contact check](references/contacts-ik.md#edge-grips) on every frame.
- **In the game** record the turn of each bone since its rest pose and blend in the space of the parent, so no bone changes length. Compare the result with the approved pose.

1. Mark the game events and the contact instants. First try the most constrained pose with the real proportions. If it is impossible, change the support, the reach or the trajectory before polishing.
2. For hands, floor, objects and pairs of characters apply [Contacts and IK](references/contacts-ik.md). For anything held, thrown, caught or turned in the hand, also follow [Hands and held objects](references/handcraft.md). For simultaneous movement, retargeting or unexpected rotations use [Layers](references/locomotion-layers.md). If the action occupies the hands with a weapon equipped, follow [Weapon transitions](references/weapon-transitions.md).
3. Connect the phases. Watch the movement at game speed and then go through the frames, including the blends. Locate the first divergence, fix the source and repeat the complete sequence and the affected cases.
4. Follow the [validation](references/validation.md). Distinguish preparation, study, integration in the root, verification in Unreal and the player's approval. Deliver the observed result, the evidence and the gaps.
