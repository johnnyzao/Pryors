"""Explore Tide House purchases in one local Development session.

python Tools/RunTest.py -n 1 -- Tests/explore_trade.py --seed 0
Only the starting wallet and movement to the counter are fixtures.
"""
import argparse
import json
import os
from pathlib import Path
import random
import re
import socket
import sys
import time
import uuid

from pryors_output import OUTPUT

HOME = 7500  # Enough to buy the drill if the shop wrongly spends money left at home.
TOOLS = {1: (100, 100), 2: (101, 400), 3: (106, 3000)}
REFUSALS = re.compile(r"PRYORS_CITY notice=(Insufficient balance|Backpack full)\b")


class RuleFailure(Exception):
    pass


def snapshot(pouch):
    # FBase::Encode omits the trailing optional fields once the pouch is empty.
    return f"{HOME},0,0,0" + (f",0,0,0,0,0,0,0,0,0,{pouch}" if pouch else "")


def explore(seed, folder):
    # open_bay consumes its own CLI when imported.
    arguments = sys.argv
    try:
        sys.argv = [arguments[0], "--development"]
        from heist_tier_one import HOST, bay, h, probe
        from economy import state
    finally:
        sys.argv = arguments

    bay.folder = folder
    log = folder / f"{HOST}.log"
    vault = folder / f"{HOST}.cmd.base"
    rng = random.Random(seed)
    balance = rng.randrange(5, 10) * 100
    vault.write_text(snapshot(balance), encoding="ascii")

    def record(action, **data):
        with (folder / "trace.jsonl").open("a", encoding="utf-8") as trace:
            print(json.dumps(dict(action=action, **data)), file=trace)

    def tap(key):
        record("tap", key=key)
        bay.send(HOST, f"tap {key} {next(h.sequence)}")

    def shop():
        record("fixture", position="market")
        placed = probe("market")
        h.until(HOST, lambda s: float(s["time"]) > float(placed["time"]) + .5, "at counter")
        record("use")
        h.command(HOST, "use", 1)
        h.command(HOST, "use", 0)
        state("shop=1 .*tab=0 row=0 ", HOST, 10)
        for tab in (1, 2):
            tap("tab")
            state(f"shop=1 .*tab={tab} row=0 ", HOST, 10)

    def purchase(row, target, stock, funds):
        while row != target:
            tap("left" if target < row else "right")
            row += 1 if target > row else -1
            state(f"shop=1 .*tab=2 row={row} ", HOST, 10)
        kind, price = TOOLS[target]
        allowed = funds >= price
        record("attempt", kind=kind, price=price, pouch=funds, allowed=allowed)
        with log.open("rb") as stream:
            stream.seek(0, 2)
            tap("enter")
            deadline = time.monotonic() + 8
            text = ""
            while time.monotonic() < deadline:
                text += stream.read().decode("utf-8", "replace")
                if REFUSALS.search(text) or "PRYORS_CITY payout=-2 " in text:
                    break
                time.sleep(.1)
            else:
                raise TimeoutError("No fresh purchase response")
            after = h.command(HOST)
            text += stream.read().decode("utf-8", "replace")
        receipts = re.findall(r"PRYORS_CITY payout=-2 saved=(\d+) credits=(\d+) value=(\d+)\b", text)
        reasons = REFUSALS.findall(text)
        if any(saved != "1" for saved, _, _ in receipts):
            raise RuntimeError("Could not save the test wallet")
        saved = vault.read_text(encoding="utf-8-sig")
        try:
            actual = h.items(after)
        except AssertionError as error:
            raise RuleFailure(f"Invalid inventory after order for tool {kind}: {error}") from error
        record("observed", receipts=receipts, refused=bool(reasons), reasons=reasons, pack=actual, wallet=saved)
        expected = h.totals(stock)
        if allowed:
            funds -= price
            expected[kind] += 1
        if reasons != ([] if allowed else ["Insufficient balance"]) or receipts != ([("1", str(HOME), str(price))] if allowed else []):
            raise RuleFailure(f"Incorrect purchase response for tool {kind}: {reasons}, {receipts}")
        if h.totals(actual) != expected or (not allowed and actual != stock):
            raise RuleFailure(f"Unexpected inventory after order for tool {kind}")
        if int(after["credits"]) != HOME or saved != snapshot(funds):
            raise RuleFailure(f"Expected {funds} in the pouch and {HOME} at home, got {saved}")
        return row, actual, funds

    with socket.socket(type=socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = "/Game/Pryors/Maps/PortoGaia?listen?Profile=0"
    record("start", seed=seed, url=url, home=HOME, pouch=balance,
           replay=f"python Tools/RunTest.py -n 1 -- Tests/explore_trade.py --seed {seed}")
    try:
        h.start_checked(HOST, url, f"-port={port}", "-MULTIHOME=127.0.0.1", "-HeistTest",
                        "-TradeTest", "-multiprocess", "-NoSaveConfig", "-NoAssetRegistryCacheWrite")
        module = bay.sessions[HOST].pryors_module
        record("development", module=module.name, modified_ns=module.stat().st_mtime_ns, port=port)
        bay.wait(HOST, "job=0 players=1 ", 240)
        first = h.until(HOST, lambda s: s["ready"] == "1", "ready", 60)
        stock = h.items(first)
        # A new character can already carry ammunition. Preserve this inventory
        # as the baseline for every purchase without counting cash twice.
        record("baseline", pack=stock)
        if (int(first["credits"]) != HOME or h.totals(stock)[h.CASH]
                or vault.read_text(encoding="utf-8-sig") != snapshot(balance)):
            raise TimeoutError("Starting inventory or profile does not match the fixture")
        shop()
        row, stock, balance = purchase(0, 3, stock, balance)
        # Pick an affordable tool after each observed outcome. Always exercise exact payment.
        while balance:
            target = rng.choice([i for i, (_, cost) in TOOLS.items() if cost <= balance])
            row, stock, balance = purchase(row, target, stock, balance)
        purchase(row, rng.choice(list(TOOLS)), stock, balance)
        record("close")
        h.command(HOST, "close")
        state("shop=0 ", HOST, 10)
        record("quit")
        bay.send(HOST, "quit now")
        if bay.sessions[HOST].wait(40) or re.search("Fatal error:|Ensure condition failed", log.read_text(encoding="utf-8", errors="replace")):
            raise RuntimeError("Unreal reported an error")
        record("pass", seed=seed, pouch=balance, pack=stock)
    finally:
        for proc in bay.sessions.values():
            if proc.poll() is None:
                proc.terminate()
                proc.wait(30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if not os.environ.get("PRYORS_IN_QUEUE"):
        parser.error("Use Tools/RunTest.py -n 1 -- Tests/explore_trade.py")
    root = Path(os.environ.get("PRYORS_QA_DIR", OUTPUT)).resolve()
    if not root.is_relative_to(OUTPUT.resolve()):
        parser.error("QA evidence must stay inside output/")
    root.mkdir(exist_ok=True, parents=True)
    folder = root / ("explore-trade-" + uuid.uuid4().hex[:12])
    folder.mkdir()
    print(folder, flush=True)
    try:
        explore(args.seed, folder)
    except RuleFailure as error:
        print("PRYORS_TEST FAIL explore_trade", error)
        return 1
    except (TimeoutError, AssertionError) as error:
        print("PRYORS_TEST INCOMPLETE explore_trade", error)
        return 3
    except Exception as error:
        print("PRYORS_TEST ERROR explore_trade", type(error).__name__, error)
        return 2
    print("PRYORS_TEST PASS explore_trade", args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
