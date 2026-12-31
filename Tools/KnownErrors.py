"""Remembers which source files failed to compile, so another copy with the same files does not fail again.

    python Tools/KnownErrors.py record --project <uproject> --store <folder> --log <build log> --started <UTC ticks>
    python Tools/KnownErrors.py check  --project <uproject> --store <folder>      exit 3 when it would fail
    python Tools/KnownErrors.py clear  --project <uproject> --store <folder>      after a build that passed

Every .cpp compiles on its own (bUseUnity is false). Its result depends on itself, the project headers
it includes and the build rules, so the same contents always give the same error.
"""
import argparse, hashlib, json, re, sys, time
from pathlib import Path

KEEP_HOURS = 24
# Earlier records may have come from a single-file pass without the shared PCH.
BUILD_CONTEXT = 'PryorsEditor-Win64-Development-full-v1'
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
        if data.get('context') != BUILD_CONTEXT:
            continue
        file = sources.root / data['file']
        if file.is_file() and sources.digest(file) == data['digest']:
            yield path, data


def record(sources, store, log, started):
    text = log.read_text(encoding='utf-8', errors='replace')
    if re.search(r'(?i)(?:-SingleFile=|[/\\]SingleFile[/\\])', text):
        return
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
                'context': BUILD_CONTEXT,
                'file': file.relative_to(sources.root).as_posix(), 'digest': digest, 'when': time.time(),
                'copy': str(sources.root.parent), 'errors': [line[:400] for _, line in errors[:4]]}, ensure_ascii=False), encoding='utf-8')
            print(f'Remembered: {file.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('check', 'record', 'clear'))
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--store', type=Path, required=True)
    parser.add_argument('--log', type=Path)
    parser.add_argument('--started', type=int, default=0)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if args.action != 'record' and not any(args.store.glob('*.json')):
        return 0
    sources = Sources(args.project.resolve())
    if args.action == 'record':
        record(sources, args.store, args.log, args.started)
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
