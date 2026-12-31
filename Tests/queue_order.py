"""Exercise queue order across a build of a separate project copy."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Tools'))
import Bulk
import RunTest


def check(work):
    copy = work / 'copy'
    probe = copy / 'Tests' / 'probe.py'
    probe.parent.mkdir(parents=True)
    (copy / 'Pryors.uproject').touch()
    queue = work / 'queue'
    assert RunTest.editor_root(['python', '-B', str(probe)]) == copy
    assert RunTest.editor_root([str(probe), '-Executable', 'Pryors.exe']) is None
    assert RunTest.editor_root(['Tests/FirstEntry.ps1', str(probe)]) == ROOT
    seen = []
    owner = f'ps:{os.getpid()}'

    def interrupt_once(_owners):
        seen.append(next(queue.glob('*.json')).name)
        if len(seen) == 1:
            assert Bulk.update(copy, 'probe', 'start', owner=owner) == 0
            assert RunTest.editor_building(copy)
        return 0

    def finish_build(_seconds):
        assert not list(queue.glob('*.json'))
        assert Bulk.update(copy, 'probe', 'success', owner=owner) == 0

    with patch.dict(os.environ, {'PRYORS_IN_QUEUE': ''}), \
            patch.object(sys, 'argv', ['RunTest.py', '--folder', str(queue), '--', 'python', str(probe)]), \
            patch.object(RunTest, 'outside', interrupt_once), \
            patch.object(RunTest.time, 'sleep', finish_build), \
            patch.object(RunTest.subprocess, 'call', return_value=0) as launch:
        assert RunTest.main() == 0
        assert len(seen) == 2 and seen[0] == seen[1], seen
        launch.assert_called_once()


if __name__ == '__main__':
    (ROOT / 'output').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'output', prefix='queue-order-') as folder:
        check(Path(folder))
    print('Queue order checks passed.')
