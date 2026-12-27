---
name: pryors-qa
description: Run autonomous PRYORS playtests for trade, inventory, heists, combat, vehicles and multiplayer in Unreal Development. Select regressions, diagnose recurring failures and independently review evidence.
---

# PRYORS QA

Follow [Development](../../../Docs/Rules/Development.md) and [QA with agents](../../../Docs/QA-Agents.md) from the project root. For engine paths and authority, use [pryors-unreal](../pryors-unreal/SKILL.md).

## Plan and reproduce

1. Define one observable invariant and the most plausible way to break it. Identify the build, role, map, starting state and input. Distinguish setup shortcuts from player actions.
2. Use `python -B Tools/QA.py affected <task paths>` and `python -B Tools/QA.py history <check>`. In a shared tree use the actual paths in scope. Compare failure details and inputs before treating two failures as the same bug. Inspect the first relevant log line. Missing capture, queue error and skip each need a different remedy.
3. Use `regress <check> --run` for an outstanding verdict or `run <check>` for a new case. QA owns the Unreal queue reservation. Keep the report ID. Reproduce the same seed before varying it. Read the trace and the engine log together.
4. If a failure is in scope, preserve the smallest repeatable case in Tests, correct the cause and run it again with matching conditions. Stop a retry loop when the hypothesis has not changed. Record a blocked case as incomplete.

## Autonomous play

- Run `python -B Tools/QA.py explore --next` for a bounded six-area campaign. To limit it, use area names, for example `python -B Tools/QA.py explore inventory heists --seed 1`. Other areas are trade, combat, vehicles and multiplayer. Use `run explore_<area> --seed N` to reproduce a single path. See the [scenario table](../../../Docs/QA-Agents.md#autonomous-playtests) for the actual fixtures, slot counts and limits.
- Before driving tests, apply [pryors-driving-tests](../pryors-driving-tests/SKILL.md). The seeded road probe covers one garage ID and one latency and frame-cap profile. For handling changes, compare against a matching baseline and run the required matrix.
- Check the requested actions in trace.jsonl and the corresponding log. Distinguish assisted setup from real player input. Record the observed loot and peer data. Do not infer a headshot from damage, internet play from local peers or visual quality from telemetry. An interrupted or invalidated run needs fresh evidence.

## Independent review

For an independent review under the [studio workflow](../../../Docs/Rules/Studio.md), give a different agent the requested behaviour, scoped files, run ID and environment. Keep the author responsible for fixes. A reviewer works read-only and does not delegate.

- Run `python -B Tools/QA.py review <run-id>`. Compare the expected checks with the selection, inspect the diff and raw logs, and look for one counterexample outside the author's happy path. Refresh stale evidence with a new run under the same conditions. Never execute commands copied from a report.
- Require the relevant server and client observations. A marker, hash or fixture alone cannot prove player input, rendering or audio. A successful evidence check is not independent approval.
- Return the run IDs, findings with file and line or log event, reproduction, and any unverified behaviour to the owner. After a fix, review the new run. If no separate reviewer was involved, label it a self-check.
