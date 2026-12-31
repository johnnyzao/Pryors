# Integration of new code tasks

**Every new code task starts here**, decided by the player on 31 December 2026. It covers
changes in Source, Config, Tests or Pryors.uproject. Work that was already open in the
root, in a reserved copy or live finishes on its current route. Do not migrate it.
Tasks that save assets, or that need unpublished work of another session, also keep the
[Bulk](Bulk.md) route. Nobody waits for another session's edit here, and an error only
returns to the task that caused it.

The local Python worker is independent of the conversation. It runs with the local
user's permissions. Only submit trusted project code and reviewed tests. No network
listener, startup task, commit, push or live update is installed.

## Agent workflow

Use Python 3.12+ on Windows from the project root. Use the same CODEX_THREAD_ID
or a unique PRYORS_SESSION outside Codex throughout the task.

1. Run `python -B Tools/Integration.py status`. Compare origin with `git rev-parse main`.
   The first workspace starts from committed local main. This is an unverified seed.
   Later work starts from the accepted source snapshot. It never imports unrelated
   working tree edits. If the task needs unpublished work, wait for that dependency.
2. Run `python -B Tools/Integration.py open "short task title"`. Use `--after ID`
   for each prerequisite, which must be accepted. Use `--solo` for changes to
   connections, authority, persistence, the build or an explicitly separate check.
   Build rules and project changes run alone automatically.
3. Edit only the returned directory under output/integration/work. Run independent
   checks there. These are private drafts without Content or engine objects.
   `python -B Tools/Integration.py impact ID` estimates affected translation units
   using existing compiler dependencies. Missing records and new includes require
   a real build even if the estimate is zero.
4. Write a UTF-8 test plan. An empty list `[]` asks for a compile check only. Use it when
   no test below fits, and run the tests of the area after the delivery. Never report a
   compile check as a test in the game. Put the plan outside the four input paths, e.g. in the workspace as
   plan.json. The following example is for the first entry test only.

```json
[{"script":"Tests/FirstEntry.ps1","instances":1,"args":[]}]
```

5. Run `python -B Tools/Integration.py submit ID PATH_TO_PLAN`. The inputs are
   frozen and the worker starts if necessary. Later edits cannot affect that submission.
   Use a reviewed PowerShell test with a ProjectRoot parameter that actually directs
   every editor to the candidate. The script must match the root runner so its
   relative Tools references work. Declare the maximum simultaneous instance count.
   Follow all other QA rules for the area. With root-only runners
   submit an empty plan.
6. Run `python -B Tools/Integration.py wait ID` once in the background. The observer
   times out after 1800 seconds without cancelling anything. Use `history ID` for
   timestamped transitions and the path to logs. A fix can be resubmitted by its owner.
   For conflicts open a new task and reconcile against its current base.
7. For an accepted task run `python -B Tools/Integration.py export ID`. The export
   has only that task's files and a manifest of SHA-256 values before and after.
   Null means absent. Verify the destination still matches every before value, check
   ownership and register the root edit through Bulk before applying any change.
   Resolve divergences explicitly. Perform normal grouped main verification,
   Unreal validation and live delivery. Acceptance here is local to the candidate.
8. When the change is committed to main, run `python -B Tools/Integration.py delivered ID`.
   The service then follows main for those files.

## Coordination and recovery

- One OS lock serializes workers. Work continues when a submitting client closes.
  The SQLite store contains compressed immutable files, plans, timestamps, rejection
  signatures and the last accepted manifest. Preserve output/integration and the
  copy reserved as `home`. Never purge the archive while a task depends on it.
- The service takes the first of the three copies that becomes free and keeps it. No
  fourth copy is created. The other two stay with Tools/Copies.py. `release` hands it back
  with the worker stopped.
- An idle service follows each new commit in main by itself. `waiting` in the status names
  accepted files that main changed in another way. Their owner delivers or reopens them.
