"""Reproduce the editor build and test slot contention without starting Unreal."""
from argparse import Namespace
import os
from unittest.mock import patch
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Tools'))
import RunTest


def wait_for(predicate, process):
    deadline = time.monotonic() + 40
    while not predicate():
        assert process.poll() is None, process.returncode
        assert time.monotonic() < deadline, 'Timed out waiting for the queue'
        time.sleep(0.1)


def check(work):
    queue = work / 'queue'
    copy = work / 'copy'
    marker = copy / 'Intermediate' / 'PryorsEditor.pending'
    marker.parent.mkdir(parents=True)
    (copy / 'Pryors.uproject').touch()
    probe = copy / 'Tests' / 'probe.py'
    probe.parent.mkdir()
    assert RunTest.editor_root(['python', '-B', str(probe)]) == copy
    assert RunTest.editor_root([str(probe), '-Executable', 'Pryors.exe']) is None
    assert RunTest.editor_root(['Tests/FirstEntry.ps1', str(probe)]) == ROOT
    assert RunTest.editor_root(['Tests/FirstEntry.ps1']) == ROOT
    assert RunTest.editor_root(['Tests/AlphaNet.ps1', '-Executable', 'Pryors.exe']) is None
    assert RunTest.editor_root(['UnrealEditor-Cmd.exe', 'WeaponLab.uproject']) is None
    assert RunTest.editor_root(['UnrealEditor.exe', str(copy / 'Pryors.uproject')]) == copy
    args = Namespace(n=1, limit=4, exclusive=True, folder=queue, builds=queue, no_scan=False)

    def start_build(_owners):
        marker.write_text(str(os.getpid()))
        return 0

    # Start a build after the ticket exists, during the final process scan.
    with patch.object(RunTest, 'outside', start_build):
        assert RunTest.queued(args, ['must-not-start.exe'], copy) is None
    assert not list(queue.glob('*.json'))
    # A rebuild releases the reservation but must not send the same caller to the back.
    seen = []
    def interrupt_once(_owners):
        seen.append(next(queue.glob('*.json')).name)
        if len(seen) == 1:
            marker.write_text(str(os.getpid()))
        return 0

    def finish_build(_seconds):
        assert not list(queue.glob('*.json'))
        marker.unlink()

    marker.unlink()
    with patch.dict(os.environ, {'PRYORS_IN_QUEUE': ''}), \
            patch.object(sys, 'argv', ['RunTest.py', '--folder', str(queue), '--', 'python', str(probe)]), \
            patch.object(RunTest, 'outside', interrupt_once), \
            patch.object(RunTest.time, 'sleep', finish_build), \
            patch.object(RunTest.subprocess, 'call', return_value=0) as launch:
        assert RunTest.main() == 0
        assert len(seen) == 2 and seen[0] == seen[1], seen
        launch.assert_called_once()
    marker.write_text(str(os.getpid()))
    args.exclusive = False
    # With one other test, wait for memory to recover or for the other test to finish.
    for outside, pressure in [([1, 1], [True, False]), ([1, 0], [True])]:
        with patch.object(RunTest, 'outside', side_effect=outside), \
                patch.object(RunTest, 'memory_tight', side_effect=pressure), \
                patch.object(RunTest.time, 'sleep') as pause, \
                patch.object(RunTest.subprocess, 'call', return_value=7) as launch:
            assert RunTest.queued(args, ['fake.exe'], None) == 7
            pause.assert_called_once()
            launch.assert_called_once()
            assert not list(queue.glob('*.json'))
    assert RunTest.editor_building(copy)
    os.utime(marker, (1, 1))
    assert not RunTest.editor_building(copy), 'Reused process ID blocked the queue'
    marker.write_text(str(os.getpid()))
    assert not RunTest.editor_building(work)
    env = {k: v for k, v in os.environ.items() if k != 'PRYORS_IN_QUEUE'}
    base = [sys.executable, '-B', ROOT / 'Tools/RunTest.py', '--folder', queue,
            '--no-scan', '--exclusive']
    output = work / 'editor.txt'
    log = work / 'wait.log'
    with log.open('w') as stream:
        editor = subprocess.Popen([*base, '--editor-root', copy, '--', sys.executable, '-c',
                                   'import pathlib,sys; pathlib.Path(sys.argv[1]).touch()', output],
                                  env=env, stdout=stream)
    try:
        wait_for(lambda: 'before reserving' in log.read_text(), editor)
        assert not list(queue.glob('*.json')), 'An unavailable editor occupied the queue'
        package = subprocess.run([*base, '--standalone', '--', sys.executable, '-c',
                                  'import sys; sys.exit(7)'], env=env, timeout=40)
        assert package.returncode == 7 and not output.exists()
        marker.unlink()
        assert editor.wait(timeout=40) == 0 and output.exists()
        marker.write_text(str(editor.pid))
        assert not RunTest.editor_building(copy), 'Failed build kept a dead owner'
    finally:
        if editor.poll() is None:
            editor.kill()
            editor.wait()


if __name__ == '__main__':
    (ROOT / 'output').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'output', prefix='queue-editor-') as folder:
        check(Path(folder))
    print('Editor queue checks passed.')
