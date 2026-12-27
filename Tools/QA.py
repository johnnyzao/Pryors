"""Plan with affected or regress. Execute with --run or run NAME. Inspect with history or review RUN_ID."""
import argparse
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from Context import AREAS, ROOT, areas, changes
from Doctor import binaries, version, module_status, PACKAGE
from RunTest import command
from QAPlaytest import EXPLORATIONS, SCENARIOS, dependencies, next_seed
import QAHistory
import QAReview


@dataclass(frozen=True)
class Check:
    script: str
    marker: str
    slots: int = 0


CHECKS = {
    "qa": Check("qa_tools.py", r"^OK$"),
    "qa_history": Check("qa_history.py", r"^OK$"),
    "qa_playtest": Check("qa_playtest.py", r"^OK$"),
    "languages": Check("languages.py", r"^PASS \d+ texts, 0 problems"),
    "agent_rules": Check("agent_rules.py", r"^\d+ bytes, \d+ local pages routed"),
    "run_archive": Check("run_archive.py", r"^OK$"),
    "rules": Check("check.ps1", r"C\+\+ rules OK"),
    "queues": Check("queues.py", "hook PASS"),
    "bulk": Check("Bulk.py", "Bulk checks passed"),
    "buildqueue": Check("BuildQueue.ps1", "Build queue checks passed"),
    "mcp": Check("Mcp.ps1", "PRYORS_TEST PASS MCP"),
    "guard": Check("QueueGuard.ps1", "PRYORS_TEST PASS queue guard"),
    "skin": Check("skin.py", "PRYORS_TEST PASS skin"),
    "amplitudes": Check("amplitudes.py", "PRYORS_TEST PASS amplitudes"),
    "gallery": Check("Gallery.ps1", "GALLERY_TEST PASS", 1),
    "explore_trade": Check("explore_trade.py", r"^PRYORS_TEST PASS explore_trade -?\d+$", 1),
}

for area, spec in SCENARIOS.items():
    CHECKS["explore_" + area] = Check("playtest.py " + area, rf"^PRYORS_TEST PASS explore_{area} -?\d+$", spec.slots)

if (ROOT / "Tests/cave_page.py").is_file():
    CHECKS["cave_page"] = Check("cave_page.py", r"^CAVE OK$")

LIGHT_CHECKS = frozenset(("languages", "agent_rules", "run_archive", "cave_page"))
for name, scenario in {
    "testzone": "Pass", "drift": "Drift", "coast": "Coast",
    "settings": "Settings", "shoulder": "ShoulderTest -Render -NoCapture",
    "locomotion": "LocomotionTest -Render -NoCapture", "duel": "Duel -Pair",
    "fleet": "FleetNet -Pair -Render -NoCapture", "network": "Balcony -Pair -LagMs 40",
}.items():
    CHECKS[name] = Check("Walkthrough.ps1 -Scenario " + scenario, "PRYORS_TEST PASS",
                         2 if "-Pair" in scenario else 1)


def affected(paths):
    selected = {}
    unknown = []
    for path in paths:
        path = path.replace("\\", "/").removeprefix("./")
        tags = areas(path)
        matches = {k for k, c in CHECKS.items() if path.lower() == "tests/" + c.script.split()[0].lower()}
        matches.update(name for name in EXPLORATIONS if path.lower() in {p.lower() for p in dependencies(name)})
        for tag in tags:
            matches.update(AREAS[tag][1].split())
        if not matches and not path.lower().endswith(".md"):
            matches.update(("rules", "testzone", "network"))
            unknown.append(path)
        if path.lower().startswith("source/"):
            matches.add("languages")
        for name in sorted(matches):
            selected.setdefault(name, []).append(path)
    return selected, unknown


def classify(code, log, check):
    log = log.replace("\r\n", "\n")
    if "PRYORS_TEST ERROR" in log:
        return "ERROR"
    if "PRYORS_TEST FAIL amplitudes (no frames)" in log:
        return "INCOMPLETE"
    if re.search(r"(?:PRYORS_TEST|GALLERY_TEST) FAIL|^FAIL \d+ texts|^FAILED \(", log, re.M):
        return "FAIL"
    if "PRYORS_TEST INCOMPLETE" in log:
        return "INCOMPLETE"
    if code:
        if "AssertionError" in log:
            return "FAIL"
        if re.search(r"Traceback |not recognized|FileNotFound|Missing |Timed out|Cannot find|CommandNotFound|exited before confirmation|could not be found", log):
            return "ERROR"
        return "FAIL" if code == 1 else "ERROR"
    if re.search(r"^PRYORS_TEST SKIP\b|^OK \(skipped=", log, re.M):
        return "SKIP"
    if not re.search(check.marker, log, re.M):
        return "INCOMPLETE"
    if check.slots == 2 and not all(re.search("^" + role + " PRYORS_TEST PASS", log, re.M)
                                    for role in ("host", "client")):
        return "INCOMPLETE"
    return "PASS"


