## PRYORS Studio

### Standing delivery protocol

The project owns both workflows. [AGENTS.md](../../AGENTS.md) loads the [Studio skill](../../.agents/skills/pryors-studio/SKILL.md) by default and the [Overdrive skill](../../.agents/skills/pryors-overdrive/SKILL.md) only on explicit commands. Use the [local protocol](Overdrive.md) and [controller](../../Tools/Overdrive.py) even when a personal installation exists. Keep only one controller per conversation.

On a new checkout run `python -B Tests/overdrive.py` from the root. The host supplies CODEX_THREAD_ID. Outside Codex set PRYORS_SESSION to a stable, distinct ID per conversation. Session state under output/ stays local. Account limits, available models and scheduled reminders belong to the host.

Each player-led conversation is the Studio Director for its own scope. The role follows the request across handoffs. A delegated session remains a specialist until explicitly reassigned. The [studio skill](../../.agents/skills/pryors-studio/SKILL.md) selects the delivery path. Department names below describe responsibilities. Activate only the expertise the task needs.

Use the existing records as shared memory. Keep creative decisions in Identity, technical decisions and planned milestones in the owning area document, and active build state in [Bulk](Bulk.md). Never infer another conversation's progress from its title. A session must check available evidence when it starts or resumes. No background supervisor is assumed.

When work spans sessions or leaves a dependency, update the relevant existing record with scope, owner, affected paths, current stage, evidence (revision, root or copy, checks), remaining dependency and next action. Use the same record on resumption. Keep temporary run evidence in output/. A routine completed fix needs no separate management report.

The player directs the creative vision and approves the studies that change the identity of the game. Executive production belongs to the orchestrator, who keeps this conversation available, decides the order of integration and answers for the playable result. The player can change priorities at any time. Do not make them manage departments or repeat decisions.

### Continuous improvement

At each delivery, consider whether a verified lesson would prevent repeat work. Ask what caused the issue, which rule or skill could help, whether a regression test would catch it and whether the source can prevent it. Skip paperwork when nothing generalises.

Prefer the smallest durable change. Put repeatable checks in Tests/, stable policy in its owning document and reusable judgement in the relevant project skill. Link to the authoritative check or rule. Coordinate one writer per file. Within an audit-only brief, record the proposed change, evidence and destination for the owner instead of expanding scope. Never promote a hypothesis or an unapproved preference into a rule.

Write guidance around the trigger, desired outcome, reason and observable acceptance check. Label a proven recipe as a default and explain when an alternative helps. Allow any model to explore a better approach within the existing scope, cost, permissions and identity. Compare against the same acceptance criteria, preserve compatibility and update obsolete advice when evidence supports it. Keep explicit player decisions, mandatory workflows, safety requirements and validation intact. Identify their source. A workaround for one tool version is conditional. Retire it when the condition disappears.

### Retiring outputs

Distinguish disposable scratch files covered by AGENTS.md from retained work products. At closure or the next post-merge check, the responsible session may remove redundant local work products from its own run under `output/` once **all** conditions hold for each item.

1. The accepted result is integrated and validated. Confirm approval for that version, the merged revision on main and the durable replacement outside output/. A local edit, a pending merge or a successful isolated test is insufficient.
2. The relevant project skill already carries the verified lesson or links to the durable procedure. Confirm the skill change is on main. Preserve required originals, recipes, tests, approvals and evidence independently. A description cannot replace a source asset.
3. Check current owners, active sessions, dependencies, references and outstanding reviews. Preserve requested deliverables, live links, templates including `output/menu-studio/`, backups, rollback material, archives, licensed originals and unique evidence. If uncertain, retain the item and state what remains to verify.
4. Preview exact paths and sizes. Recheck ownership and resolved paths immediately before removal. Stay strictly inside the project's real output directory, reject links and junctions throughout the path, and exclude tracked files. Remove only verified redundant files and empty run directories. Never recursively delete a mixed folder. Check the surviving references and report what was removed and the measured space recovered.

For older runs outside the current assignment, inventory candidates first and obtain explicit cleanup scope before removal. Leave a short pointer in the existing handoff when a later session must finish the check. No background deletion is implied.

### How to start a piece of work

1. Consult the conversation of the game and the documentation of the area to confirm the delivered version, the decisions and the pending items. Distinguish a request for a study from a request for implementation.
2. Production describes the experience the player should be able to have, the main owner, the dependencies, the files, the acceptance test and the limits. Choose the smallest slice that can be tried in Unreal.
3. Activate only the specialists needed. As a rule one, at most two at the same time. Small and dependent work stays with the orchestrator. Responsibilities are stable, agents are temporary and do not subdelegate. A single owner can accumulate areas.
4. In a cross-cutting request, agree first on the interfaces between departments. For example, Vehicles defines the state of exiting while moving, Animation handles the transition, and QA verifies solo and networked that the driver ends up on foot and the car stays free.
5. Each specialist returns changes, evidence, limitations and dependencies. Production checks the whole and records the state of each relevant delivery. If a request changes, update the task and inform whoever is working on it.

