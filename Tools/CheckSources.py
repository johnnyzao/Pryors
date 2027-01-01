"""Read the last successful per-file action. Never run the build tool."""
import ctypes, hashlib, threading
import json, os, re, subprocess, sys, time
from pathlib import Path
import psutil

CL = Path("C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/cl.exe")
DROP = ("/Fo", "/Fd", "/sourceDependencies", "/experimental:log")
DIAG = re.compile(r'^(.+?)\(\d+(?:,\d+)?\): error C(2059|2065|2039|2143|2146|2166|2440|2511|2660|2661|2664|2672|3861): ')
LIMIT = 6

def stamp(p):
    return p.stat().st_mtime_ns

def snapshot(root):
    return {p: stamp(p) for p in (root/'Source').rglob('*')
            if p.suffix.lower() in ('.h','.hpp','.cpp','.inl','.cs','.inc')}

def reflected(h, inc, modified):
    data = h.read_bytes()
    if not re.search(rb'\.generated\.h|\bU(?:CLASS|PROPERTY|STRUCT|FUNCTION|ENUM|INTERFACE)\s*\(', data):
        return False
    name = h.stem.lower()+'.generated.h'
    generated = [p for p in inc if p.name.lower()==name]
    return len(generated)!=1 or stamp(generated[0]) < modified

def action(root, src, files, rules):
    base = root/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors'
    obj, dep, rsp = [base/(src.name+s) for s in ('.obj','.dep.json','.obj.rsp')]
    shared = base/'Pryors.Shared.rsp'
    if src.name.lower().startswith(('module.', 'unity.')) or src.name.endswith('.gen.cpp'):
        return
    built = stamp(obj)
    # UBT reuses unchanged response files. Require a matching object and bound their age.
    if time.time()-rsp.stat().st_mtime > 14*86400:
        return
    if rules > built or abs(stamp(dep)-built)>10_000_000_000:
        return
    record = json.loads(dep.read_bytes())['Data']
    pch = Path(record['PCH'])
    if Path(record['Source'])!=src or root not in pch.parents:
        return
    prefix = str(root/'Source').lower()+'\\'
    local = [Path(i) for i in record['Includes'] if i.lower().startswith(prefix)]
    edits = [h for h in local if files[h]>built]
    if not edits and files[src]<=built:
        return
    inc = [Path(i) for i in record['Includes'] if i.lower().endswith('.generated.h')]
    if any(reflected(h,inc,files[h]) for h in edits):
        return
    forced = base/'Definitions.Pryors.h'
    header = pch.with_suffix('')
    inputs = [root/"Pryors.uproject",obj,dep,rsp,shared,pch,forced,header,CL]+inc
    times = {p:stamp(p) for p in inputs}
    if max(t for p,t in times.items() if p!=dep)>built:
        return
    lines = rsp.read_text(encoding='utf-8-sig').splitlines()
    expected = [f'"{src.as_posix()}"', f'@"{shared.as_posix()}"',
                f'/FI"{header.as_posix()}"', f'/FI"{forced.as_posix()}"',
                f'/Yu"{header.as_posix()}"', f'/Fp"{pch.as_posix()}"']
    if [x.lower() for x in lines[:6]]!=[x.lower() for x in expected]:
        return
    if f'/Fo"{obj.as_posix()}"' not in lines or any(
            not x.startswith(DROP) and x not in ('/nologo','/TP','/GR-','/std:c++20','/wd5054')
            for x in lines[6:]):
        return
    return dict(src=src, local=[src]+local+[p for p in files if p.suffix==".cs"], edits=edits, direct=files[src]>built, times=times,
                flags=[x for x in lines[1:] if not x.startswith(DROP)]+['/Zs'])

def select(root, deadline=None, ticket=None):
    files = snapshot(root)
    rules = max(stamp(root/'Pryors.uproject'),max(t for p,t in files.items() if p.suffix=='.cs'))
    shared = root/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors/Pryors.Shared.rsp'
    options = shared.read_text(encoding='utf-8-sig').splitlines()
    if not any(CL.parents[3].as_posix().lower()+'/include"' in x.lower() for x in options):
        return files,[]
    if any(x.startswith(('@','/MP','/Yc','/Fa','/Fi','/FR','/P')+DROP) for x in options):
        return files,[]
    jobs = []
    for src in files:
        if deadline and (time.monotonic()>=deadline or (ticket and not ticket.exists())):
            return files,[]
        if src.suffix!='.cpp':
            continue
        try:
            job = action(root,src,files,rules)
            if job:
                jobs.append(job)
        except (OSError,ValueError,TypeError,KeyError):
            continue
    jobs.sort(key=lambda j:(j['direct'],max(files[h] for h in [j['src']]+j['edits'])),reverse=True)
    # Cover distinct changed headers before spending remaining slots on more readers.
    seen,first,rest = set(),[],[]
    for job in jobs:
        if seen.issuperset(job['edits']):
            rest.append(job)
        else:
            first.append(job)
        seen.update(job['edits'])
    if first:
        jobs = [jobs[0]]+[j for j in first+rest if j is not jobs[0]]
    return files,jobs

