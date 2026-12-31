"""Local, opt-in PRYORS integration queue. See Docs/Rules/Integration.md."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import uuid
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
PARTS = ('Source', 'Config', 'Tests', 'Pryors.uproject')
PROJECT = PARTS[-1]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def files(folder):
    """Never traverse Content or links to an agent's working tree."""
    for part in PARTS:
        start = folder / part
        if start.is_symlink() or start.is_junction():
            raise ValueError(f'Linked input: {start}')
        if start.is_file():
            yield start
        elif start.is_dir():
            for base, dirs, names in start.walk(on_error=raise_error):
                if '__pycache__' in dirs:
                    dirs.remove('__pycache__')
                for name in dirs + names:
                    path = base / name
                    if path.is_symlink() or path.is_junction():
                        raise ValueError(f'Linked input: {path}')
                for name in names:
                    yield base / name


def raise_error(error):
    raise error


def scan(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in files(folder)}


def tree(raw):
    return {name: digest(data) for name, data in raw.items()}


def change(base, current):
    return {k: current.get(k) for k in base.keys() | current.keys() if base.get(k) != current.get(k)}


def apply(base, delta):
    return {k: v for k, v in (base | delta).items() if v is not None}


class Queue:
    def __init__(self, root=ROOT):
        self.root = root
        self.home = root / 'output/integration'
        self.home.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.home / 'queue.sqlite', timeout=20)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS blobs(hash TEXT PRIMARY KEY, body BLOB);
            CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
            CREATE TABLE IF NOT EXISTS jobs(
                id TEXT PRIMARY KEY, owner TEXT, title TEXT, base TEXT, deps TEXT,
                state TEXT, delta TEXT, plan TEXT, note TEXT, stamp REAL, solo INTEGER);
            CREATE TABLE IF NOT EXISTS events(
                stamp REAL, job TEXT, state TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS failures(key TEXT PRIMARY KEY, reason TEXT);
        """)

    def get(self, key, default=None):
        row = self.db.execute('SELECT v FROM meta WHERE k=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, value):
        self.db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', (key, encode(value)))

    def job(self, key):
        row = self.db.execute('SELECT * FROM jobs WHERE id=?', (key,)).fetchone()
        if not row:
            raise ValueError(f'Unknown task {key}')
        return row

    def mark(self, ids, state, note):
        now = time.time()
        for key in ids:
            self.db.execute('UPDATE jobs SET state=?,note=?,stamp=? WHERE id=?', (state, note, now, key))
            self.db.execute('INSERT INTO events VALUES (?,?,?,?)', (now, key, state, note))

    def save(self, raw):
        known = {r[0] for r in self.db.execute('SELECT hash FROM blobs')}
        for name, sha in tree(raw).items():
            if sha not in known:
                self.db.execute('INSERT OR IGNORE INTO blobs VALUES (?,?)', (sha, zlib.compress(raw[name], 1)))

    def read(self, sha):
        data = zlib.decompress(self.db.execute('SELECT body FROM blobs WHERE hash=?', (sha,)).fetchone()[0])
        if digest(data) != sha:
            raise ValueError('Snapshot integrity check failed')
        return data

    def seed(self, refresh=False):
        if self.get('base') and not refresh:
            return
        revision = subprocess.check_output(['git', 'rev-parse', 'refs/heads/main'], cwd=self.root, text=True).strip()
        data = subprocess.check_output(['git', 'archive', '--format=zip', revision, '--', *PARTS], cwd=self.root)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            raw = {f.filename: archive.read(f) for f in archive.infolist() if not f.is_dir()}
        if PROJECT not in raw:
            raise ValueError('Missing project in main')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if refresh:
                if self.get('active') or self.db.execute(
                        "SELECT 1 FROM jobs WHERE state IN ('queued','building','testing')").fetchone():
                    raise ValueError('Wait for pending submissions before refreshing main')
                # Preserve accepted changes that are still awaiting delivery on main.
                previous = self.get('upstream', {})
                # A delivered task is already part of main, which may have changed since.
                owned = {n for r in self.db.execute("SELECT delta FROM jobs WHERE state='accepted'")
                         for n in json.loads(r[0])}
                local = {n: v for n, v in change(previous, self.get('base', {})).items() if n in owned}
                upstream = tree(raw)
                clashes = [n for n in local if upstream.get(n) not in (previous.get(n), local[n])]
                if clashes:
                    raise ValueError('Conflicting changes in main: ' + ', '.join(clashes))
                self.save(raw)
                self.put('upstream', upstream)
                self.put('base', apply(upstream, local))
                self.put('origin', revision)
            elif not self.get('base'):
                self.save(raw)
                self.put('base', tree(raw))
                self.put('upstream', tree(raw))
                self.put('origin', revision)

    def follow_main(self):
        revision = subprocess.run(['git', 'rev-parse', 'refs/heads/main'], cwd=self.root, text=True,
                                  capture_output=True).stdout.strip()
        if self.get('origin') and revision and revision != self.get('origin'):
            self.seed(refresh=True)

    def delivered(self, key, owner):
        job = self.job(key)
        if job['owner'] != owner or job['state'] != 'accepted':
            raise ValueError('Only the owner of an accepted task can record its delivery')
        head = subprocess.check_output(['git', 'archive', '--format=zip', 'refs/heads/main', '--', *PARTS], cwd=self.root)
        with zipfile.ZipFile(io.BytesIO(head)) as archive:
            names = set(archive.namelist())
            missing = [n for n, sha in json.loads(job['delta']).items()
                       if (n in names) != bool(sha) or (sha and digest(archive.read(n)) != sha)]
        if missing:
            print('Different in main, kept as main has them:', ', '.join(missing))
        with self.db:
            self.mark([key], 'delivered', 'Committed to main')

    def open(self, title, owner, deps=(), solo=False):
        self.seed()
        key = uuid.uuid4().hex[:12]
        for dep in deps:
            if self.job(dep)['state'] not in ('accepted', 'delivered'):
                raise ValueError('Start dependent work from an accepted revision')
        base = self.get('base')
        path = self.home / 'work' / key
        path.mkdir(parents=True)
        for name, sha in base.items():
            target = path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.read(sha))
        with self.db:
            self.db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                            (key, owner, title, encode(base), encode(deps), 'editing', '{}', '[]', '', time.time(), solo))
            self.mark([key], 'editing', str(path))
        return key

    def submit(self, key, owner, plan):
        job = self.job(key)
        if job['owner'] != owner or job['state'] not in ('editing', 'fix', 'blocked', 'conflict'):
            raise ValueError('Task is not editable by this session')
        path = self.home / 'work' / key
        raw = scan(path)
        base = json.loads(job['base'])
        delta = change(base, tree(raw))
        if not delta or PROJECT not in raw or not any(k.startswith('Source/') for k in raw):
            raise ValueError('Empty change or incomplete project')
        if not isinstance(plan, list):
            raise ValueError('Supply a list of Unreal tests, empty for a compile check')
        for test in plan:
            if not isinstance(test, dict) or not isinstance(test.get('args', []), list):
                raise ValueError('Invalid test plan')
            script = test.get('script', '')
            if (script not in raw or not re.fullmatch(r'Tests/[\w./-]+\.ps1', script)
                    or not re.search(rb'(?is)\bparam\s*\(.*?\$projectroot\b', raw[script])
                    or not (self.root / script).is_file() or (self.root / script).read_bytes() != raw[script]
                    or type(test.get('instances')) is not int or not 1 <= test['instances'] <= 4
                    or any(not isinstance(a, str) or a.lower().startswith('-projectroot') for a in test.get('args', []))):
                raise ValueError('Expected an unchanged root test accepting ProjectRoot and 1-4 instances')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.job(key)['stamp'] != job['stamp']:
                raise ValueError('Submission changed concurrently')
            self.save({n: raw[n] for n in delta if n in raw})
            solo = job['solo'] or any(n == PROJECT or n.endswith('.cs') for n in delta)
            self.db.execute('UPDATE jobs SET delta=?,plan=?,solo=? WHERE id=?', (encode(delta), encode(plan), solo, key))
            self.mark([key], 'queued', 'Frozen submission')

    def batch(self):
        base = self.get('base', {})
        ids, touched = [], set()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            for job in self.db.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY stamp,rowid").fetchall():
                key = job['id']
                delta, old = json.loads(job['delta']), json.loads(job['base'])
                conflicts = [n for n in delta if old.get(n) != base.get(n)]
                if conflicts:
                    self.mark([key], 'conflict', 'Rebase in a new workspace: ' + ', '.join(conflicts))
                    continue
                if touched.intersection(delta) or (ids and job['solo']):
                    continue
                ids.append(key)
                touched.update(delta)
                if job['solo'] or len(ids) >= 32:
                    break
        return ids

    def candidate(self, ids):
        result = self.get('base')
        for key in ids:
            result = apply(result, json.loads(self.job(key)['delta']))
        return result

    def run(self, ids, worker):
        """One writer. Failed sets never become the baseline for the next trial."""
        todo = [ids]
        while todo:
            group = todo.pop()
            candidate = self.candidate(group)
            plans = {k: json.loads(self.job(k)['plan']) for k in group}
            signature = digest(encode(candidate).encode())
            cached = self.db.execute('SELECT reason FROM failures WHERE key=?', (signature,)).fetchone()
            with self.db:
                self.mark(group, 'building', signature)
            if cached:
                kind, note, failed = 'code', 'Cached: ' + cached[0], []
            else:
                kind, note, failed = worker(self, candidate, plans)
            with self.db:
                if kind == 'pass':
                    self.put('base', candidate)
                    self.put('stable', note)
                    self.mark(group, 'accepted', encode(note))
                    worker.promote(self)
                    return
                if kind == 'infra':
                    self.mark(group, 'blocked', note)
                    return
                if kind == 'code' and not cached:
                    self.db.execute('INSERT OR REPLACE INTO failures VALUES (?,?)', (signature, note))
                if len(group) == 1 or failed:
                    rejected = failed or group
                    self.mark(rejected, 'fix', note)
                    rest = [k for k in group if k not in rejected]
                    if rest:
                        todo.append(rest)
                else:
                    # The other half stays queued if the first subset passes.
                    mid = len(group) // 2
                    todo.extend([group[mid:], group[:mid]])
                self.mark([k for k in group if self.job(k)['state'] == 'building'], 'queued', note)

    def recover(self):
        with self.db:
            ids = [r[0] for r in self.db.execute("SELECT id FROM jobs WHERE state IN ('building','testing')")]
            if ids:
                self.mark(ids, 'blocked', 'Interrupted worker. Check child processes before resubmitting.')
            if self.get('active'):
                self.put('paused', 'Interrupted candidate. Verify its copy before resuming.')

    def archive_stable(self):
        """Preserve the accepted source and module before handing a slot back."""
        from IntegrationWorker import module_hash, verify_lease
        stable = self.get('stable')
        if not stable or self.get('active'):
            raise ValueError('Expected an idle verified candidate')
        folder = verify_lease(stable)
        raw = scan(folder)
        if digest(encode(tree(raw)).encode()) != stable['tree']:
            raise ValueError('The verified source changed')
        if module_hash(folder) != stable['module'] or (folder / 'Intermediate/PryorsEditor.pending').exists():
            raise ValueError('The verified binary changed')
        manifest = 'Binaries/Win64/UnrealEditor.modules'
        raw[manifest] = (folder / manifest).read_bytes()
        module = 'Binaries/Win64/' + json.loads(raw[manifest].decode('utf-8-sig'))['Modules']['Pryors']
        raw[module] = (folder / module).read_bytes()
        if digest(raw[module]) != stable['module']:
            raise ValueError('The module changed during archival')
        dest = self.home / 'verified' / (stable['tree'] + '-' + uuid.uuid4().hex[:8] + '.zip')
        dest.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(dest, 'x', zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
            for name, body in raw.items():
                archive.writestr(name, body)
            archive.writestr('evidence.json', encode(stable))
        with zipfile.ZipFile(dest) as archive:
            if archive.testzip() or digest(archive.read(module)) != stable['module']:
                raise ValueError('Archive verification failed')
        with self.db:
            self.put('archive', str(dest))
        return dest

    def hand_back(self):
        from IntegrationWorker import release
        if self.get('active') or self.get('child'):
            raise ValueError('A candidate is still in use')
        if self.get('home'):
            release(self.get('home'))
        with self.db:
            self.put('stable', None)
            self.put('home', None)

    def report(self):
        print(encode({k: self.get(k) for k in ('origin', 'stable', 'archive', 'active', 'home', 'paused', 'worker', 'child', 'waiting')}))
        for row in self.db.execute('SELECT id,owner,title,state,stamp,note FROM jobs ORDER BY stamp'):
            print(encode(dict(row)))


@contextlib.contextmanager
def exclusive(queue):
    import msvcrt
    with (queue.home / 'worker.lock').open('a+b') as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError('Worker already running') from exc
        yield  # Closing the descriptor releases the OS lock, even after a crash.


def tick(queue, worker):
    from IntegrationWorker import maintenance
    import RunTest
    maintenance(queue)
    if queue.get('paused'):
        return
    ids = queue.batch()
    if not ids:
        note = None if worker.claim(queue) else 'No free copy yet.'
        try:
            queue.follow_main()
        except ValueError as exc:
            note = str(exc)
        if queue.get('waiting') != note:
            with queue.db:
                queue.put('waiting', note)
        return
    tight = RunTest.memory_tight()
    if tight or not worker.claim(queue):
        reason = 'Low memory' if tight else 'No free copy'
        with queue.db:
            queue.put('waiting', reason + '. Tasks keep their place.')
        return
    if queue.get('stable'):
        try:
            queue.archive_stable()
        except (OSError, ValueError) as exc:
            # The next candidate replaces it. Losing an old binary must not stop new work.
            print('Verified candidate not archived:', exc, flush=True)
    with queue.db:
        queue.put('waiting', None)
        queue.put('stable', None)
        queue.put('active', queue.get('home'))
    queue.run(ids, worker)
    worker.finish(queue)


def serve(queue, once=False):
    from IntegrationWorker import Worker
    with exclusive(queue):
        queue.recover()
        try:
            while True:
                with queue.db:
                    queue.put('worker', [os.getpid(), time.time()])
                try:
                    tick(queue, Worker())
                except Exception as exc:
                    queue.recover()
                    with queue.db:
                        queue.put('paused', repr(exc))
                    if once:
                        raise
                if once or queue.get('stop'):
                    break
                time.sleep(5)
        finally:
            with queue.db:
                queue.put('worker', None)
                queue.put('stop', False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('status', 'serve', 'once', 'start', 'stop', 'stable', 'recover', 'refresh', 'archive', 'release'):
        commands.add_parser(action)
    new = commands.add_parser('open')
    new.add_argument('title')
    new.add_argument('--after', action='append', default=[])
    new.add_argument('--solo', action='store_true')
    sub = commands.add_parser('submit')
    sub.add_argument('id')
    sub.add_argument('plan', type=Path)
    for action in ('history', 'export', 'delivered', 'wait', 'impact'):
        cmd = commands.add_parser(action)
        cmd.add_argument('id')
        if action == 'wait':
            cmd.add_argument('--timeout', type=int, default=1800)
    args = parser.parse_args()
    owner = os.getenv('CODEX_THREAD_ID') or os.getenv('PRYORS_SESSION')
    queue = Queue()
    if args.action in ('open', 'submit', 'delivered') and not owner:
        parser.error('Set PRYORS_SESSION to a stable session identifier.')
    if args.action == 'open':
        key = queue.open(args.title, owner, args.after, args.solo)
        print(key, queue.home / 'work' / key)
    elif args.action == 'submit':
        queue.submit(args.id, owner, json.loads(args.plan.read_text(encoding='utf-8-sig')))
        print('Frozen and queued', args.id)
    elif args.action == 'delivered':
        queue.delivered(args.id, owner)
    elif args.action in ('serve', 'once'):
        serve(queue, args.action == 'once')
    elif args.action == 'stop':
        with queue.db:
            queue.put('stop', True)
        print('Stop requested after the current batch.')
    elif args.action == 'recover':
        from IntegrationWorker import abandon
        with exclusive(queue):
            queue.recover()
            abandon(queue)
            with queue.db:
                queue.put('paused', None)
                queue.put('child', None)
                queue.put('stop', False)
    elif args.action == 'status':
        queue.report()
    elif args.action == 'archive':
        with exclusive(queue):
            print(queue.archive_stable())
    elif args.action == 'release':
        with exclusive(queue):
            queue.hand_back()
    elif args.action == 'refresh':
        with exclusive(queue):
            queue.seed(refresh=True)
            print('Base updated to', queue.get('origin'))
    elif args.action == 'stable':
        from IntegrationWorker import module_hash, content_stamp, verify_lease
        stable = queue.get('stable')
        if not stable:
            raise ValueError('No verified candidate yet')
        folder = verify_lease(stable)
        if (stable['module'] != module_hash(folder)
                or stable['tree'] != digest(encode(tree(scan(folder))).encode())
                or (folder / 'Intermediate/PryorsEditor.pending').exists()):
            raise ValueError('Verified inputs changed. A new validation is required.')
        if stable['content'] != content_stamp(ROOT):
            print('Shared Content changed after the tests.', file=sys.stderr)
        print(folder / PROJECT)
    elif args.action == 'history':
        for row in queue.db.execute('SELECT * FROM events WHERE job=? ORDER BY rowid', (args.id,)):
            print(encode(dict(row)))
    elif args.action == 'impact':
        job = queue.job(args.id)
        if job['state'] == 'editing':
            delta = change(json.loads(job['base']), tree(scan(queue.home / 'work' / args.id)))
        else:
            delta = json.loads(job['delta'])
        from IntegrationWorker import impact
        print(encode(impact(ROOT, delta)))
    elif args.action == 'wait':
        end = time.monotonic() + args.timeout
        while True:
            row = queue.job(args.id)
            if row['state'] not in ('queued', 'building', 'testing') or time.monotonic() >= end or queue.get('paused'):
                print(row['state'], row['note'], queue.get('paused') or queue.get('waiting') or '')
                return 0 if row['state'] == 'accepted' else 3
            time.sleep(2)
    elif args.action == 'export':
        job = queue.job(args.id)
        if job['state'] != 'accepted':
            raise ValueError('Only accepted tasks can be exported')
        dest = queue.home / 'exports' / (args.id + '-' + uuid.uuid4().hex[:8])
        dest.mkdir(parents=True)
        base, delta = json.loads(job['base']), json.loads(job['delta'])
        for name, sha in delta.items():
            if sha:
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(queue.read(sha))
        manifest = {'before': {n: base.get(n) for n in delta}, 'after': delta, 'evidence': json.loads(job['note'])}
        (dest / 'manifest.json').write_text(encode(manifest), encoding='utf8')
        print(dest)
    if args.action in ('submit', 'start'):
        with queue.db:
            queue.put('stop', False)
        with (queue.home / 'worker.log').open('ab') as log:
            proc = subprocess.Popen([sys.executable, '-B', __file__, 'serve'], stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, cwd=ROOT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(50):
            current = queue.get('worker')
            if current and time.time() - current[1] < 30 and (current[0] == proc.pid or proc.poll() is not None):
                print('Worker', current[0])
                return 0
            time.sleep(.1)
        raise ValueError('Check worker.log and status')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(str(error))
