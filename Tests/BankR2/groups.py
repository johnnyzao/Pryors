"""Run a four- or eight-client R2 crossing in a reserved Development copy."""
from pathlib import Path
import argparse, sys, subprocess, time, hashlib, os, json, ctypes, tempfile
import socket, threading, select, heapq, random
project = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('copy', choices=['1', '2', '3'])
parser.add_argument('clients', type=int, choices=[4, 8])
parser.add_argument('profile', choices=['clean', 'loss'])
options = parser.parse_args()
root = project / 'output/copies' / options.copy
if not (root / 'RESERVED.json').is_file():
    raise SystemExit('Reserve a project copy first')
sys.path.insert(0, str(project / 'Tests'))
from pryors_editor import launch_game
n = options.clients
port = 19430 + n * 20
out = Path(tempfile.mkdtemp(prefix=f'r2-{n}-{options.profile}-', dir=project / 'output'))
print(out, flush=True)
exe = Path(os.environ.get('UE_ROOT') or Path.home() / 'Epic Games/UE_5.9') / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
level = 'R2PortoLocalTestZone'
mapfile = root / 'Content/Developers/tiago/PortoBank' / (level + '.umap')
digest = hashlib.sha256(mapfile.read_bytes()).hexdigest()
lag, loss = (0.05, 0.02) if options.profile == 'loss' else (0.0, 0.0)
loop = '127.0.0.1'
server = (loop, port)
ends = {}
addresses = {}
stop = threading.Event()
for i in range(n):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((loop, port + 30 + i))
    s.setblocking(False)
    ends[s] = i
(out / 'config.json').write_text(json.dumps(dict(server=server, delay_ms=lag * 1000, loss=loss, seed=946, peers=n, ports=[s.getsockname() for s in ends])))

def pump():
    q = []
    rng = random.Random(946)
    count = 0
    with (out / 'delay.csv').open('w', buffering=65536) as f:
        f.write('unix_ms,client,direction,discarded,delay_ms\n')
        while not stop.is_set():
            now = time.perf_counter()
            while q and q[0][0] <= now:
                due, _, s, target, payload, t, stamp, way = heapq.heappop(q)
                s.sendto(payload, target)
                f.write(f'{stamp},{ends[s]},{way},0,{(time.perf_counter() - t) * 1000:.3f}\n')
            for s in select.select(list(ends), [], [], max(0, min(0.005, q[0][0] - now)) if q else 0.005)[0]:
                try:
                    payload, addr = s.recvfrom(65535)
                except (ConnectionResetError, BlockingIOError):
                    continue
                if addr[0] != loop:
                    continue
                if addr == server:
                    if s not in addresses:
                        continue
                    target = addresses[s]
                    way = 'down'
                else:
                    if addresses.setdefault(s, addr) != addr:
                        continue
                    target = server
                    way = 'up'
                stamp = time.time_ns() // 1000000
                t = time.perf_counter()
                if rng.random() < loss:
                    f.write(f'{stamp},{ends[s]},{way},1,\n')
                else:
                    count += 1
                    heapq.heappush(q, (t + lag, count, s, target, payload, t, stamp, way))
thread = threading.Thread(target=pump, daemon=True)
ctypes.windll.winmm.timeBeginPeriod(1)
thread.start()
(out / 'map.txt').write_text(level + ' ' + digest)
jobs = {}

def run(name, travel, *extra):
    args = [str(exe), str(root / 'Pryors.uproject'), travel, *extra, '-NullRHI', '-NoBots', '-NoSound', '-noSplash', '-nop4', '-NoLiveCoding', '-unattended', '-NoSteam', '-NoAnalytics', '-NoCrashDialog', '-forcelogflush', '-multiprocess', '-NoSaveConfig', '-NoAssetRegistryCacheWrite', f'-ModelContextProtocolPort={port + 1 + len(jobs)}', f'-UserDir={out / name}', f"-abslog={out / (name + '.log')}", '-R2NetCross', f'-R2Peers={n}', '-ExecCmds=t.MaxFPS 35', '-corelimit=3', '-NoVSync']
    jobs[name] = launch_game(args, allow_copy=True, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    print(name, jobs[name].pid, flush=True)

def tail(name):
    p = out / (name + '.log')
    if not p.exists():
        return ''
    with p.open('rb') as f:
        f.seek(max(0, p.stat().st_size - 150000))
        return f.read().decode(errors='replace')

def wait_for(match, deadline):
    end = time.monotonic() + deadline
    while time.monotonic() < end:
        if 'Join failure:' in tail('server'):
            raise RuntimeError('Join failure')
        if match():
            return
        for k, v in jobs.items():
            if v.poll() is not None:
                raise RuntimeError(k + ' exited')
        time.sleep(1)
    raise RuntimeError('timeout')
try:
    run('server', '/Game/Developers/Tiago/PortoBank/' + level + '?Admin?Parque', '-server', f'-port={port}', '-MULTIHOME=127.0.0.1')
    wait_for(lambda: 'R2NET CONNECTIONS' in tail('server'), 300)
    for i in range(n):
        for attempt in range(60):
            info = (ctypes.c_ulonglong * 8)()
            info[0] = 64
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):
                raise ctypes.WinError()
            if info[4] > 3100 * 1024 ** 2:
                break
            time.sleep(2)
        else:
            raise RuntimeError('Insufficient memory for another client')
        run('client' + str(i), f'127.0.0.1:{port + 30 + i}?Profile={i % 2}?Name=R2P{i}', '-game')
    wait_for(lambda: 'R2NET DONE' in tail('server'), 220)
    if hashlib.sha256(mapfile.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Map changed during the test')
    if not thread.is_alive():
        raise RuntimeError('Delay relay failed')
    time.sleep(1.0)
    print('Server complete', flush=True)
finally:
    stop.set()
    thread.join(3)
    ctypes.windll.winmm.timeEndPeriod(1)
    for k, v in reversed(list(jobs.items())):
        if v.poll() is None:
            v.terminate()
    for v in jobs.values():
        v.wait(timeout=20)
subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('groups_check.py')), str(out), str(n)], check=True)
subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('groups_metrics.py')), str(out)], check=True)
