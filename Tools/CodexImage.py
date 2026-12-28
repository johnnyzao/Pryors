"""Concept images through the Codex command line (GPT image), with the ChatGPT login it already has.

    python Tools/CodexImage.py output/images/name.png "what to draw" [--ref picture.png ...]

One image a call, about a minute. Codex runs read-only in an empty folder, so it sees nothing of this project.
Never write the name of the game, of a person or of a brand in the prompt.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

NAMES = re.compile(r'pryors|pryors|pry\b', re.I)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    parser.add_argument('prompt')
    parser.add_argument('--ref', type=Path, action='append', default=[], help='picture to follow or change')
    parser.add_argument('--timeout', type=int, default=280)
    args = parser.parse_args()
    if NAMES.search(args.prompt):
        sys.exit('The prompt names the project. Take the name out.')
    if args.out.exists():
        sys.exit(f'{args.out} exists. Choose another name.')
    codex = shutil.which('codex')
    if not codex:
        sys.exit('codex is not installed')
    refs = [str(ref.resolve(strict=True)) for ref in args.ref]
    task = ('Use your built-in image generation tool exactly once. Run no command and write no code. '
            + ('Use the attached pictures as the reference. ' if refs else '')
            + f'Image: {args.prompt}\nAfter generating, reply only with the word DONE.')
    command = [codex, 'exec', '--skip-git-repo-check', '--sandbox', 'read-only', '--json']
    for ref in refs:
        command += ['-i', ref]
    with tempfile.TemporaryDirectory() as empty:
        # The prompt goes by standard input: -i takes every argument that follows it.
        run = subprocess.run(command + ['-'], input=task, cwd=empty, capture_output=True, text=True,
                             encoding='utf-8', errors='replace', timeout=args.timeout)
    thread, said = None, []
    for line in run.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        thread = event.get('thread_id', thread)
        said.append(event.get('message') or (event.get('error') or {}).get('message') or event.get('item', {}).get('text') or '')
    made = sorted((Path.home() / '.codex/generated_images' / thread).glob('*.png'), key=lambda f: f.stat().st_mtime) if thread else []
    if not made:
        sys.exit('No image. Codex said: ' + (' | '.join(filter(None, said))[-600:] or run.stderr[-600:]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(made[-1], args.out)
    print(args.out)


if __name__ == '__main__':
    main()
