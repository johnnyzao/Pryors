"""Reconcile per-pair reload results from the three Development peers."""
import argparse
from pathlib import Path
import re


def verify(lines, mode, pairs=28):
    results = {}
    roles = {"server", "attacker", "victim"}
    for line in lines:
        message = re.search(r"\bSWAP_NET (PASS|balance|full|retained|second_r) (.*)", line)
        if not message:
            continue
        kind, data = message.groups()
        fields = dict(re.findall(r"(\w+)=(-?\w+)", data))
        role = fields["role"]
        case = int(fields.get("case", -1))
        key = (case, role, kind)
        if role not in roles or key in results or (kind != "PASS" and case not in range(pairs)):
            raise ValueError(f"Unexpected or duplicate result {key}")
        results[key] = {k: int(v) for k, v in fields.items() if re.fullmatch(r"-?\d+", v)}
    for role in roles:
        if results.get((-1, role, "PASS"), {}).get("pairs") != pairs:
            raise ValueError(f"Incomplete run for {role}")
    for case in range(pairs):
        def row(role, kind):
            entry = results.get((case, role, kind))
            if not entry:
                raise ValueError(f"Missing {kind} for {role} in pair {case}")
            return entry

        def private_counts(owner, observer):
            return owner["stock"] == owner["left"] == observer["stock"] == observer["left"] == -1

        if mode in ("partial", "partial-manual"):
            server, owner, observer = [row(role, "retained") for role in ("server", "attacker", "victim")]
            if not (server["before"] == server["after"] == owner["before"] == owner["after"] > 0
                    and server["stock"] == server["left"] >= 0 and observer["after"] == -1
                    and private_counts(owner, observer)):
                raise ValueError(f"Partial magazine disagreement in pair {case}")
            if mode == "partial-manual":
                retained = server
                server, owner, observer = [row(role, "second_r") for role in ("server", "attacker", "victim")]
                if not (server["before"] == owner["before"] == retained["after"]
                        and server["stock"] == retained["left"] and server["left"] >= 0
                        and server["after"] == owner["after"] and observer["after"] == -1
                        and server["after"] - server["before"] == server["stock"] - server["left"] > 0
                        and private_counts(owner, observer)):
                    raise ValueError(f"Manual reload disagreement in pair {case}")
            continue
        server, owner = row("server", "balance"), row("attacker", "balance")
        if server != owner or server["before"] - server["after"] != 2 or server["shots"] != 2:
            raise ValueError(f"Shot balance disagreement in pair {case}")
        if mode == "full":
            server, owner, observer = [row(role, "full") for role in ("server", "attacker", "victim")]
            if not (server["loaded"] == owner["loaded"] == server["stock"] - server["left"] > 0
                    and server["left"] >= 0 and observer["loaded"] == -1 and private_counts(owner, observer)):
                raise ValueError(f"Reload disagreement in pair {case}")


def self_test():
    passes = [f"SWAP_NET PASS role={role} pairs=1" for role in ("server", "attacker", "victim")]
    balance = [f"SWAP_NET balance case=0 role={role} before=49 after=47 shots=2" for role in ("server", "attacker")]
    full = ["SWAP_NET full case=0 role=server loaded=30 stock=40 left=10",
            "SWAP_NET full case=0 role=attacker loaded=30 stock=-1 left=-1",
            "SWAP_NET full case=0 role=victim loaded=-1 stock=-1 left=-1"]
    partial = ["SWAP_NET retained case=0 role=server before=4 after=4 stock=40 left=40",
               "SWAP_NET retained case=0 role=attacker before=4 after=4 stock=-1 left=-1",
               "SWAP_NET retained case=0 role=victim before=4 after=-1 stock=-1 left=-1"]
    verify(passes + balance + full, "full", 1)
    verify(passes + balance, "loss", 1)
    verify(passes + partial, "partial", 1)
    manual = [line.replace("retained", "second_r").replace("after=4", "after=8").replace("left=40", "left=36")
              for line in partial]
    verify(passes + partial + manual, "partial-manual", 1)
    for mode, evidence in (("full", full[:-1]), ("full", full + full[:1]),
                           ("full", [full[0], full[1].replace("30", "28"), full[2]]),
                           ("full", [*full[:2], full[2].replace("stock=-1", "stock=40")]),
                           ("partial-manual", partial + manual[:-1]),
                           ("partial-manual", partial + [manual[0].replace("left=36", "left=37"), *manual[1:]])):
        try:
            verify(passes + balance + evidence, mode, 1)
        except ValueError:
            continue
        raise AssertionError("Inconsistent evidence accepted")
    print("PASS reload evidence, role privacy, missing or duplicate results and manual round conservation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--mode", choices=("full", "partial", "partial-manual", "loss"), default="full")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.folder:
        verify((line for path in args.folder.glob("*.log") for line in path.read_text(errors="replace").splitlines()
                if "SWAP_NET " in line), args.mode)
        print(f"PASS 28 reload pairs reconciled ({args.mode})")
    else:
        parser.error("provide a log folder or --self-test")