def execute(name, folder, capture=None, offline=False, releases=(), package=False, seed=0):
    check = CHECKS[name]
    args = ("Tests/" + check.script).split()
    if name in EXPLORATIONS:
        args.extend(["--seed", str(seed)])
    if name in ("skin", "amplitudes"):
        if not capture or not all((capture / f).is_file() for f in ("skin.bin", "skin_topology.txt")):
            return dict(test=name, status="INCOMPLETE", reason="--capture needs skin.bin and skin_topology.txt")
        args.append(str(capture))
        if name == "skin":
            for interval in releases:
                args.extend(["--release", interval])
    if check.slots:
        if offline:
            return dict(test=name, status="SKIP", reason="--offline")
        if name in EXPLORATIONS and package:
            return dict(test=name, status="SKIP", reason=name + " requires Development editor")
        if package:
            args.extend(["-Executable", str(ROOT / PACKAGE)])
        else:
            state = module_status()
            if state != "available":
                return dict(test=name, status="ERROR", reason=state + " (check Doctor.py and Bulk.py status)")
        args = ["Tools/RunTest.py", "-n", str(check.slots), "--", *args]
    cmd = command(args)
    start = time.monotonic()
    path = folder / (name + ".log")
    row = dict(test=name, command=cmd, log=path.name)
    if name in EXPLORATIONS:
        row["seed"] = seed
    try:
        with path.open("wb") as stream:
            code = subprocess.call(cmd, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                   env={**os.environ, "PYTHONUTF8": "1", "PRYORS_QA_DIR": str(folder)})
        raw = path.read_bytes()
        log = raw.decode("utf-8", "replace")
        row["log_sha256"] = hashlib.sha256(raw).hexdigest()
        row.update(exit_code=code, status=classify(code, log, check))
        if name in EXPLORATIONS and row["status"] == "PASS":
            try:
                row["journey_sha256"] = QAReview.journey_evidence(folder, name, seed, log)
            except (OSError, ValueError) as error:
                row.update(status="INCOMPLETE", reason=str(error))
    except OSError as exc:
        row.update(status="ERROR", reason=str(exc))
    row["seconds"] = round(time.monotonic() - start, 3)
    return row


def save(folder, data):
    tmp = folder / "result.tmp"
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(folder / "result.json")


