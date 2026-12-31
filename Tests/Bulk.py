from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
(root / "output").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=root / "output", prefix="bulk-") as work:
    def run(key, action, ok=True):
        result = subprocess.run([sys.executable, root / "Tools/Bulk.py", action,
                                 "--root", work, "--session", str(key)],
                                capture_output=True, text=True)
        assert result.returncode == (0 if ok else 2), result
        return result.stdout

    wait_args = [sys.executable, "-B", root / "Tools/Bulk.py", "wait", "--root", work, "--session", "0"]

    def check_wait(expected, message):
        result = subprocess.run([*wait_args, "--timeout", "0"], capture_output=True, text=True)
        assert result.returncode == expected and message in result.stdout, result

    check_wait(0, "IDLE")
    run("p", "preview")
    assert "NORMAL" in run(0, "edit")
    with ThreadPoolExecutor(8) as pool:
        assert all("BULK" in r for r in pool.map(lambda i: run(i, "edit"), range(1, 8)))
        results = list(pool.map(lambda i: run(i, "ready"), range(8)))
    assert sum("COORDINATOR" in r for r in results) == 1
    check_wait(3, "PENDING")
    run("c", "live")
    assert "8 pending sessions" in run("c", "status")
    check_wait(3, "PENDING")
    run("other", "edit", False)
    run("other", "success", False)
    run("c", "failure")
    check_wait(1, "FIX")
    assert run("c", "status").count(" fix ") == 8
    assert "NORMAL" in run(0, "edit")
    assert "COORDINATOR" in run(0, "ready")
    run(0, "live")
    with subprocess.Popen(wait_args, stdout=subprocess.PIPE, text=True) as observer:
        try:
            assert "in progress" in observer.stdout.readline()
            run(0, "success")
            output, _ = observer.communicate(timeout=30)
            assert observer.returncode == 0 and "TEST" in output, output
        finally:
            if observer.poll() is None:
                observer.kill()
    assert run(0, "status").count(" test ") == 8
    run(0, "validated")
    run(0, "leave")
    check_wait(0, "IDLE")
    assert "NORMAL" in run("c", "status")
    print("Bulk checks passed.")
