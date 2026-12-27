"""Summarise local QA evidence. Archived commands are data, never instructions."""
from collections import Counter
import json
import re


RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}")
STATES = ("PASS", "FAIL", "ERROR", "INCOMPLETE", "SKIP")
CAPTURE = ("skin", "amplitudes")


def read_run(folder):
    path = folder / "result.json"
    if not RUN_ID.fullmatch(folder.name) or path.resolve().parent != folder.parent.resolve() / folder.name:
        raise ValueError("Invalid run path")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(data, dict) or data.get("status") not in STATES[:-1]
            or not isinstance(data.get("results"), list) or not isinstance(data.get("selected"), dict)):
        raise ValueError("Invalid report")
    seen = set()
    for row in data["results"]:
        if (not isinstance(row, dict) or row.get("status") not in STATES
                or not isinstance(row.get("test"), str) or not re.fullmatch(r"[a-z0-9_]+", row["test"])
                or row["test"] in seen or row["test"] not in data["selected"]
                or type(row.get("seed", 0)) is not int):
            raise ValueError("Invalid test result")
        seen.add(row["test"])
    return data


def log_path(folder, row):
    path = folder / (row["test"] + ".log")
    if row.get("log") != path.name or path.resolve().parent != folder.resolve():
        raise ValueError("Invalid or missing log path")
    return path


def clue(folder, row):
    """Keep a short diagnostic, even for an old report with a missing log."""
    if row.get("reason"):
        return str(row["reason"])[:200]
    try:
        with log_path(folder, row).open("rb") as stream:
            stream.seek(max(0, stream.seek(0, 2) - 131072))
            lines = stream.read().decode("utf-8", "replace").splitlines()
    except (ValueError, OSError):
        return "Log unavailable"
    for pattern in (r"(?:PRYORS|GALLERY)_TEST (?:FAIL|ERROR)|^FAIL: |^AssertionError:|^FAIL \d+ texts",
                    r"Fatal error:|Error: |Exception: |Timed out|FullyQualifiedErrorId"):
        for line in lines:
            if re.search(pattern, line):
                return line.strip()[:200]
    return lines[-1][:200] if lines else "Empty log"


def history(root, checks, names=()):
    runs, groups, invalid = Counter(), {}, []
    reports = []
    for folder in root.glob("*"):
        if not (folder / "result.json").is_file():
            continue
        try:
            data = read_run(folder)
        except (OSError, ValueError, RecursionError):
            invalid.append(folder.name)
            continue
        if names and not set(names).intersection(data["selected"]):
            continue
        stamp = data.get("started_utc", folder.name.split("-")[0].rstrip("Z"))
        reports.append((str(stamp), folder, data))
    for _, folder, data in sorted(reports):
        runs[data["status"]] += 1
        partial = (bool(data.get("error")) or len(data["selected"]) != len(data["results"])
                   or data["status"] == "INCOMPLETE" and not data.get("finished_utc"))
        for row in data["results"]:
            name, state = row["test"], row["status"]
            if names and name not in names:
                continue
            mode = "retired" if name not in checks else "local"
            if name in checks and checks[name].slots:
                mode = "package" if "package_sha256" in data else "editor"
                if name == "explore_combat" and row.get("protocol") != "aimed":
                    # Original respawn runs fired from the hip in the first life.
                    # A later aimed pass cannot close that distinct regression.
                    mode = "editor-mixed"
            if name in CAPTURE:
                mode = "capture"
            seed = row.get("seed")
            group = groups.setdefault((name, mode, seed), dict(test=name, mode=mode, seed=seed,
                                      counts=Counter(), last_confirmed=None, failure_streak=0))
            if partial and state in ("PASS", "FAIL"):
                state = "INCOMPLETE"
            group["counts"][state] += 1
            group.update(latest=state, run=folder.name)
            if state == "FAIL" or (state == "ERROR" and not group["failure_streak"]):
                group["last_issue"] = dict(run=folder.name, status=state, detail=clue(folder, row))
            if state in ("PASS", "FAIL"):
                group["last_confirmed"] = state
                group["failure_streak"] = group["failure_streak"] + 1 if state == "FAIL" else 0
    tests = sorted(groups.values(), key=lambda g: (-g["failure_streak"], g["test"], g["mode"]))
    return dict(reports=runs, invalid=invalid, tests=tests)


def print_history(summary):
    print(sum(summary["reports"].values()), "reports", dict(summary["reports"]))
    for name in summary["invalid"]:
        print("Ignored invalid report", name)
    for g in summary["tests"]:
        seed = "" if g["seed"] is None else f" seed={g['seed']}"
        print(f"{g['test']} ({g['mode']}{seed}) latest={g['latest']} "
              f"last verdict={g['last_confirmed'] or '-'} consecutive failures={g['failure_streak']}",
              dict(g["counts"]))
        if g["failure_streak"] or g["latest"] == "ERROR":
            issue = g["last_issue"]
            print("  ", issue["run"], issue["detail"])
