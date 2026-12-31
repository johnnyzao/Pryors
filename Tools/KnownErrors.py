"""Remembers which source files failed to compile, so another copy with the same files does not fail again.

    python Tools/KnownErrors.py record --project <uproject> --store <folder> --log <build log> --started <UTC ticks>
    python Tools/KnownErrors.py check  --project <uproject> --store <folder>      exit 3 when it would fail
    python Tools/KnownErrors.py clear  --project <uproject> --store <folder>      after a build that passed
    python Tools/KnownErrors.py first  --project <uproject> --store <folder>      the few files to compile before the rest

Every .cpp compiles on its own (bUseUnity is false). Its result depends on itself, the project headers
it includes and the build rules, so the same contents always give the same error.
"""
import argparse, hashlib, json, re, sys, time
from pathlib import Path

KEEP_HOURS = 24
FIRST_FROM, FIRST_MOST = 40, 24
INCLUDE = re.compile(rb'^[ \t]*#[ \t]*include[ \t]*["<]([^">]+)[">]', re.M)
FAILED = re.compile(r'Compile \[x64\] (\S+\.cpp): Exited with error code 2 ')
ERROR = re.compile(r'^\s*(.+?\.(?:cpp|h|inl))\(\d+(?:,\d+)?\): (?:fatal )?error (C\d+): ')
# The compiler itself broke or ran out of memory. The next try may pass.
PASSING = {'C1001', 'C1002', 'C1060', 'C1063', 'C1069', 'C1076', 'C1083', 'C1090', 'C1102', 'C1201', 'C3859'}


class Sources:
    def __init__(self, project):
        self.root = project.parent / 'Source'
        self.names, self.data = {}, {}
        for path in sorted(self.root.rglob('*')):
            if path.suffix in ('.cpp', '.h', '.inl', '.cs') and path.is_file():
                self.names.setdefault(path.name.lower(), []).append(path)

    def read(self, path):
        if path not in self.data:
            raw = path.read_bytes().replace(b'\r\n', b'\n')
            self.data[path] = hashlib.sha1(raw).hexdigest(), [Path(m.decode('utf-8', 'replace')).name.lower() for m in INCLUDE.findall(raw)]
        return self.data[path]

    def needs(self, path):
        found = {p for name, paths in self.names.items() if name.endswith('.cs') for p in paths}
        ahead = [path]
        while ahead:
            now = ahead.pop()
            if now not in found:
                found.add(now)
                ahead += [p for name in self.read(now)[1] for p in self.names.get(name, ())]
        return found

    def digest(self, path):
        lines = sorted(f'{p.relative_to(self.root).as_posix()} {self.read(p)[0]}' for p in self.needs(path))
        return hashlib.sha1('\n'.join(lines).encode()).hexdigest()


def records(store):
    for path in sorted(store.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if time.time() - data['when'] > KEEP_HOURS * 3600:
                path.unlink(missing_ok=True)
                continue
        except (OSError, ValueError, KeyError):
            continue
        yield path, data


def matching(sources, store):
    for path, data in records(store):
        file = sources.root / data['file']
        if file.is_file() and sources.digest(file) == data['digest']:
            yield path, data


def record(sources, store, log, started):
    text = log.read_text(encoding='utf-8', errors='replace')
    # .NET ticks to Unix time.
    begun = started / 1e7 - 62135596800
    lines, current = {}, None
    found = [(m.group(1), m.group(2), line.strip()) for line in text.splitlines() if (m := ERROR.match(line))]
    for name in dict.fromkeys(FAILED.findall(text)):
        for file in sources.names.get(name.lower(), ()):
            needs = sources.needs(file)
            # An error can point at a header, so any file this one reads counts.
            own = {str(p).lower() for p in needs}
            errors = [(code, line) for where, code, line in found if str(Path(where)).lower() in own]
            if not errors or any(code in PASSING for code, _ in errors):
                continue
            if any(p.stat().st_mtime >= begun for p in needs):
                continue  # Edited during the build: what failed is no longer here.
            digest = sources.digest(file)
            store.mkdir(parents=True, exist_ok=True)
            (store / f'{digest}.json').write_text(json.dumps({
                'file': file.relative_to(sources.root).as_posix(), 'digest': digest, 'when': time.time(),
                'copy': str(sources.root.parent), 'errors': [line[:400] for _, line in errors[:4]]}, ensure_ascii=False), encoding='utf-8')
            print(f'Remembered: {file.name}')


def first(sources, objects):
    """The recently edited files, so a mistake shows before the long build and not somewhere along it.

    An edited .cpp stands for itself. An edited header or .inl gets one .cpp that reads it."""
    stale, edited = [], {}
    for path in (p for found in sources.names.values() for p in found if p.suffix == '.cpp'):
        obj = objects / f'{path.name}.obj'
        built = obj.stat().st_mtime if obj.is_file() else 0
        newer = {p: p.stat().st_mtime for p in sources.needs(path) if p.stat().st_mtime > built}
        if newer:
            stale.append((path, newer))
            # Without an object nothing says which header is new, so only the .cpp counts.
            edited.update(newer if built else {path: path.stat().st_mtime})
    picked = {path for path, newer in stale if path in newer}
    seen = {p for path, newer in stale if path in picked for p in newer}
    for file in sorted(set(edited) - seen, key=edited.get, reverse=True):
        if file.suffix == '.cs' or file in seen:
            continue
        readers = [(path.stem != file.stem, len(sources.needs(path)), path, newer) for path, newer in stale if file in newer]
        _, _, path, newer = min(readers, key=lambda one: one[:2])
        picked.add(path)
        seen.update(newer)
    # A short build finds its own errors soon enough. So does one where almost everything was edited.
    if len(stale) < FIRST_FROM or len(picked) * 2 > len(stale):
        return []
    newest = {path: max(newer.values()) for path, newer in stale}
    return sorted(picked, key=newest.get, reverse=True)[:FIRST_MOST]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('check', 'record', 'clear', 'first'))
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--store', type=Path, required=True)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--started', type=int, default=0)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if args.action in ('check', 'clear') and not any(args.store.glob('*.json')):
        return 0
    sources = Sources(args.project.resolve())
    if args.action == 'record':
        record(sources, args.store, args.log, args.started)
        return 0
    if args.action == 'first':
        project = args.project.resolve().parent
        for path in first(sources, project / 'Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors'):
            print(path)
        return 0
    same = list(matching(sources, args.store))
    if args.action == 'clear':
        for path, _ in same:
            path.unlink(missing_ok=True)
        return 0
    if not same:
        return 0
    print('Not compiled: these files are identical to ones that have just failed.')
    for _, data in same:
        print(f"  {data['file']}  (failed {time.strftime('%H:%M', time.localtime(data['when']))} in {data['copy']})")
        for line in data['errors']:
            print('    ' + line)
    print('Fix them here or bring the corrected files in (Tools/Copies.py update <n>), and ask again. -Force compiles anyway.')
    return 3


if __name__ == '__main__':
    sys.exit(main())