def available():
    return psutil.virtual_memory().available/2**30

def supervise(owner, ticket):
    # A private Windows job closes with this process, including on a crash.
    kernel = ctypes.WinDLL("kernel32")
    kernel.CreateJobObjectW.restype = ctypes.c_void_p
    job = ctypes.c_void_p(kernel.CreateJobObjectW(None, None))
    limits = ctypes.create_string_buffer(144)  # x64 JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000  # KILL_ON_JOB_CLOSE
    if (ctypes.sizeof(ctypes.c_void_p)!=8 or not job or
        not kernel.SetInformationJobObject(job, 9, limits, len(limits)) or
        not kernel.AssignProcessToJobObject(job, ctypes.c_void_p(-1))):
        sys.exit(0)
    parent = psutil.Process(owner)
    if os.getppid()!=owner:
        sys.exit(0)
    def watch():
        end = time.monotonic()+54
        try:
            while time.monotonic()<end and parent.is_running() and ticket.exists() and available()>4.25:
                time.sleep(.1)
        finally:
            os._exit(0)
    threading.Thread(target=watch,daemon=True).start()

def fingerprint(job):
    # Include source bytes as well as action metadata. Never cache an interrupted run.
    digest = hashlib.sha256(Path(__file__).read_bytes())
    for path in job['local']+list(job['times']):
        digest.update(str((path,stamp(path),path.stat().st_size)).encode())
        if path.suffix.lower() not in ('.obj','.pch'):
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()

def main():
    deadline = time.monotonic()+53
    project,ticket,engine = map(Path,sys.argv[1:4])
    if available()<4.5 or project.name!='Pryors.uproject':
        return 0
    supervise(int(sys.argv[4]),ticket)
    root = project.parent
    state = root/'Intermediate/BuildQueue/Checks'
    state.mkdir(parents=True,exist_ok=True)
    files,jobs = select(root,deadline=deadline,ticket=ticket)
    if len(jobs)>LIMIT:
        print('Skipped (cap):', ', '.join(j['src'].name for j in jobs[LIMIT:]))
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('CL','_CL_')}
    env.update(TEMP=str(state),TMP=str(state))
    for index,job in enumerate(jobs[:LIMIT]):
        src = job['src']
        cache = state/(src.name+'.json')
        if any(stamp(p)!=files[p] for p in job['local']) or any(stamp(p)!=t for p,t in job['times'].items()):
            continue
        key = fingerprint(job)
        if cache.exists():
            saved = json.loads(cache.read_bytes())
            if saved['key']==key:
                if saved['error']:
                    print(saved['error'])
                    return 23
                continue
        # One compiler of low priority beside the running build, only with memory to spare.
        while available()<8:
            if time.monotonic()>=deadline:
                break
            time.sleep(.2)
        if time.monotonic()>=deadline:
            print('Skipped (time):', ', '.join(j['src'].name for j in jobs[index:LIMIT]))
            return 0
        rsp = state/'Check.rsp'
        rsp.write_text('\n'.join([f'"{src.as_posix()}"']+job['flags'])+'\n')
        proc = subprocess.run([CL,'@'+str(rsp)],cwd=engine/'Source',env=env,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=max(.1,deadline-time.monotonic()),
            creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS|subprocess.CREATE_NO_WINDOW)
        error = ''
        if proc.returncode:
            lines = proc.stdout.decode('oem','replace').splitlines()
            error = next((s for s in lines if 'error ' in s), '')
            match = DIAG.match(error)
            if proc.returncode!=2 or not match or Path(match[1]) not in [src]+job['edits']:
                continue
        if key!=fingerprint(job):
            continue
        temp = cache.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(key=key,error=error)))
        temp.replace(cache)
        if error:
            print(error)
            return 23
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
