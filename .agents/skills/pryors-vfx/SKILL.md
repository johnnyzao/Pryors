---
name: pryors-vfx
description: Create, refine, integrate or test in-world PRYORS visual effects in Unreal Engine, following the approved Natural bullet-impact workflow. Use for particles, sparks, debris, smoke, fire, trails, surface marks and environmental or interaction effects. Leave HUD motion, sound-only work and gameplay tuning to their own workflows.
---

# PRYORS VFX

Read the root [AGENTS.md](../../../AGENTS.md), [identity](../../../Docs/Identity/README.md) in full and the applicable rules before judging player-facing work. Apply [pryors-graphics](../pryors-graphics/SKILL.md) for reuse, cost and engine validation. Follow the area's animation, material, vehicle, UI and sound rules when those areas are affected. Check concurrent work before editing shared files.

Natural sets the quality bar for material response, timing and cleanup. Its approval covers bullet impacts. Drift has its own approved Natural implementation. Check the identity page for decisions on the requested family. Character wounds have a separate event and owner. Keep them out of surface effects unless explicitly assigned.

## Trace the action

1. Find the actual producer and consumer in Source. Search for event names, material aliases, existing emitters, cleanup and tests. Inspect the current content on disk. Start with [the Natural implementation](references/natural.md) for impacts or [the family guide](references/families.md) for another effect.
2. Write down what causes one emission, where it begins, what it touches, who sees it, what remains, and what stops it. Identify a negative control such as a miss, a stopped tool or a concealed source. Resolve ambiguous timing against gameplay before adding motion.
3. Preserve server decisions, damage, trajectories, visibility rules, camera, crosshair, sound and saved identifiers. Trace both the local and remote paths. Where prediction or replay exists, make sure one action produces one visible response per viewer.

## Develop the effect

- If the look is open, follow [Studio](../../../Docs/Rules/Studio.md) and [Previews](../../../Docs/Rules/Previews.md). Apply current authorisation, model and template requirements. For a requested comparison use a separate copy of the approved base, keep the reference intact, and synchronise action, seed, camera, contact and clock. Compare normal speed first, then isolate the layers. Label browser studies provisional. Obtain the player's choice before integrating a new direction.
- For an approved effect, reproduce the distinguishing behaviour in Unreal. Use world centimetres and seconds. Establish the initial silhouette, direction and physical source first. Add only layers that explain the event. Give each layer its own start, size, velocity, fading and end condition. Movement, fracture, settling or cooling should explain the change of shape.
- Select the renderer by lifetime and scale. Reuse an existing effect or material where possible. Consider a bounded mesh batch for frequent lightweight particles, attached geometry for moving marks, or an existing Niagara system if its controls and cost fit. Verify cook references and target rendering support. Avoid introducing a plugin just to match a study.
- Keep gameplay randomness independent. For comparisons use a stable seed. For repeated events vary the pattern while preserving the material signature. Stop emission on cancellation and let world-space residue finish naturally. Clear on reset and world teardown. Bound active work and test pool reuse under bursts.

## Verify and deliver

Follow [Bulk](../../../Docs/Rules/Bulk.md) and [Development](../../../Docs/Rules/Development.md) before changes or tests. Use Development, the shared build and test queues, and one output folder per run. Keep open games intact. Only update live for an authorised game change.

- Use the [validation guide](references/validation.md). For Natural bullet regressions it includes a runnable probe, offline evidence checks and a two-player test. For a different family use its own trigger and assertions.
- Check normal third-person distance, occlusion, rapid repetition, cancellation and cleanup. Include day and dark conditions where relevant. Check the owner and an observer for replicated actions. Compare frame cost to the same scene without the effect when making performance claims.
- Report what is in the root, what ran in Unreal, what the player can try, and any missing evidence. Distinguish an injected test event from a real action. Record approved decisions in the identity page under the project's delivery rules. Keep temporary experiments in output.
