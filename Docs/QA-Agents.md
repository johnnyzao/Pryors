# QA with agents

In the PRYORS root, use Python with `-B` and Windows PowerShell. These tools complement the [development](Rules/Development.md) rules. Use [pryors-qa](../.agents/skills/pryors-qa/SKILL.md) for reproduction and independent review and [pryors-unreal](../.agents/skills/pryors-unreal/SKILL.md) for engine investigation. Both skills are already in the project discovery folder. Keep the validations specific to the area and the release suite.

## Before editing

```powershell
python -B Tools/Doctor.py
python -B Tools/Context.py
python -B Tools/Context.py vehicles --json
python -B Tools/QA.py list
```

The diagnosis shows the local Git reference of origin/main, binary dates, Bulk records, queue requests, processes with an MCP port and the most recent QA report. A date does not guarantee that the executable is up to date. The process list does not confirm an MCP connection. The queue records may include abandoned requests. The diagnosis does not remove them. Use --json to consume the result.

The index queries the paths in Git and includes new local files. It accepts an area or part of the name. The suggested rules are a starting point. To add areas or tests, update AREAS in Tools/Context.py and CHECKS in Tools/QA.py.

## Selecting and running

```powershell
python -B Tools/QA.py affected
python -B Tools/QA.py affected Source/Pryors/Gameplay/Vehicles/PryorsCar.cpp
python -B Tools/QA.py affected --base HEAD~1 --run
python -B Tools/QA.py run qa guard mcp queues bulk buildqueue
python -B Tools/QA.py run testzone --package
python -B Tools/QA.py run skin amplitudes --capture output/my-capture
python -B Tools/QA.py run skin --capture output/my-capture --release reload:0.4:0.7
```

By default, affected only presents the plan. It compares the working tree with HEAD, including staged changes and new and deleted files. In concurrent sessions pass the relative paths of your task. For an unknown file with potential impact, the selection includes rules, TestZone and network and requires manual review. The matches use path names, without analysing C++ dependencies.

With --run, the Unreal scenarios go through Tools/RunTest.py. Walkthrough, Gallery and teams also use the queue when called directly. When there is an outer reservation, it has to cover the maximum number of simultaneous processes of the complete command. For the other Unreal scripts keep the explicit call through Tools/RunTest.py. --offline skips the Unreal scenarios and keeps the run incomplete if there are any.

Normal mode requires the manifest and the editor module. During a build the manifest may be missing. Use --package only to explicitly test the existing package. The report records the SHA-256 and checks it again at the end. The package result is only valid for that executable.

Skin and amplitudes need a capture of the case under analysis. In skin, a gap above 1.2 cm fails the test. For an intentional release specify the case and the interval in seconds with --release, repeatable. Collisions are still checked in that interval. The test only knows the objects recorded in the capture. Confirm the expected models and the mandatory combinations separately.

## History and regressions

```powershell
python -B Tools/QA.py history
python -B Tools/QA.py history qa languages --json
python -B Tools/QA.py regress
python -B Tools/QA.py regress languages --run
python -B Tools/QA.py affected Tools/QA.py Tools/QAHistory.py Tools/QAReview.py --run
```

History reads local result.json files in run start order. Report counts describe entire runs. Test counts group individual checks by name, mode and exploration seed. A later confirmed pass clears that group's failure streak. Skipped, interrupted, invalidated and inconclusive checks cannot clear a failure. Older reports without a completion stamp and with overall INCOMPLETE count as partial. Malformed reports are listed separately. A streak identifies a check worth investigating. Compare the log excerpts, build and setup before assuming a common cause.

Affected shows relevant past failures. Regress plans current checks whose last confirmed verdict was FAIL. It uses today's registry and only executes with --run. No matches with --run returns 3. Use --package explicitly for package cases and supply the matching --seed for a nonzero exploration seed. Retired checks and checks requiring external captures stay manual. Never replay a command from a historical log.

## Autonomous playtests

```powershell
python -B Tools/QA.py explore --next
python -B Tools/QA.py explore inventory heists --seed 1
python -B Tools/QA.py explore vehicles multiplayer --seed 0
python -B Tools/QA.py run explore_combat --seed 1
python -B Tools/QA.py regress explore_combat --seed 1 --run
python -B Tools/QA.py run qa_playtest
```

With no area names, explore runs all six once in order of increasing process count. The default seed is 0. Use --next to pick the first nonnegative seed missing a confirmed editor result for at least one requested area in local history. Both PASS and FAIL count as explored. All selected areas receive the same seed. Reproduce a failure with the recorded number before moving on. Server loot, scheduling and physical timing can vary. The seed controls choices made by the test.

| Area | Processes | Path and evidence |
|---|---:|---|
| trade | 1 | Buy tools and check overspending and the saved wallet in PortoGaia. |
| inventory | 1 | Choose drawers or a wardrobe at H1. Take one stack by click, close, reopen and take another. Check stock, quantities, starting ammunition and the owner's bag. |
| heists | 1 | Try the H1 safe without a lockpick, find one in the drawers, optionally take cash, unlock the safe, check the opening time and single tool consumption, then collect loot. |
| vehicles | 2 | Drive a TestZone car or motorcycle with a client. Compare predicted and replicated turn direction, acceleration, braking, stop and correction data using the driving skill's road parser. |
| multiplayer | 2 | Follow three case throws in TestZone, two moving catches and a contested pickup. Compare revisions and owners across peers. Confirm the drop on disconnect and the host's recovery. |
| combat | 3 | Use a TestZone dedicated server, attacker and target at 12 m. Require four damaging shots with shoulder aim settled before and after respawn, an elimination and a client camera gap of at most 10 cm against the local formula. |