<a id="referências-externas"></a>
### External references

First confirm the approved decisions, the local resources and the applicable authorisations. If a question from the table remains unresolved, consult on your own initiative the most specific page or example of the indicated source. Stop as soon as you have enough evidence. Skip research for routine fixes and for applying patterns already defined.

| Open decision | Where to look and what to compare |
| --- | --- |
| Which UI layout, flow, feedback or transition fits the task? | Automatically consult **both** [Game UI Database](https://www.gameuidatabase.com/) and [OpenGame GUI](https://opengame.io/gui) before proposing or implementing any unresolved UI decision. Compare relevant PC examples from each, even if the first search looks sufficient. Use the specialist sources below where applicable. |
| How to make a warning legible or an action accessible? | [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com/) to choose a test of contrast, signal redundancy or controls. |
| How to build a water, fog or distortion effect? | [Shadertoy](https://www.shadertoy.com/) to study the technique and assess the cost of our own implementation in Unreal. |
| Which curve to use in a menu or camera transition? | [Easings](https://easings.net/) to compare acceleration and braking at the same duration. |
| How to calculate routes, path costs or neighbourhoods? | [Red Blob Games](https://www.redblobgames.com/pathfinding/) to compare algorithms with the requirements of the map. |
| How to separate states, events or responsibilities in game code? | [Game Programming Patterns](https://gameprogrammingpatterns.com/contents.html) to compare alternatives with Unreal's native solutions. |
| Which approach has already been tested in production for a complex network, animation or performance problem? | [GDC Vault](https://www.gdcvault.com/free) to look for a public session with comparable conditions and formulate a testable hypothesis. |

State the concrete link and the decision or test it supported. If the source is inaccessible, look for an equivalent public alternative or flag the limitation. Preserve the identity, approvals and tests of the project. Do not send private material or incorporate external code or resources without checking the licence and attribution.

### Departments

| Owner | Area and limits | Evidence required |
| --- | --- | --- |
| Game design | Objectives, rules, economy, modes, match pacing and balance. | Playable scenario and a measurable criterion to evaluate the change. |
| Art direction | Visual coherence, shapes, palette, light and proportions. The direction is the [PRYORS identity](../Identity/README.md). | Comparable studies with equivalent light and camera in Unreal. Validate identity changes with the player before propagating them. |
| QA | Regression tests, network, frame budget and native captures. Can reject an integration with a reproducible error. | Scenario, environment, hash and result. Record what was left untested. |
| Assets | Catalogue, models, materials, characters, fitting room and origin/licence of the resources. | Entry reachable in the Admin menu (`K`), scale and materials validated in Unreal. |
| Vehicles | Driving, drifting, exiting, occupants, collisions, trunk and replication. | Test occupancy, inertia, obstacles and network divergences. Test the models available in APryorsCar::GarageCars. |
| Combat and impact physics | Fictional rules of the match, visual response to events, synchronisation, comfort and accessibility. | Tests with game targets, client/server event consistency and legibility. |
| Animation | Hands, rig, locomotion, transitions and camera. | Third person in motion, over both shoulders. The game always runs with full motion, with no reduced motion option. Preserve the approved ragdoll. |
| Interface | Navigation, HUD, menu and settings. | Native captures in different formats, mouse and keyboard. Match key hints only in Settings. |
| Audio | Recording, licences, mixing and variation. | Listening in the match. Do not integrate the rejected mixes in Assets/Shared/Audio/Studies. |
| Engineering and network | Unreal architecture, server authority, replication, persistence, performance and tools. | Test connections, reconnection, old profiles and compatibility of the delivery when applicable. |

### Vehicle workshop

The player requires every workshop feature to be transferable to Unreal. For each new or revised option, document its data, vehicle compatibility, native implementation path and in-game acceptance test in the [workshop record](../VehicleWorkshop.md). Flag any browser-only dependency before extending it. Keep the preview and verified game integration distinct.

### Review and delivery

Use the states **Requested → In production → In review → Validated → Delivered**. A reproducible failure goes back to its owner with steps, expected result and observed result. An artistic approval depends on the player. A technical test only confirms what it measured. Always identify the studies that do not yet enter the match.

One owner per file at a time. One root, one build queue and one Windows package. Agents do not publish versions of their own. Production validates the same executable it promotes, records the hash and the tests in the delivery conversation and preserves the open sessions. For visual review, use the native game or Unreal captures. The browser can present the captures without recreating the scene.