def execute_selected(names, folder, capture=None, offline=False, releases=(), package=False, seed=0):
    """Yield results in report order, parallelizing contiguous light checks."""
    ordered = sorted(names, key=lambda name: CHECKS[name].slots)
    index = 0
    while index < len(ordered):
        name = ordered[index]
        if name not in LIGHT_CHECKS:
            yield execute(name, folder, capture, offline, releases, package, seed)
            index += 1
            continue

        end = index + 1
        while end < len(ordered) and ordered[end] in LIGHT_CHECKS:
            end += 1
        group = ordered[index:end]
        if len(group) == 1:
            yield execute(name, folder, capture, offline, releases, package)
        else:
            # Each check writes a distinct log. Aggregate in the caller thread
            # so report updates stay incremental, ordered and race-free.
            with ThreadPoolExecutor(max_workers=min(3, len(group))) as pool:
                futures = [pool.submit(execute, check, folder, capture, offline, releases, package)
                           for check in group]
                for future in futures:
                    yield future.result()
        index = end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["affected", "run", "explore", "list", "history", "regress", "review"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--json", action="store_true", help="machine-readable history or evidence review")
    sequence = parser.add_mutually_exclusive_group()
    sequence.add_argument("--seed", type=int, help="exploration sequence, default 0")
    sequence.add_argument("--next", action="store_true", help="explore the first seed missing a confirmed result")
    parser.add_argument("--offline", action="store_true", help="skip Unreal, leaving the report incomplete")
    parser.add_argument("--package", action="store_true", help="use the packaged game instead of the editor")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--release", action="append", default=[], metavar="CASE:START:END")
    opt = parser.parse_args()
    if opt.next and opt.action != "explore":
        parser.error("--next requires explore")
    if opt.json and opt.action not in ("history", "review"):
        parser.error("--json is for history or review")
    if opt.run and opt.action not in ("affected", "regress"):
        parser.error("--run is for affected or regress")
    if opt.action == "review":
        if len(opt.names) != 1:
            parser.error("Provide one run ID from output/qa")
        try:
            result = QAReview.review(ROOT, opt.names[0], CHECKS, classify, package_hash)
        except (OSError, ValueError, RecursionError) as error:
            result = dict(status="INCOMPLETE", issues=[str(error)])
        if opt.json:
            print(json.dumps(result, indent=2))
        else:
            print("Evidence", result["status"], opt.names[0], *result.get("checks", []))
            for issue in result["issues"]:
                print(issue)
        return 0 if result["status"] == "PASS" else 3
    if opt.action == "history":
        summary = QAHistory.history(ROOT / "output/qa", CHECKS, opt.names)
        if opt.json:
            print(json.dumps(summary, indent=2))
        else:
            QAHistory.print_history(summary)
        return 0
    if opt.action == "list":
        for name, check in CHECKS.items():
            print(name, check.slots, check.script)
        return 0
    unknown = []
    if opt.action == "explore":
        selected = dict.fromkeys(("explore_" + area for area in opt.names or EXPLORATIONS.values()), [])
        if not set(selected).issubset(EXPLORATIONS):
            parser.error("Choose areas from " + ", ".join(EXPLORATIONS.values()))
        if opt.next:
            opt.seed = next_seed(selected, QAHistory.history(ROOT / "output/qa", CHECKS, selected)["tests"])
        print("Exploration seed", opt.seed or 0, flush=True)
    elif opt.action == "regress":
        if set(opt.names) - CHECKS.keys():
            parser.error("Choose current tests from QA.py list")
        summary = QAHistory.history(ROOT / "output/qa", CHECKS, opt.names)
        selected = {}
        for group in summary["tests"]:
            if not group["failure_streak"] or group["mode"] == "retired":
                continue
            name, mode = group["test"], group["mode"]
            if mode == "capture":
                print(name, "needs explicit run with --capture")
                continue
            if mode not in ("package" if opt.package else "editor", "local"):
                continue
            if name in EXPLORATIONS and group["seed"] != (opt.seed or 0):
                print(name, "requires --seed", group["seed"])
                continue
            issue = group["last_issue"]
            print(name, mode, issue["run"], issue["detail"])
            selected[name] = []
        if not selected:
            print("No matching regression candidates")
            return 3 if opt.run else 0
        if not opt.run:
            return 0
    elif opt.action == "affected":
        selected, unknown = affected(opt.names or changes(opt.base))
        for name, reasons in sorted(selected.items()):
            print(name, reasons[0], "+" + str(len(reasons)-1) if len(reasons) > 1 else "")
        if unknown:
            print("Manual review needed:", len(unknown), "unmapped paths, e.g.", unknown[0])
        if not selected:
            print("No matching tests")
        else:
            summary = QAHistory.history(ROOT / "output/qa", CHECKS, selected)
            for group in summary["tests"]:
                if group["failure_streak"]:
                    print("Previous failure:", group["test"], group["mode"], group["last_issue"]["run"])
        if not opt.run:
            return 0
    else:
        selected = dict.fromkeys(opt.names, [])
        if not selected or not set(selected).issubset(CHECKS):
            parser.error("Choose tests from QA.py list")
    exploring = selected.keys() & EXPLORATIONS.keys()
    if opt.package and exploring and opt.action in ("run", "explore"):
        parser.error("Exploration requires Development editor")
    if opt.seed is not None and not exploring:
        parser.error("--seed requires an exploration")
    folder = ROOT / "output/qa" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    print(folder, flush=True)
    packaged = opt.package and not opt.offline and any(CHECKS[n].slots for n in selected)
    if packaged and not (ROOT / PACKAGE).is_file():
        parser.error("Missing packaged executable")
    data = dict(status="INCOMPLETE", started_utc=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%f"),
                git=version(), binaries_utc=binaries(), selected=selected,
                invocation=[sys.executable, "-B", "Tools/QA.py", *sys.argv[1:]], cwd=str(Path.cwd()),
                inputs_sha256=QAReview.inputs(ROOT, selected, CHECKS), unmapped=unknown, results=[])
    if packaged:
        data["package_sha256"] = package_hash()
    elif not opt.offline and any(CHECKS[n].slots for n in selected):
        data["editor_module"] = QAReview.editor_module(ROOT)
    save(folder, data)
    for row in execute_selected(selected, folder, opt.capture.resolve() if opt.capture else None,
                                 opt.offline, opt.release, packaged, opt.seed or 0):
        if row["test"] in EXPLORATIONS:
            row["seed"] = opt.seed or 0
        if row["test"] == "explore_combat":
            row["protocol"] = "aimed"
        data["results"].append(row)
        save(folder, data)
        print(row["test"], row["status"], row.get("reason", ""), flush=True)
    states = {row["status"] for row in data["results"]}
    if data["inputs_sha256"] != QAReview.inputs(ROOT, selected, CHECKS):
        data["error"] = "Inputs changed during execution"
        states.add("INCOMPLETE")
    if "editor_module" in data and (not data["editor_module"] or data["editor_module"] != QAReview.editor_module(ROOT)):
        data["error"] = "Editor module changed or missing during execution"
        states.add("INCOMPLETE")
    if packaged and data["package_sha256"] != package_hash():
        data["error"] = "Package changed during execution"
        states.add("ERROR")
    if unknown or not states or "SKIP" in states:
        states.add("INCOMPLETE")
    data["status"] = next(s for s in ("ERROR", "FAIL", "INCOMPLETE", "PASS") if s in states)
    data["finished_utc"] = datetime.now(timezone.utc).isoformat()
    if data.get("error"):
        print(data["error"])
    save(folder, data)
    print(data["status"])
    return {"PASS": 0, "FAIL": 1, "ERROR": 2, "INCOMPLETE": 3}[data["status"]]


def package_hash():
    with (ROOT / PACKAGE).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    sys.exit(main())