- Up to 32 disjoint tasks share a candidate. Overlapping files serialize. A stale
  base on a touched path becomes a conflict. The worker backs up displaced files,
  registers Bulk, then uses Tools/Build.ps1 in Development. Use the complete
  target so the compiler sees the actual shared headers. The retired single-file
  pass produced false errors. Its cached records cannot reject a full build.
  Native tests go through Tools/RunTest.py. Identical plans share one result per build.
- A compiler diagnostic on changed inputs returns the implicated work for review.
  Ambiguous failures split the batch. A failed test excludes its task and the remaining
  group builds and tests again. A repeated rejected code snapshot is skipped.
  Infrastructure failures block the batch for inspection. No retry loop is started.
  With low memory or no free copy, tasks keep their place. A child exceeding
  one hour blocks its tasks and retains its copy until exit. No other process is killed.
- `stable` checks the pinned copy, source snapshot, Development DLL and shared Content
  metadata before printing the project path. The next candidate archives it and
  reuses the same copy. Content is a shared
  junction. Size and timestamp checks detect drift but do not preserve asset versions.
  Assets saved by other sessions during the tests do not reject the code. The evidence
  records `drift` and `stable` warns when Content changed after the tests.
  No candidate is available before the first successful build and tests.
  With the worker stopped, `archive` saves verified inputs, module manifest,
  binary and evidence in a checked ZIP. The archive is evidence, not a standalone
  game. It does not contain shared assets, Unreal or linker intermediates.
- `stop` drains the current batch. Confirm worker is null before maintenance.
  `refresh` updates committed main with the worker stopped and no queued jobs.
  It preserves accepted changes and rejects divergent edits. `start` resumes work.
  A stopped worker cannot renew a reservation beyond the normal copy expiry.
- After a crash check status, the child PID, build queue, processes and the candidate
  files. With the worker stopped, use `recover` only after confirming the old child
  and build are gone. It refuses to release a changed lease or registered build.
  Then start the worker and resubmit blocked work. Use `once` for one foreground pass.
- Regression commands are `python -B Tests/integration_queue.py`,
  `python -B Tests/queues.py` and `powershell -NoProfile -File Tests/BuildQueue.ps1`.
  These isolated checks use simulated engine results. A real pilot still needs a free
  copy, a native build, relevant tests and confirmation of the resulting DLL.

## Maintenance

Only pause admission on an explicit player request. The local
`output/integration/maintenance.json` contains an `until` UTC .NET tick count
as a decimal string. Use a finite deadline. It pauses new tests only. A build of a
copy reserved by integration waits or is refused. New tests sleep outside the queue and preserve arrival order. Active sessions
need no migration. Integration jobs on reserved copies can continue. Check the
live processes, owners and files before recovery and restore any borrowed inputs
and reservation before ending maintenance. Leave no unverified module launchable.
When the error cache refuses a normal build before registration, Bulk wakes an
eligible ready group with FIX. It never replaces an active build result.

## Pilot handoff, 31 December 2026

The integration tooling owner checked the worker against local main at c277b585.
All 11 isolated checks passed, including 14 accepted tasks out of 15, ten repeated
rejections without a second compiler call, a real PowerShell and RunTest subprocess
with a simulated engine, and an interrupted worker. The existing queue suites passed.
All three real copies were reserved. No native candidate, stable DLL, source rewrite
or live promotion was produced by this trial.

Later that day copy 2 was borrowed for a real Development build. A deliberate error in
one task stopped the build at action 156 of 326. The error was attributed to that task
alone, and the independent task then built the remaining 169 actions with success and
without starting again. The native smoke test never left the test queue, so no DLL was
verified in the game. The run also showed that assets saved by other sessions rejected
valid code. They are now only recorded. The inputs of copy 2 were restored and checked.

The first eligible new task should record its candidate path, module digest, test
logs, queue delay and native build duration here. No task has completed the route yet.
Check the impact reports before separating frequently included headers or test
modules. Those source changes need coordinated ownership and their own Unreal checks.
