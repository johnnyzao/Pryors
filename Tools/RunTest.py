"""Machine-wide queue for tests that open Unreal.

    python Tools/RunTest.py -n 3 -- Tests/AlphaNet.ps1 -Port 17994

-n is the most Unreal instances the test keeps open at once. When the limit is
reached the test waits its turn, in order of arrival. Windows the user plays in
do not count. The exit code is the test's own.

While the root or a copy compiles, one test runs at a time, whatever its -n. The
compiler needs the memory. Tests already open carry on.

Wait for the target editor build before joining the machine queue. Pass
--editor-root for a wrapper targeting a copy, or --standalone for a wrapper
that does not use a Pryors editor. Both still use the same test slots.
"""
import argparse, ctypes, json, os, subprocess, sys, tempfile, time
from contextlib import contextmanager
import sqlite3
from pathlib import Path

LIMIT = 4
BUILDING_LIMIT = 1
ROOT = Path(__file__).resolve().parents[1]


class MemoryStatus(ctypes.Structure):
    _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [
        (name, ctypes.c_uint64) for name in ('total_phys', 'avail_phys', 'total_page_file',
                                             'avail_page_file', 'total_virtual', 'avail_virtual',
                                             'avail_extended_virtual')]


def memory_tight():
    """Keep parallel test launches from exhausting RAM or the Windows commit limit."""
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if os.name != 'nt' or not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return False
    # A single editor here commonly commits 4 GiB. Keep a first test admissible
    # even if unrelated applications keep the machine under pressure.
    return status.avail_phys < 2 * 2**30 or status.avail_page_file < 4 * 2**30


def editor_root(run):
    """Direct project and package arguments take precedence over the script default."""
    for arg in run:
        if arg.lower().endswith('.uproject'):
            project = Path(arg.split('=', 1)[-1])
            return project.resolve().parent if project.name.lower() == 'pryors.uproject' else None
    for arg in run:
        if Path(arg.split('=', 1)[-1]).name.lower() == 'pryors.exe':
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
    """Build.ps1 leaves the marker on failure. Never wait for a dead owner."""
    if root is None:
        return False
    marker = root / 'Intermediate' / 'PryorsEditor.pending'
    try:
        with marker.open(encoding='utf-8-sig') as source:
            owner = source.read().strip()
            stamp = os.fstat(source.fileno()).st_mtime_ns
    except FileNotFoundError:
        return bulk_building(root)
    except PermissionError:
        return True  # Build.ps1 is writing the marker.
    # The normal launcher still verifies the DLL and rejects a failed build.
    if not owner.isdecimal() or not 0 < int(owner) < 2**32:
        return False
    from Bulk import stopped
    return not stopped(int(owner), marker_ns=stamp)


def compiling(root):
    """Any build of the root or of its copies, whichever editor this test opens."""
    main = root.parents[2] if root.parent.name == 'copies' and root.parents[1].name == 'output' else root
    return any(editor_building(place) for place in (main, *(p for p in main.glob('output/copies/[0-9]*') if p.is_dir())))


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
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--editor-root', type=Path, help='Project folder used by the test')
    target.add_argument('--standalone', action='store_true', help='Test runs independently of the editor build')
    parser.add_argument('--limit', type=int, default=LIMIT, help=argparse.SUPPRESS)
    parser.add_argument('--folder', type=Path, default=Path(tempfile.gettempdir()) / 'Pryors-TestQueue', help=argparse.SUPPRESS)
    parser.add_argument('--builds', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--no-scan', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    run = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not run or args.n < 1:
        parser.error('give -n and the test to run')
    if os.environ.get('PRYORS_IN_QUEUE'):
        return subprocess.call(command(run))  # Already inside a turn.

    root = args.editor_root
    if root is None and not args.standalone and not args.no_scan:
        root = editor_root(run)
    # Keep the original arrival time across editor builds without holding a slot.
    args.arrival_ns = time.time_ns()
    while True:
        if not args.no_scan and maintenance_paused():
            print('Integration maintenance. Waiting outside the test queue.', flush=True)
            while maintenance_paused():
                time.sleep(3)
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


def maintenance_paused():
    if os.environ.get('PRYORS_SESSION', '').startswith('Integration '):
        return False
    try:
        flag = ROOT / 'output/integration/maintenance.json'
        return int(json.loads(flag.read_text(encoding='utf-8-sig'))['until']) > time.time_ns() // 100 + 621355968000000000
    except (OSError, ValueError, KeyError):
        return False


def queued(args, run, root):
    # A test above the limit still runs, alone.
    code = None
    n = args.limit if args.exclusive else min(args.n, args.limit)
    args.folder.mkdir(parents=True, exist_ok=True)
    arrival = getattr(args, 'arrival_ns', None) or time.time_ns()
    builds = getattr(args, 'builds', None) or (None if args.no_scan else ROOT)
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
            if not args.no_scan and maintenance_paused():
                # Leave the admission queue while the pilot needs the machine.
                # Returning to the outer loop retains the original arrival time.
                break
            # A build may start during an earlier test or the process scan.
            # Close our waiting ticket before sleeping on the editor.
            if editor_building(root):
                break
            live = tickets(args.folder)
            ahead = [t for name, t in live if name < mine.name and not t['running']]
            busy = sum(t['n'] for _, t in live if t['running'])
            low_memory = False
            limit = min(BUILDING_LIMIT, args.limit) if builds and compiling(builds) else args.limit
            # A test above the limit fits only when nothing else is open.
            fits = lambda open_now: not open_now or open_now + n <= limit
            if not ahead and fits(busy):
                stray = 0 if args.no_scan else outside({t['pid'] for _, t in live})
                busy += stray
                if fits(busy):
                    low_memory = busy > 0 and not args.no_scan and memory_tight()
                if fits(busy) and not low_memory:
                    # An older request may have returned during the process scan.
                    with admission(args.folder):
                        if editor_building(root):
                            break
                        current = tickets(args.folder)
                        if any(name < mine.name and not t['running'] for name, t in current):
                            continue
                        if not fits(sum(t['n'] for _, t in current if t['running']) + stray):
                            continue
                        write(True)
                    code = subprocess.call(command(run), env={**os.environ, 'PRYORS_IN_QUEUE': '1'})
                    break
            state = f'Queue: {busy} of {limit} test Unreals open, {len(ahead)} ahead. Waiting for {n}.'
            if limit < args.limit:
                state += ' A build is compiling: one test at a time.'
            if low_memory:
                state += ' Low memory. Waiting for headroom or a solo run.'
            if state != told:
                print(state, flush=True)
                told = state
            time.sleep(0.2 if args.no_scan else 3)
    mine.unlink(missing_ok=True)
    return code


if __name__ == '__main__':
    sys.exit(main())
