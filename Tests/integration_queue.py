"""Exercise the local integration service without reserving real copies or invoking Unreal."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Tools'))
import Bulk
from Integration import Queue, exclusive, tick, tree
from IntegrationWorker import Worker, abandon, verify_lease

SCRIPT = 'Tests/Scenario.ps1'
PLAN = [dict(script=SCRIPT, instances=1)]


class Fixture(Worker):
    def __init__(self):
        self.calls = []
        self.ambiguous = False

    def execute(self, command, queue, log):
        copy = verify_lease(self.lease)
        if log.name == 'build.log':
            self.calls.append(copy)
            bad = [p for p in (copy / 'Source').glob('*.cpp') if p.read_bytes() == b'BAD']
            if bad:
                # Simulate KnownErrors refusing before Bulk.start.
                name = copy / 'Source/Other.cpp' if self.ambiguous else bad[0]
                log.write_text(f'{name}(7,1): error C4456: shadowed name')
                return 6
            owner = 'ps:' + str(os.getpid())
            Bulk.update(copy, 'fake', 'start', owner=owner)
            bin_dir = copy / 'Binaries/Win64'
            bin_dir.mkdir(parents=True, exist_ok=True)
            (bin_dir / 'UnrealEditor.modules').write_text('{"Modules":{"Pryors":"UnrealEditor-Pryors.dll"}}')
            (bin_dir / 'UnrealEditor-Pryors.dll').write_bytes(b'fake')
            Bulk.update(copy, 'fake', 'success', owner=owner)
        else:
            assert 'RunTest.py' in str(command) and command[command.index('-ProjectRoot') + 1] == copy
            if '-Fail' in command:
                return 1
        log.write_text('fixture')
        return 0


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        memory = patch('RunTest.memory_tight', return_value=False)
        self.memory = memory.start()
        self.addCleanup(memory.stop)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'output', prefix='integration-test-')
        self.root = Path(self.temp.name)
        self.q = Queue(self.root)
        self.worker = Fixture()
        (self.root / 'Content').mkdir()
        raw = {'Source/Main.cpp': b'base', 'Pryors.uproject': b'{}', SCRIPT: b'param($ProjectRoot)'}
        for name, body in raw.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        with self.q.db:
            self.q.save(raw)
            self.q.put('base', tree(raw))

    def tearDown(self):
        self.q.db.close()
        for path in (self.root / 'output/copies').glob('*/Content'):
            if path.is_junction():
                os.rmdir(path)
        self.temp.cleanup()

    def task(self, name, data=b'OK', plan=PLAN):
        key = self.q.open(name, name)
        target = self.q.home / 'work' / key / 'Source' / (name + '.cpp')
        target.write_bytes(data)
        self.q.submit(key, name, plan)
        target.write_bytes(b'changed after submission')
        return key

    def test_isolate_and_rotate(self):
        good = [self.task(str(i)) for i in range(14)]
        bad = self.task('bad', b'BAD')
        tick(self.q, self.worker)
        self.assertEqual(len(self.worker.calls), 2)
        self.assertEqual(self.q.job(bad)['state'], 'fix')
        self.assertTrue(all(self.q.job(k)['state'] == 'accepted' for k in good))
        old = verify_lease(self.q.get('stable'))
        with zipfile.ZipFile(self.q.archive_stable()) as release:
            self.assertEqual(release.read('Binaries/Win64/UnrealEditor-Pryors.dll'), b'fake')
            self.assertNotIn('Source/bad.cpp', release.namelist())
        self.assertEqual((old / 'Source/0.cpp').read_bytes(), b'OK')
        self.assertFalse((old / 'Source/bad.cpp').exists())
        self.assertFalse((self.root / 'Source/0.cpp').exists())
        self.task('later')
        tick(self.q, self.worker)
        self.assertEqual(old, verify_lease(self.q.get('stable')))
        self.assertEqual(len(list(self.root.glob('output/copies/*/RESERVED.json'))), 1)

    def test_cache_and_retry(self):
        key = self.task('bad', b'BAD')
        tick(self.q, self.worker)
        path = self.q.home / 'work' / key / 'Source/bad.cpp'
        path.write_bytes(b'BAD')
        for _ in range(10):
            self.q.submit(key, 'bad', PLAN)
            tick(self.q, self.worker)
        self.assertEqual(len(self.worker.calls), 1)
        path.write_bytes(b'fixed')
        self.q.submit(key, 'bad', PLAN)
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'accepted')

    def test_ambiguous_failure(self):
        self.worker.ambiguous = True
        bad, good = self.task('one', b'BAD'), self.task('two')
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(bad)['state'], 'fix')
        self.assertEqual(self.q.job(good)['state'], 'accepted')

    def test_test_failure(self):
        good = self.task('one')
        bad = self.task('two', plan=[dict(script=SCRIPT, instances=2, args=['-Fail'])])
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(bad)['state'], 'fix')
        self.assertEqual(self.q.job(good)['state'], 'accepted')
        self.assertEqual(len(self.worker.calls), 2)

    def test_conflict(self):
        one, two = self.task('same'), self.task('same', b'other')
        tick(self.q, self.worker)
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(one)['state'], 'accepted')
        self.assertEqual(self.q.job(two)['state'], 'conflict')
        self.assertEqual(len(self.worker.calls), 1)

    def test_occupied(self):
        for n in ('1', '2', '3'):
            folder = self.root / 'output/copies' / n
            folder.mkdir(parents=True)
            (folder / 'RESERVED.json').write_text('busy')
        key = self.task('wait')
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'queued')
        with self.q.db:
            self.q.db.execute('UPDATE jobs SET stamp=?', (time.time() - 1900,))
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'queued')
        self.assertFalse(self.worker.calls)
        self.assertTrue(all(p.read_text() == 'busy' for p in self.root.glob('output/copies/*/RESERVED.json')))
        (self.root / 'output/copies/2/RESERVED.json').unlink()
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'accepted')

    def test_compile_only(self):
        key = self.task('one', plan=[])
        tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'accepted')
        self.assertEqual(len(self.worker.calls), 1)

    def test_follow_main(self):
        git = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                                         '-c', 'core.autocrlf=false', *a], cwd=self.root, check=True, capture_output=True)
        git('init', '-b', 'main')
        (self.root / 'Config').mkdir()
        (self.root / 'Config/x.ini').write_bytes(b'x')
        git('add', 'Source', 'Config', 'Tests', 'Pryors.uproject')
        git('commit', '-m', 'one')
        with self.q.db:
            self.q.put('base', None)
        self.q.seed()
        key = self.task('one')
        tick(self.q, self.worker)
        # Main takes the task in a changed form, and an unrelated file moves on.
        (self.root / 'Source/one.cpp').write_bytes(b'amended')
        (self.root / 'Source/Main.cpp').write_bytes(b'newer')
        git('add', 'Source')
        git('commit', '-m', 'two')
        tick(self.q, self.worker)
        self.assertIn('Conflicting', self.q.get('waiting'))
        self.assertIsNone(self.q.get('paused'))
        self.q.delivered(key, 'one')
        tick(self.q, self.worker)
        self.assertIsNone(self.q.get('waiting'))
        work = self.q.home / 'work' / self.q.open('next', 'next') / 'Source'
        self.assertEqual((work / 'one.cpp').read_bytes(), b'amended')
        self.assertEqual((work / 'Main.cpp').read_bytes(), b'newer')

    def test_low_memory(self):
        key = self.task('slow')
        self.memory.return_value = True
        tick(self.q, self.worker)
        self.assertIn('Low memory', self.q.get('waiting'))
        self.assertEqual(self.q.job(key)['state'], 'queued')
        self.assertFalse(self.worker.calls)

    def test_cache_context(self):
        import KnownErrors
        store = self.root / 'errors'
        store.mkdir()
        source = self.root / 'Source/Main.cpp'
        sources = KnownErrors.Sources(self.root / 'Pryors.uproject')
        stale = {'when':time.time(), 'file':'Main.cpp', 'digest':sources.digest(source)}
        (store / 'old.json').write_text(json.dumps(stale))
        self.assertFalse(list(KnownErrors.matching(sources, store)))
        log = self.root / 'single.log'
        failure = f" Compile [x64] Main.cpp: Exited with error code 2 .\n{source}(7,1): error C4456: shadowed name\n"
        started = int((time.time()+62135596810)*1e7)
        log.write_text('Command line: -SingleFile=Main.cpp\n' + failure)
        KnownErrors.record(sources, store, log, started)
        self.assertFalse(list(KnownErrors.matching(sources, store)))
        log.write_text(failure)
        KnownErrors.record(sources, store, log, started)
        self.assertEqual(len(list(KnownErrors.matching(sources, store))), 1)

    def test_refusal_protects_active_work(self):
        Bulk.update(self.root, 'ready-task', 'edit')
        Bulk.update(self.root, 'ready-task', 'ready')
        Bulk.update(self.root, 'observer', 'start', owner='live:observer')
        Bulk.update(self.root, 'observer', 'rejected')
        Bulk.update(self.root, 'observer', 'success', owner='live:observer')
        self.assertEqual(Bulk.wait(self.root, 'ready-task', 0), 0)

    def test_cli(self):
        # Use the real worker, PowerShell and RunTest with an isolated slot folder.
        tools = self.root / 'Tools'
        tools.mkdir()
        for name in ('Integration','IntegrationWorker','Copies','Bulk','RunTest'):
            shutil.copyfile(ROOT / f'Tools/{name}.py', tools / f'{name}.py')
        (tools / 'Build.ps1').write_text("""
