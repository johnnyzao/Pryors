"""Keep Python's Popen handles while sharing the Pryors build/startup gate."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def editor_gate(root):
    name = r"Local\PryorsEditorStartup"
    if not (root / ".git").exists() or re.search(r"\\output\\copies\\[123]$", str(root), re.I):
        # Match Tools/EditorGate.ps1 in isolated copies.
        name += "-" + hashlib.sha256(str(root).lower().encode()).digest().hex("-").upper()
    return name


@contextmanager
def startup_gate(root=ROOT):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.ReleaseMutex.argtypes = kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateMutexW(None, False, editor_gate(root))
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # An abandoned mutex also transfers ownership. Recheck the manifest.
        if kernel.WaitForSingleObject(handle, 0xFFFFFFFF) not in (0, 0x80):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield
        finally:
            kernel.ReleaseMutex(handle)
    finally:
        kernel.CloseHandle(handle)


def powershell(script):
    return subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
         "$ErrorActionPreference='Stop'; " + script],
        cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
    )


def ps_path(path):
    return "'" + str(path).replace("'", "''") + "'"


def confirm_module(pid, dll):
    # The validated basename is supplied by Wait-PryorsModule.ps1.
    timeout = 360 if os.environ.get("PRYORS_QA_DIR") else 120
    powershell(f"""
        $target = (Get-Item -LiteralPath {ps_path(dll)}).FullName
        $p = Get-Process -Id {pid}
        $timer = [Diagnostics.Stopwatch]::StartNew()
        while (!$p.HasExited) {{
            $p.Refresh()
            if ($p.Modules.FileName -contains $target) {{ exit 0 }}
            if ($timer.Elapsed.TotalSeconds -ge {timeout}) {{ throw "Timeout loading $target" }}
            Start-Sleep -Milliseconds 250
        }}
        throw "Unreal exited before loading $target"
    """)


def launch_game(args, *, allow_copy=False, **options):
    binary = Path(args[0]).name.lower()
    if binary == "pryors.exe" and not any(str(arg).lower().endswith(".uproject") for arg in args):
        return subprocess.Popen(args, **options)  # Standalone package
    if binary not in ("unrealeditor.exe", "unrealeditor-cmd.exe") or any(
        str(arg).lower() in ("-debug", "-debuggame") for arg in args
    ):
        raise ValueError("Pryors requires the Development editor")
    project = Path(args[1]).resolve() if len(args) > 1 else None
    if project != ROOT / "Pryors.uproject":
        copies = ROOT / "output/copies"
        if not allow_copy or project not in {copies / n / "Pryors.uproject" for n in ("1", "2", "3")}:
            raise ValueError("Expected this checkout or a fixed project copy")
    root = project.parent
    check = f"& ./Tools/Wait-PryorsModule.ps1 -ProjectRoot {ps_path(root)}"
    powershell(check + " -WaitOnly")
    with startup_gate(root):
        name = powershell(f"({check}).Name").splitlines()[-1].decode("ascii")
        if not re.fullmatch(r"UnrealEditor-Pryors(?:-[0-9]+)?\.dll", name, re.I):
            raise RuntimeError("Unexpected Development module name")
        dll = root / "Binaries/Win64" / name
        proc = subprocess.Popen([args[0], str(project), *args[2:]], **options)
        try:
            confirm_module(proc.pid, dll)
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            raise
        proc.pryors_module = dll
        return proc


def run_game(args, *, timeout, check=False, **options):
    """Synchronous equivalent of launch_game for probes with a deadline."""
    with launch_game(args, **options) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        result = subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)
        if check:
            result.check_returncode()
        return result