These are bounded Development scenarios. QA reserves the queue for each through RunTest. To queue a whole campaign as a single job, reserve its peak before collecting build fingerprints, for example `python -B Tools/RunTest.py -n 3 -- Tools/QA.py explore --seed 1`. A build change during a run invalidates it. A package cannot run these probes. Offline skips leave the campaign incomplete.

The city tests use private profiles and assisted placement. Inventory and heists aim at real furniture and send interact and pointer inputs offscreen. The native TestZone fixtures stage the targets, death, case contest and track. Combat varies the second aim point and packet delay. A hit does not establish a headshot. Vehicle seeds rotate through GarageCars and nine frame-cap and delay combinations. Seeds 0, 1 and 2 start with IDs 7, 8 and 9. The driving input sequence is fixed. Multiplayer varies the frame cap and packet delay. The peers use loopback. These runs cannot assess public matchmaking, visual quality, sound or unscripted play.

Read each explore-* folder under the run alongside result.json. The trace.jsonl records fixtures, observations and checks. The accompanying log is thief.log in the city, road.log for driving, balcony.log for case transfers and respawn.log for combat. The last three preserve the native runner's output. A rule violation fails the check. Missing observations or an unfinished sequence leave it incomplete. Launch and infrastructure errors are reported separately. Use qa_playtest for offline regression tests of the planner and validators.

The combat probe uses RespawnNet.ps1 -Aimed. It tracks the next target between shots and holds aim on both lives. The original RespawnNet mixed hip-fire and aimed scenario remains available without the switch. History keeps those earlier runs under editor-mixed. Reproduce the original head-target probe with `python -B Tools/RunTest.py -n 3 -- Tests/RespawnNet.ps1 -Head`. Standing hip-fire spread can miss a small target at 12 m. The probe never disables spread or retries a missed shot. QA gives unattended editor launches up to 360 seconds to confirm the exact module. An unconfirmed test child is stopped before handing control back to the queue.

### Tide House details

```powershell
python -B Tools/QA.py run explore_trade --seed 1
python -B Tools/QA.py history explore_trade
```

This area probe runs one queued Development process in PortoGaia. The store requires the city listen server and is unavailable in the TestZone suite. The starting profile and counter position are fixtures in a private run directory. The test opens the store, navigates with key taps, attempts a purchase beyond the pouch balance, buys affordable tools to exactly zero and tries again. It checks acknowledgements, item quantities and the saved wallet after each attempt. The starting funds and order depend on the seed. Compare trace.jsonl with thief.log in the run's explore-trade directory. This checks local gameplay with NullRHI. It does not cover rendering, human play or a remote client.

## Independent review

Give the reviewer the task, scoped paths and the run ID printed by QA. Use `python -B Tools/QA.py review <run-id> --json` to recheck the evidence without launching the game. It compares test selection with results, exit codes, log markers and SHA-256 fingerprints of logs, test entry points and mapped project text files. Engine checks also track the manifest and its named Development DLL or the packaged executable. Each exploration requires the recorded seed, a completed trace and matching log fingerprints. Missing or stale evidence returns INCOMPLETE (3). Old reports remain available in history.

Review checks consistency against local files. It cannot certify who ran the tests, every dependency, capture contents or visual correctness. A different agent inspects the scoped diff and raw evidence, chooses an independent counterexample and returns findings to the author. After a fix use a fresh run ID. Keep the original result intact.

## Reading the result

In output/qa each run has its own folder. result.json contains the overall state, the revision, the selection reasons, the invocation and the individual results with command, duration and log. An interrupted run stays INCOMPLETE.

| State | Overall code | Meaning |
|---|---|---|
| PASS | 0 | All selected tests confirmed success |
| FAIL | 1 | At least one check failed |
| ERROR | 2 | Execution or infrastructure error |
| INCOMPLETE | 3 | Evidence, coverage or review was missing |
| SKIP | 3 | Individual test skipped |

ERROR prevails, then FAIL and finally INCOMPLETE. Walkthrough and Gallery keep the last 1000 records of each log if a failure occurs during the scenario. teams keeps the last 128 KiB per process. The reports stay local. Cleaning up one run does not delete evidence from another.

## Atelier MCP

```powershell
.\Tools\Atelier\Mcp.ps1 Sessions
.\Tools\Atelier\Mcp.ps1 Toolsets -Port 18592
.\Tools\Atelier\Mcp.ps1 Toolsets -Port 18592 -Name Engine.ConsoleSubsystem
.\Tools\Atelier\Mcp.ps1 Get -Port 18592 -Name Pryors.Jump
```

Choose the port listed for the window you want. Toolsets reads the native catalogue. With -Name it describes the tools exposed by that group. Discovery checks the process and port without changing console variables. The switchers require -Port and only write to a Live Development session of the project. For example, to activate the GASP variant in that window, use `./Tools/Atelier/Jump.ps1 GASP -Port 18592`. The switcher reads the value again after the change.
