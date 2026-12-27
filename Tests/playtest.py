"""Run one registered exploration in an isolated Development process group."""
import argparse
import importlib
import json
import os
from pathlib import Path
import re
import sys
import uuid

from pryors_output import OUTPUT

sys.path.insert(0, str(OUTPUT.parent / "Tools"))
from QAPlaytest import SCENARIOS, require_steps


def play(area, seed, folder):
    name = "explore_" + area
    spec = SCENARIOS[area]
    trace = folder / "trace.jsonl"
    events = []

    def record(action, **data):
        event = dict(action=action, **data)
        events.append(event)
        with trace.open("a", encoding="utf-8") as stream:
            print(json.dumps(event, allow_nan=False), file=stream)

    record("start", area=area, seed=seed)
    try:
        importlib.import_module(name).run(seed, folder, record)
        log = folder / spec.log
        if not log.is_file() or not log.stat().st_size:
            raise TimeoutError("Missing engine evidence")
        try:
            require_steps(area, events)
        except ValueError as exc:
            raise TimeoutError(str(exc)) from exc
        if spec.slots == 2:
            text = log.read_text(encoding="utf-8-sig", errors="replace")
            for role in ("host", "client"):
                rows = re.findall(rf"^{role} PRYORS_TEST PASS\b.*", text, re.M)
                if len(rows) != 1:
                    raise TimeoutError(f"Missing or ambiguous {role} verdict")
                print(rows[0])
    except Exception as error:
        if isinstance(error, AssertionError):
            state, code = "FAIL", 1
        elif isinstance(error, TimeoutError):
            state, code = "INCOMPLETE", 3
        else:
            state, code = "ERROR", 2
        record(state.lower(), seed=seed, reason=str(error), exception=type(error).__name__)
        print("PRYORS_TEST", state, name, type(error).__name__, error)
        return code
    record("pass", area=area, seed=seed)
    print("PRYORS_TEST PASS", name, seed)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area", choices=SCENARIOS)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if not os.environ.get("PRYORS_IN_QUEUE"):
        parser.error(f"Use Tools/QA.py explore {args.area}")
    parent = Path(os.environ.get("PRYORS_QA_DIR", OUTPUT)).resolve()
    if not parent.is_relative_to(OUTPUT.resolve()):
        parser.error("Evidence must stay inside output/")
    folder = parent / f"explore-{args.area}-{uuid.uuid4().hex[:12]}"
    folder.mkdir(parents=True)
    print(folder, flush=True)
    return play(args.area, args.seed, folder)


if __name__ == "__main__":
    sys.exit(main())
