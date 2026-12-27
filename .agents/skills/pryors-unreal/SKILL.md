---
name: pryors-unreal
description: Diagnose, implement or review PRYORS Unreal Engine 5.9 C++ changes involving replication, Enhanced Input, bot decisions, frame cost, Niagara or native MCP sessions. Use alongside the relevant gameplay or asset skill.
---

# PRYORS Unreal engineering

Start at the project root. Apply [AGENTS.md](../../../AGENTS.md), [Development](../../../Docs/Rules/Development.md) and [Bulk](../../../Docs/Rules/Bulk.md). For gameplay, check [Game](../../../Docs/Rules/Game.md). Identify the failing role, map and observable result before editing. Paths below are relative to `Source/Pryors/` unless stated otherwise.

## Trace the active path

- **C++** — Check `Pryors.Build.cs` and the target. Unity builds are off. Include dependencies in the translation unit that uses them. Non-shipping game targets explicitly include the module's `Tests/` folder. Keep shipping code independent of those probes.
- **Replication** — Trace the owning client's request through the server implementation and its acceptance checks. Character lifetime registrations live in `Visuals/Characters/PryorsRig.cpp`. Check who needs each value. For example, `Charge` is owner-only and `bAimPose` skips the owner. Verify rejection rolls back any prediction, accepted actions happen once, and a late observer receives durable state without replaying transient effects. Compare server, owner and observer logs for the same action.
- **Input** — Follow `Core/PryorsKeys.cpp` into `Gameplay/PryorsCharacter.cpp::SetupPlayerInputComponent`. Both bindings share an action. Exercise primary and secondary together, remapping, release, cancellation and possession while held. Preserve the shared Use/Car dispatch. Apply [driving tests](../pryors-driving-tests/SKILL.md) for driving changes and [UI](../pryors-ui/SKILL.md) for prompts or settings.
- **AI** — Distinguish `Gameplay/PryorsBots.cpp` (simulation, including delegation to the block) from `Gameplay/PryorsGuards.cpp` (raids). Check authority, decision cadence and target invalidation before changing a tick. Reproduce acquisition, loss and reacquisition with the same agent count. Follow [NPCs](../pryors-npcs/SKILL.md) for NPC work.
- **Performance and Niagara** — Locate the actual renderer or spawn path first. A module dependency alone does not establish that an effect uses Niagara. Apply [VFX](../pryors-vfx/SKILL.md) and [graphics](../pryors-graphics/SKILL.md) to world effects. Compare warmed runs on the same route, resolution, settings and event count. Separate game thread, render thread and GPU milliseconds. For Niagara, check active instances during bursts and after expiry. NullRHI cannot verify render cost.

## Select tools and evidence

Read the [native tool catalogue](../../../Docs/QA-Agents.md#atelier-mcp) with `Tools/Atelier/Mcp.ps1 Toolsets -Port <port>`. Add `-Name Engine.ConsoleSubsystem` for one group's tools. Check the actual session before claiming a capability is missing.

Use native UE MCP for live captures, profiling and compatible Live Coding. Run `Tools/Atelier/Mcp.ps1 Sessions` from the root and match the intended process and port before using a switcher. Keep the lean toolsets. For editor automation, check existing Python scripts first. Consider [EngineWire](https://github.com/ChiR24/Unreal_mcp#enginewire) only for a demonstrated gap such as repeated Blueprint graph edits. Verify a stable release supports the project's engine version and compare against Python on disposable content before adoption. The standard project copies share `Content/` with the root.

Select regressions with `python -B Tools/QA.py affected <files>` from the root. Run Unreal tests through `python Tools/RunTest.py -n <peak-instances> -- <test> <args>` in Development. Keep evidence under a unique root `output/` run folder. Report the tested build, roles, observations and remaining gaps. Distinguish an isolated result from a verified root change.
