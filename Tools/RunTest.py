"""Machine-wide queue for tests that open Unreal.

    python Tools/RunTest.py -n 3 -- Tests/AlphaNet.ps1 -Port 17994

-n is the most Unreal instances the test keeps open at once. When the limit is
reached the test waits its turn, in order of arrival. Windows the user plays in
do not count. The exit code is the test's own.
"""
from contextlib import contextmanager
import sqlite3
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path

LIMIT = 4


ROOT = Path(__file__).resolve().parents[1]


def editor_root(run):
    for arg in run:
        value = Path(arg.split('=', 1)[-1])
        if value.suffix.lower() == '.uproject':
            return value.resolve().parent if value.name.lower() == 'pryors.uproject' else None
        if value.name.lower() == 'pryors.exe':
            return None
    # A test launched from the main checkout can use a copy's editor.
    # Resolve the entry script only, never a later output or fixture path.
    for arg in run:
        if arg in ('-c', '-m', '-Command'):
            break
        if Path(arg).suffix.lower() in ('.py', '.ps1'):
            script = Path(arg).resolve()
            for parent in script.parents:
                if parent.name.lower() in ('tests', 'tools') and (parent.parent / 'Pryors.uproject').is_file():
                    return parent.parent
            break
    return ROOT


def bulk_building(root):
    """Check the target copy before the editor marker is written."""
    db = root / 'Intermediate' / 'BuildQueue' / 'bulk.sqlite'
    if not db.is_file():
        return False
    try:
        connection = sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=1)
        try:
            row = connection.execute('SELECT owner FROM build').fetchone()
        finally:
            connection.close()
    except sqlite3.OperationalError as error:
        if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return True
        if 'no such table' in str(error):
            return False
        raise
    if not row or not row[0].startswith('ps:'):
        return False
    from Bulk import stopped
    return not stopped(int(row[0][3:]))


def editor_building(root):
    return root is not None and bulk_building(root)


def tickets(folder):
    """Live requests, oldest first. Windows refuses to delete a ticket its owner holds open."""
    found = []
    for path in sorted(folder.glob('*.json')):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except PermissionError:
            try:
                found.append((path.name, json.loads(path.read_text(encoding='utf-8'))))
            except (OSError, ValueError):
                found.append((path.name, {'running': False, 'n': 0, 'pid': 0, 'what': '?'}))
    return found


def outside(owners):
    """Test instances started without the queue, or left behind by a killed session."""
    # Windows can keep a process listed after it has ended. It no longer runs, so it takes no place.
    query = ("$ended=@(Get-Process UnrealEditor*,Pryors* -ErrorAction SilentlyContinue | Where-Object HasExited | ForEach-Object Id);"
             "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,"
             "@{n='Test';e={$_.ProcessId -notin $ended -and ($_.Name -eq 'UnrealEditor-Cmd.exe' -or ($_.Name -match "
             "'^(UnrealEditor|Pryors).*\\.exe$' -and $_.CommandLine -match '-unattended'))}} | ConvertTo-Json -Compress")
    run = subprocess.run(['powershell.exe', '-NoProfile', '-Command', query], capture_output=True, text=True, errors='replace')
    rows = {r['ProcessId']: r for r in json.loads(run.stdout)}
    count = 0
    for row in rows.values():
        if not row['Test']:
            continue
        pid, seen = row['ProcessId'], set()
        while pid in rows and pid not in seen and pid not in owners:
            seen.add(pid)
            pid = rows[pid]['ParentProcessId']
        count += pid not in owners
    return count


def command(args):
    kind = Path(args[0]).suffix.lower()
    if kind == '.py':
        return [sys.executable, '-B', *args]
    if kind == '.ps1':
        return ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', *args]
    return args


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('-n', type=int, default=1, help='Unreal instances open at once')
    parser.add_argument('--exclusive', action='store_true',
                        help='Reserve the full queue during an isolated performance measurement')
    parser.add_argument('--limit', type=int, default=LIMIT, help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, default=Path(tempfile.gettempdir()) / 'Pryors-TestQueue', help=argparse.SUPPRESS)
    parser.add_argument('--no-scan', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    run = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not run or args.n < 1:
        parser.error('give -n and the test to run')
    if os.environ.get('PRYORS_IN_QUEUE'):
        return subprocess.call(command(run))  # Already inside a turn.

    root = None if args.no_scan else editor_root(run)
    # Keep the original arrival time across editor builds without holding a slot.
    args.arrival_ns = time.time_ns()
    while True:
        if editor_building(root):
            print(f'Waiting for PryorsEditor in {root} before reserving test slots.', flush=True)
            while editor_building(root):
                time.sleep(0.2 if args.no_scan else 3)
        code = queued(args, run, root)
        if code is not None:
            return code


@contextmanager
def admission(folder):
    """Serialize only the final slot check. Windows releases the lock on exit."""
    import msvcrt
    with (folder / 'admission.lock').open('a+b') as gate:
        gate.seek(0)
        msvcrt.locking(gate.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            gate.seek(0)
            msvcrt.locking(gate.fileno(), msvcrt.LK_UNLCK, 1)


def queued(args, run, root):
    # A test above the limit still runs, alone.
    code = None
    n = args.limit if args.exclusive else min(args.n, args.limit)
    args.folder.mkdir(parents=True, exist_ok=True)
    arrival = getattr(args, 'arrival_ns', None) or time.time_ns()
    mine = args.folder / f'{arrival}-{os.getpid()}.json'
    with open(mine, 'x', encoding='utf-8') as ticket:
        def write(running):
            ticket.seek(0)
            ticket.truncate()
            json.dump({'running': running, 'n': n, 'pid': os.getpid(), 'what': ' '.join(run)[:90]}, ticket)
            ticket.flush()
        write(False)
        told = None
        while True:
            # A build may start during an earlier test or the process scan.
            # Close our waiting ticket before sleeping on the editor.
            if editor_building(root):
                break
            live = tickets(args.folder)
            ahead = [t for name, t in live if name < mine.name and not t['running']]
            busy = sum(t['n'] for _, t in live if t['running'])
            if not ahead and busy + n <= args.limit:
                stray = 0 if args.no_scan else outside({t['pid'] for _, t in live})
                if busy + stray + n <= args.limit:
                    # An older request may have returned during the process scan.
                    with admission(args.folder):
                        if editor_building(root):
                            break
                        current = tickets(args.folder)
                        if any(name < mine.name and not t['running'] for name, t in current):
                            continue
                        if sum(t['n'] for _, t in current if t['running']) + stray + n > args.limit:
                            continue
                        write(True)
                    code = subprocess.call(command(run), env={**os.environ, 'PRYORS_IN_QUEUE': '1'})
                    break
            state = f'Queue: {busy} of {args.limit} test Unreals open, {len(ahead)} ahead. Waiting for {n}.'
            if state != told:
                print(state, flush=True)
                told = state
            time.sleep(0.2 if args.no_scan else 3)
    mine.unlink(missing_ok=True)
    return code


if __name__ == '__main__':
    sys.exit(main())
