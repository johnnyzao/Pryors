"""Verify local QA evidence without running commands from reports."""
import hashlib
import json
import re
from pathlib import Path

from QAHistory import RUN_ID, read_run, log_path
from QAPlaytest import EXPLORATIONS, SCENARIOS, dependencies, require_steps


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs(root, selected, checks):
    """Track test entry points and explicitly mapped text files, not a whole checkout."""
    paths = {"Tools/QA.py", "Tools/QAHistory.py", "Tools/QAReview.py", "Tools/Context.py", "Tools/Doctor.py"}
    paths.add("Tools/QAPlaytest.py")
    for name in selected.keys() & EXPLORATIONS.keys():
        paths.update(dependencies(name))
    if "mcp" in selected:
        paths.add("Tools/Atelier/Mcp.ps1")
    if "guard" in selected:
        paths.update({"Tools/Invoke-PryorsEditor.ps1", "Tools/Confirm-PryorsEditor.ps1", "Tests/Queued.ps1"})
    for name, reasons in selected.items():
        if name not in checks or not isinstance(reasons, list):
            raise ValueError("Check missing from registry or invalid selection")
        paths.add("Tests/" + checks[name].script.split()[0])
        if checks[name].slots:
            paths.add("Tools/RunTest.py")
        for reason in reasons:
            if not isinstance(reason, str):
                raise ValueError("Expected project paths")
            path = Path(reason)
            if (path.parts and path.parts[0] in {"Tools", "Tests", "Source", "Config", "Docs", ".agents"}
                    and ".." not in path.parts and ":" not in reason
                    and path.suffix.lower() in {".cpp", ".h", ".inl", ".cs", ".py", ".ps1", ".ini", ".md"}):
                paths.add(path.as_posix())
    result = {}
    for name in sorted(paths):
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Input outside project")
        result[name] = digest(path) if path.is_file() else None
    return result


def editor_module(root):
    manifest = root / "Binaries/Win64/UnrealEditor.modules"
    try:
        name = json.loads(manifest.read_text(encoding="utf-8-sig"))["Modules"]["Pryors"]
        if re.fullmatch(r"UnrealEditor-Pryors(?:-[0-9]+)?\.dll", name, re.I):
            return dict(name=name, sha256=digest(manifest.parent / name), manifest=digest(manifest))
    except (OSError, KeyError, TypeError, ValueError):
        return None


def trade_evidence(folder, seed, log):
    """Require the actual seeded journey alongside the wrapper's success marker."""
    markers = re.findall(r"^PRYORS_TEST PASS explore_trade (-?\d+)\r?$", log, re.M)
    if markers != [str(seed)]:
        raise ValueError("Missing or mismatched trade seed")
    journeys = list(folder.glob("explore-trade-*"))
    if len(journeys) != 1 or journeys[0].resolve().parent != folder.resolve():
        raise ValueError("Expected one trade journey")
    trace, engine = (journeys[0] / name for name in ("trace.jsonl", "thief.log"))
    if any(p.resolve().parent != journeys[0].resolve() or not p.stat().st_size for p in (trace, engine)):
        raise ValueError("Invalid journey files")
    events = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    if (not events or not all(isinstance(e, dict) for e in events)
            or events[0].get("action") != "start" or events[0].get("seed") != seed
            or events[-1].get("action") != "pass" or events[-1].get("seed") != seed
            or events[-1].get("pouch") != 0
            or not all(any(e.get("action") == "observed" and e.get("refused") is refusal
                           for e in events) for refusal in (True, False))):
        raise ValueError("Incomplete trade trace")
    return dict(trace=digest(trace), engine=digest(engine))


