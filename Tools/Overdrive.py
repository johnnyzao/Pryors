"""Cooperative, per-conversation batch control. No process or model changes."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import time


DATABASE = Path(__file__).resolve().parents[1] / "output" / "overdrive" / "sessions.sqlite"


def parse(command, now):
    command = " ".join(command.upper().split())
    if command == "OVERDRIVE STATUS":
        return "status", None
    if command in ("NORMAL", "OVERDRIVE STOP"):
        return "stop", None
    match = re.fullmatch(
        r"OVERDRIVE( STUDIO)?(?: (?:([1-9]\d{0,4})(H|M)|AT[ÉE] ((?:[01]\d|2[0-3]):[0-5]\d)))?",
        command,
    )
    if not match:
        raise ValueError("Invalid control segment. Keep task text outside the command.")
    studio, amount, unit, clock = match.groups()
    deadline = None
    if amount:
        deadline = now + int(amount) * (3600 if unit == "H" else 60)
    if clock:
        local = dt.datetime.fromtimestamp(now)
        target = dt.datetime.combine(local.date(), dt.time.fromisoformat(clock))
        if target <= local:
            target += dt.timedelta(days=1)
        deadline = target.timestamp()
        if dt.datetime.fromtimestamp(deadline) != target:
            raise ValueError("Local time does not exist. Use a duration.")
    return "studio" if studio else "task", deadline


def control(database, owner, command, now, observer=False):
    if not owner:
        raise ValueError("Missing CODEX_THREAD_ID or PRYORS_SESSION.")
    action, deadline = parse(command, now)
    if observer and action != "status":
        raise ValueError("Only the director may change its own session.")
    idle = {"owner": owner, "state": "normal", "dispatch": False}
    if not database.exists() and action in ("status", "stop"):
        return idle
    database.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(database)
    try:
        with db:
            if action != "status":
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS batches "
                           "(owner TEXT PRIMARY KEY, scope TEXT, started REAL, deadline REAL)")
            if action == "stop":
                db.execute("DELETE FROM batches WHERE owner=?", (owner,))
                return idle
            row = db.execute("SELECT scope, started, deadline FROM batches WHERE owner=?",
                             (owner,)).fetchone()
            if action != "status":
                if row:
                    raise ValueError("Reconcile previous batch with STATUS and STOP before restarting.")
                row = action, now, deadline
                db.execute("INSERT INTO batches VALUES (?,?,?,?)", (owner, *row))
            if not row:
                return idle
            scope, started, end = row
            expired = end is not None and end <= now
            return dict(owner=owner, state="expired" if expired else "active",
                        scope=scope, started=started, deadline=end, dispatch=not expired,
                        remaining_seconds=None if end is None else max(0, int(end - now)))
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command")
    parser.add_argument("--owner", help="Read another director's status only")
    args = parser.parse_args()
    session = args.owner or os.getenv("CODEX_THREAD_ID") or os.getenv("PRYORS_SESSION")
    try:
        print(json.dumps(control(DATABASE, session, args.command, time.time(), args.owner is not None)))
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.error(str(exc))
