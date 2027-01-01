"""Adapter for the three existing Development copies. Never builds in the root."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import uuid

import Bulk
import Copies
from Integration import PROJECT, digest, encode, scan, tree


def impact(root, delta):
    """Estimate rebuild scope from existing MSVC outputs without running UBT."""
    directory = root / 'Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors'
    names = {str(root / name).lower(): name for name in delta}
    readers = {name: [] for name in delta}
    count = 0
    for path in directory.glob('*.cpp.dep.json'):
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))['Data']
            unit = Path(data['Source'])
            if not unit.is_relative_to(root / 'Source') or not unit.is_file():
                continue
            count += 1
            for file in set(data['Includes'] + [data['Source']]):
                name = names.get(str(Path(file)).lower())
                if name:
                    readers[name].append(unit.name)
        except (ValueError, KeyError, OSError):
            continue
    return {'observed': count, 'affected': len({u for units in readers.values() for u in units}),
            'readers': {k: len(v) for k, v in readers.items()}}


def available(folder):
    if (folder / 'RESERVED.json').exists() or folder.is_junction() or folder.is_symlink():
        return False
    store = folder / 'Intermediate/BuildQueue/bulk.sqlite'
    if store.exists():
        with closing(sqlite3.connect(store.as_uri() + '?mode=ro', uri=True)) as db:
            if db.execute('SELECT owner FROM build').fetchone():
                return False
            if db.execute("SELECT id FROM sessions WHERE state IN ('edit','ready','fix')").fetchone():
                return False
    return True


def content_stamp(root):
    # Metadata guard, not a backup. Never write through the shared junction.
    content = root / 'Content'
    entries = []
    def failed(exc):
        raise exc
    for folder, _, names in os.walk(content, onerror=failed):
        for name in names:
            stat = os.stat(os.path.join(folder, name))
            entries.append((folder, name, stat.st_size, stat.st_mtime_ns))
    return digest(encode(sorted(entries)).encode())


def module_hash(copy):
    modules = copy / 'Binaries/Win64/UnrealEditor.modules'
    name = json.loads(modules.read_text(encoding='utf-8-sig'))['Modules']['Pryors']
    if not re.fullmatch(r'UnrealEditor-Pryors(-[0-9]+)?\.dll', name):
        raise ValueError('Unexpected Development module')
    with (modules.parent / name).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def verify_lease(lease):
    folder = Path(lease['copy'])
    if Copies.note(folder) != lease['mark']:
        raise ValueError(f'Copy reservation changed: {folder}')
    return folder


def release(lease):
    folder = verify_lease(lease)
    store = folder / 'Intermediate/BuildQueue/bulk.sqlite'
    if store.is_file():
        db = sqlite3.connect(store)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                if db.execute('SELECT owner FROM build').fetchone():
                    raise ValueError('Build still registered. Inspect Bulk before release.')
                # A refusal before Build.ps1 starts can leave our own ready row.
                db.execute('DELETE FROM sessions WHERE id=?', (lease['mark']['for'],))
        finally:
            db.close()
    (folder / 'RESERVED.json').unlink()


def abandon(queue):
    child = queue.get('child')
    if child and not Bulk.stopped(child[0]):
        raise ValueError('Child still running. No copy released.')
    active = queue.get('active')
    if active:
        folder = verify_lease(active)
        # A PowerShell child can leave a compiler process behind.
        check = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
            "$ErrorActionPreference='Stop'; $p=$env:PRYORS_CHECK_PROJECT; "
            "if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and "
            "$_.CommandLine.Replace('/','\\').IndexOf($p,[StringComparison]::OrdinalIgnoreCase) -ge 0 }) { exit 1 }"],
            env=os.environ | {'PRYORS_CHECK_PROJECT': str(folder / PROJECT)})
        if check.returncode:
            raise ValueError('Project still in use or scan unavailable')
        with queue.db:
            queue.put('active', None)


def maintenance(queue):
    for key in ('home',):
        lease = queue.get(key)
        if lease:
            folder = verify_lease(lease)
            marker = folder / 'RESERVED.json'
            if time.time() - marker.stat().st_mtime > 300:
                marker.touch(exist_ok=True)


class Worker:
    def claim(self, queue):
        """One copy stays with the service, so builds are incremental and never wait for a second one."""
        home = queue.get('home')
        if home:
            verify_lease(home)
            self.lease = home
            return True
        for number in (1, 2, 3):
            folder = queue.root / 'output/copies' / str(number)
            if not available(folder):
                continue
            folder.mkdir(parents=True, exist_ok=True)
            if folder.resolve() != folder:
                raise ValueError('Unexpected linked copy path')
            marker = {'for': 'Integration ' + uuid.uuid4().hex, 'since': time.strftime('%Y-%m-%d %H:%M')}
            try:
                with (folder / 'RESERVED.json').open('x') as out:
                    json.dump(marker, out)
            except FileExistsError:
                continue
            self.lease = {'copy': str(folder), 'mark': marker}
            with queue.db:
                queue.put('home', self.lease)
            return True
        return False

    def promote(self, queue):
        queue.put('active', None)

    def finish(self, queue):
        if queue.get('active'):
            with queue.db:
                queue.put('active', None)
        maintenance(queue)

    def stage(self, queue, folder, candidate, run):
        raw = scan(folder)
        current = tree(raw)
        content = folder / 'Content'
        if not content.exists():
            import _winapi
            _winapi.CreateJunction(str(queue.root / 'Content'), str(content))
        if content.resolve() != (queue.root / 'Content').resolve():
            raise ValueError('Unexpected Content destination')
        # Preserve replaced sources exactly once, including deletions.
        archive = folder.parent / 'archive' / ('integration-' + run.name)
        for name in sorted(current.keys() | candidate.keys()):
            if current.get(name) == candidate.get(name):
                continue
            target = folder / name
            if name in raw:
                backup = archive / name
                backup.parent.mkdir(exist_ok=True, parents=True)
                backup.write_bytes(raw[name])
                if target.read_bytes() != raw[name]:
                    raise ValueError(f'Concurrent write: {target}')
            if name in candidate:
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(queue.read(candidate[name]))
            else:
                target.unlink()
        if tree(scan(folder)) != candidate:
            raise ValueError('Inconsistent candidate')

    def execute(self, queue_process, queue, log):
        # Never launch an editor directly. Only the two queue entry points own startup.
        tools = queue.root / 'Tools'
        build = ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                 '-File', tools / 'Build.ps1', '-Project']
        test = [sys.executable, '-B', tools / 'RunTest.py', '--editor-root']
        if not any(queue_process[:len(prefix)] == prefix for prefix in (build, test)):
            raise ValueError('Expected the build or test queue')
        env = os.environ.copy()
        env.pop('PRYORS_IN_QUEUE', None)
        env.pop('CODEX_THREAD_ID', None)
        env['PRYORS_SESSION'] = self.lease['mark']['for']
        started = time.monotonic()
        expired = False
        with log.open('wb') as out:
            process = subprocess.Popen(queue_process, cwd=queue.root, env=env, stdout=out, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            with queue.db:
                queue.put('child', [process.pid, str(log)])
            while process.poll() is None:
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    maintenance(queue)
                    with queue.db:
                        queue.put('worker', [os.getpid(), time.time()])
                        if not expired and time.monotonic() - started > 3600:
                            expired = True
                            reason = f'Child exceeded one hour. Retaining copy until exit: {log}'
                            ids = [row[0] for row in queue.db.execute(
                                "SELECT id FROM jobs WHERE state IN ('building','testing')")]
                            queue.mark(ids, 'blocked', reason)
                            queue.put('paused', reason)
        with queue.db:
            queue.put('child', None)
            queue.db.execute('INSERT INTO events VALUES (?,?,?,?)',
                (time.time(), '*', 'process', encode({'log': str(log), 'code': process.returncode,
                                                      'seconds': round(time.monotonic() - started, 3)})))
        if expired:
            raise TimeoutError(f'Inspect {log} before resuming')
        return process.returncode

    def __call__(self, queue, candidate, plans):
        folder = verify_lease(self.lease)
        session = self.lease['mark']['for']
        run = queue.home / 'runs' / uuid.uuid4().hex
        run.mkdir(parents=True)
        log = run / 'build.log'
        tools = queue.root / 'Tools'
        ps = ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File']
        Bulk.update(folder, session, 'edit', 'Integration candidate')
        self.stage(queue, folder, candidate, run)
        changed = {n for key in plans for n in json.loads(queue.job(key)['delta'])}
        (run / 'impact.json').write_text(encode(impact(folder, changed)), encoding='utf8')
        Bulk.update(folder, session, 'ready')
        if Bulk.update(folder, session, 'check') != 0:
            raise ValueError('Candidate lost build coordination')
        code = self.execute([*ps, tools / 'Build.ps1', '-Project', folder / PROJECT], queue, log)
        verify_lease(self.lease)
        if code:
            text = log.read_text(encoding='utf8', errors='replace')
            diagnostics = [line for line in text.splitlines() if re.search(
                r'\.(?:cpp|h|inl)\(\d+(?:,\d+)?\): (?:fatal )?error (?!C(?:1001|1002|1060|1063|1069|1076|1083|1090|1102|1201|3859):)(?:C\d+|[A-Z]+\d+)', line)]
            if not diagnostics and re.search(r'error LNK(?:2001|2019|2005|1120)|error C(?!1001|1002|1060|1063|1069|1076|1083|1090|1102|1201|3859)\d{4}:', text):
                return 'code', f'Unattributed compiler or linker failure: {log}', []
            if not diagnostics:
                return 'infra', f'Build exit {code}. Inspect {log}', []
            # A diagnostic in an unchanged consumer is ambiguous. Split that batch.
            paths = [line.lower().replace('\\', '/').split('(')[0].strip() for line in diagnostics]
            owners = [k for k in plans if any(path.endswith('/' + n.lower())
                      for n in json.loads(queue.job(k)['delta']) for path in paths)]
            hint = '' if owners else ' This file is not part of the task. Check its users, or whether main compiles.'
            return 'code', f'{log} {diagnostics[0][:400]}{hint}', owners
        binary = module_hash(folder)
        with queue.db:
            queue.mark(plans, 'testing', str(run))
        initial = content_stamp(queue.root)
        failed, results = [], {}
        for key, tests in plans.items():
            for index, test in enumerate(tests):
                verify_lease(self.lease)
                # Root runners locate Tools and output relative to their own path.
                script = queue.root / test['script']
                if not script.is_file() or digest(script.read_bytes()) != candidate.get(test['script']):
                    return 'infra', f'Candidate test changed: {script}', []
                cmd = [sys.executable, '-B', tools / 'RunTest.py', '--editor-root', folder,
                       '-n', str(test['instances']), '--', *ps, script, '-ProjectRoot', folder,
                       *test.get('args', [])]
                plan = encode(test)
                if plan not in results:
                    results[plan] = self.execute(cmd, queue, run / f'{key}-{index}.log')
                if results[plan]:
                    failed.append(key)
                    break
        verify_lease(self.lease)
        # Other sessions keep saving shared assets. That is recorded, and is no fault of this code.
        final = content_stamp(queue.root)
        if binary != module_hash(folder) or tree(scan(folder)) != candidate:
            return 'infra', f'Inputs changed during verification: {run}', []
        if failed:
            return 'test', f'Test failed: {run}', failed
        Bulk.update(folder, session, 'validated')
        return 'pass', self.lease | {'module': binary, 'content': final, 'drift': initial != final, 'evidence': str(run),
                                     'tree': digest(encode(candidate).encode())}, []
