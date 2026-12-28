"""Fail when a tracked file, a file name or a commit message names another game.

The name this game had before December 2026 counts too.
The names are stored only as digests, so this file does not name them either.
Add one with: python Tests/foreign_names.py --digest "Name of the game"
Options: --history also reads every commit message of the current branch.
"""
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGESTS = set("""
69ac931a414bf3db b71999c66e55917b ae6c00609a7fb9a8 3ce206423b5acbc3 7bf3d45fbaf6ecb0 f6fd6599544e53d8
2ac78f89d29b0894 a7d20f7cbe93bf14 006dbd84f9c0c294 97464759dc7e150a 3ac9808a58bfa907 c4da3c5c6dc357b1
7c6ea5e493f03a19 e7581fdfadc2dd1b 35de4b09d170bf94 5bb11ae6c574a29c ca93a4342a8331d0 9523afc5528e3453
ce98ee181949fc76 8796ed3eae8557d3 158caba8fd107db0 493d45e764305dc1 f4dfddc07d5585bc 4b6d81020ffb7ba8
d3201806f7be9116 1c03432902794a57 39f928545702b94e bb4e09eddba45ab7 361720d165387d3a 3d2186149d9bf916
0fbc171018475a5d 7b957610e18d4e93 6782741cc9e63db4 0dad272f02c7ee07 13fc5f9cb250b79d 716927dccab9d981
75f7e21f7eb908e0 6b03055f3ce6dcc7 5839bd6fc69749b1 49c646b1558b8feb 3c1401c009f9a3f0 b6a9d3b26114b88f
beec7dc396deb327 df6c7a97cf377b2c be164ab8cbc8a08f c971663885212c91 751c4c553a4812d6
53d6b733e2ee18d6 dd59c7ed62ef003d 21f4a28c43722fc6 9b08b6ced7f74bb7 38aad35fd4dc9bc1 cbd9c0a4d2bde3c8 5ca77d4c7abbd363
""".split())
BINARY = {'.uasset', '.umap', '.fbx', '.blend', '.glb', '.png', '.jpg', '.jpeg', '.wav', '.ogg', '.mp3',
          '.mp4', '.zip', '.ttf', '.otf', '.ico', '.webp', '.exr', '.hdr', '.fvc', '.bin', '.woff2', '.psd', '.bgra'}
WORD = re.compile(r'[A-Za-z0-9]+')
CAMEL = re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+')
PHRASE = re.compile(r'[A-Za-z0-9]+(?:[ _.\-][A-Za-z0-9]+)*')
ENCODED = re.compile(r'\S{400,}')


def digest(name):
    key = ''.join(WORD.findall(name)).lower()
    return hashlib.sha256(('pryors:' + key).encode()).hexdigest()[:16]


def known(key, cache={}):
    if key not in cache:
        cache[key] = digest(key) in DIGESTS
    return cache[key]


def find(text):
    """Return the names found: whole words, words side by side and parts of CamelCase.

    Short names are easy to hit by chance in formulas, so they only count as a
    whole word or as capitals and digits side by side.
    """
    found = set()
    for run in PHRASE.findall(ENCODED.sub(' ', text)):
        words = WORD.findall(run)
        parts = [part for word in words for part in CAMEL.findall(word)]
        for sequence in (words, parts):
            for start in range(len(sequence)):
                key, plain = '', True
                for count, word in enumerate(sequence[start:start + 4]):
                    key += word.lower()
                    plain = plain and word == word.upper()
                    if len(key) > 24:
                        break
                    whole = sequence is words and (count == 0 or plain)
                    if (whole or len(key) > 5) and known(key):
                        found.add(key)
    return found


def git(*args):
    return subprocess.run(('git', *args), cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8', 'replace')


def check(name):
    failures = [f'{name}: file name'] if find(name) else []
    path = ROOT / name
    if path.suffix.lower() in BINARY or not path.is_file() or path.stat().st_size > 8_000_000:
        return failures
    data = path.read_bytes()
    if b'\0' in data[:4096]:
        return failures
    text = data.decode('utf-8', 'replace')
    if find(text):
        failures += [f'{name}:{number}' for number, line in enumerate(text.splitlines(), 1) if find(line)]
    return failures


def main():
    if '--digest' in sys.argv:
        print(digest(sys.argv[sys.argv.index('--digest') + 1]))
        return 0
    names = [name for name in git('ls-files', '-z').split('\0') if name]
    with ProcessPoolExecutor(max_workers=6) as pool:
        failures = [line for lines in pool.map(check, names, chunksize=200) for line in lines]
    limit = [] if '--history' in sys.argv else ['-20']
    for entry in filter(None, git('log', *limit, '--format=%h%x01%B%x00').split('\0')):
        commit, _, message = entry.strip().partition('\x01')
        if find(message):
            failures.append(f'commit {commit}: message')
    for failure in failures:
        print('FAIL', failure)
    print(f"foreign_names: {'FAIL' if failures else 'PASS'} ({len(failures)})")
    return bool(failures)


if __name__ == '__main__':
    sys.exit(main())