def journey_evidence(folder, name, seed, log):
    if type(seed) is not int:
        raise ValueError(f"{name}: missing seed")
    if name == "explore_trade":
        return trade_evidence(folder, seed, log)
    area = EXPLORATIONS[name]
    spec = SCENARIOS[area]
    if re.findall(rf"^PRYORS_TEST PASS {name} (-?\d+)\r?$", log, re.M) != [str(seed)]:
        raise ValueError(f"{area}: missing or mismatched seed")
    dirs = list(folder.glob(f"explore-{area}-*"))
    if len(dirs) != 1 or dirs[0].resolve() != folder.resolve() / dirs[0].name:
        raise ValueError(f"{area}: expected a single journey")
    trace, engine = dirs[0] / "trace.jsonl", dirs[0] / spec.log
    for path in (trace, engine):
        if path.resolve() != dirs[0].resolve() / path.name or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"{area}: missing or invalid {path.name}")
    events = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    if (not events or not all(isinstance(e, dict) for e in events)
            or events[0] != dict(action="start", area=area, seed=seed)
            or events[-1] != dict(action="pass", area=area, seed=seed)
            or any(e.get("action") in ("fail", "incomplete", "error", "pass", "start") for e in events[1:-1])
            or not any(e.get("action") == "fixture" for e in events)):
        raise ValueError(f"{area}: incomplete trace")
    require_steps(area, events)
    text = engine.read_text(encoding="utf-8-sig", errors="replace")
    if re.search(r"PRYORS_TEST (FAIL|ERROR)|Fatal error:|Ensure condition failed", text):
        raise ValueError(f"{area}: engine reported a failure")
    if spec.slots == 2:
        for role in ("host", "client"):
            pattern = rf"^{role} PRYORS_TEST PASS\b[^\r\n]*"
            rows = re.findall(pattern, text, re.M)
            if len(rows) != 1 or rows != re.findall(pattern, log, re.M):
                raise ValueError(f"{area}: missing or mismatched {role} verdict")
    elif area == "combat":
        if not all(token in text for token in ("role=server DONE", "role=client life=1 back ", "PASS 4/4 shots land ")):
            raise ValueError("Missing respawn evidence")
    else:
        seqs = set(re.findall(r"HEIST seq=(\d+) ", text))
        if not seqs or any(str(e.get("seq")) not in seqs for e in events if e.get("action") == "check"):
            raise ValueError(f"{area}: missing inventory acknowledgements")
    return dict(trace=digest(trace), engine=digest(engine))


def review(root, run, checks, classify, package_hash):
    if not RUN_ID.fullmatch(run):
        raise ValueError("Expected a QA run ID")
    folder = root / "output/qa" / run
    data = read_run(folder)
    selected = data["selected"]
    issues = []
    if not selected or len(selected) != len(data["results"]):
        issues.append("Missing results")
    if data.get("unmapped") or data.get("error"):
        issues.append("Unmapped changes or execution error")
    if data["status"] != "PASS":
        issues.append("Overall status " + data["status"])
    current = inputs(root, selected, checks)
    previous = data.get("inputs_sha256")
    if not isinstance(previous, dict):
        issues.append("No input fingerprints")
    elif previous != current:
        issues.extend("Input changed: " + name for name in sorted(previous.keys() | current.keys())
                      if name not in previous or name not in current or previous[name] != current[name])
    if any(checks[name].slots for name in selected):
        if "package_sha256" in data:
            if data["package_sha256"] != package_hash():
                issues.append("Package changed")
        elif not data.get("editor_module") or data["editor_module"] != editor_module(root):
            issues.append("Editor module or manifest changed or missing")
    for row in data["results"]:
        name = row["test"]
        if type(row.get("exit_code")) is not int:
            issues.append(f"{name} has no exit code")
            continue
        try:
            raw = log_path(folder, row).read_bytes()
        except (ValueError, OSError):
            issues.append(f"{name} log unavailable")
            continue
        if hashlib.sha256(raw).hexdigest() != row.get("log_sha256"):
            issues.append(f"{name} log changed or has no fingerprint")
        log = raw.decode("utf-8", "replace")
        verdict = classify(row["exit_code"], log, checks[name])
        if name in EXPLORATIONS and verdict == "PASS":
            try:
                if journey_evidence(folder, name, row.get("seed"), log) != row.get("journey_sha256"):
                    issues.append(f"{name}: journey evidence changed")
            except (ValueError, OSError) as exc:
                issues.append(f"{name}: {exc}")
        if verdict != "PASS" or row["status"] != verdict:
            issues.append(f"{name} recorded {row['status']}, observed {verdict}")
    return dict(run=run, status="INCOMPLETE" if issues else "PASS", checks=list(selected), issues=issues)