param([string]$Project)
$ErrorActionPreference='Stop'
$folder=Split-Path -Parent $Project
python -B Tools/Bulk.py start --pid $PID --root $folder
if ($LASTEXITCODE) { exit 1 }
$bin=New-Item -ItemType Directory -Force -Path "$folder/Binaries/Win64"
Set-Content "$bin/UnrealEditor.modules" '{"Modules":{"Pryors":"UnrealEditor-Pryors.dll"}}' -Encoding ASCII
Set-Content "$bin/UnrealEditor-Pryors.dll" 'fixture'
python -B Tools/Bulk.py success --pid $PID --root $folder
exit $LASTEXITCODE
""")
        (tools / 'RunTest.py').rename(tools / 'FixtureQueue.py')
        (tools / 'RunTest.py').write_text(
            "from FixtureQueue import *\n"
            "def memory_tight(): return False\n"
            "if __name__ == '__main__':\n"
            "    sys.argv[1:1] = ['--no-scan','--folder',str(ROOT/'fixture-slots')]\n"
            "    sys.exit(main())\n")
        cli = [sys.executable, '-B', tools / 'Integration.py']
        key = self.task('cli')
        proc = subprocess.Popen([*cli, 'serve'], cwd=self.root)
        try:
            subprocess.run([*cli, 'wait', key, '--timeout', '35'], cwd=self.root, check=True, timeout=45)
            for args in (['stable'], ['history', key], ['export', key]):
                subprocess.run([*cli, *args], cwd=self.root, check=True, stdout=subprocess.PIPE)
        finally:
            subprocess.run([*cli, 'stop'], cwd=self.root, check=True)
            proc.wait(timeout=20)
        self.assertEqual(self.q.job(key)['state'], 'accepted')

    def test_shared_content_moves(self):
        key = self.task('one')
        execute = self.worker.execute
        def saving(command, queue, log):
            code = execute(command, queue, log)
            (self.root / 'Content/Other.uasset').write_bytes(log.name.encode())
            return code
        with patch.object(self.worker, 'execute', saving):
            tick(self.q, self.worker)
        self.assertEqual(self.q.job(key)['state'], 'accepted')
        self.assertTrue(self.q.get('stable')['drift'])

    def test_recover(self):
        key = self.task('closed')
        self.worker.claim(self.q)
        with self.q.db:
            self.q.put('active', self.q.get('home'))
            self.q.mark([key], 'building', 'interrupted')
        self.q.db.close()
        self.q = Queue(self.root)
        self.q.recover()
        self.assertEqual(self.q.job(key)['state'], 'blocked')
        self.assertTrue(self.q.get('paused'))
        abandon(self.q)
        self.assertIsNone(self.q.get('active'))
        verify_lease(self.q.get('home'))
        self.q.hand_back()
        self.assertFalse(list(self.root.glob('output/copies/*/RESERVED.json')))

    def test_lock(self):
        with exclusive(self.q):
            with self.assertRaises(ValueError), exclusive(self.q):
                self.fail('Duplicate workers')

    def test_real_main_snapshot(self):
        # Read only the real repository's committed revision, no real queue or leases.
        with self.q.db:
            self.q.put('base', None)
        self.q.root = ROOT
        self.q.seed()
        key = self.q.open('snapshot', 'fixture')
        self.assertTrue((self.q.home / 'work' / key / 'Source/Pryors/Pryors.Build.cs').is_file())
        self.assertFalse((self.q.home / 'work' / key / 'Content').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
