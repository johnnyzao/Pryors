"""The approved clips, holds and bodies are still the approved ones.

python Tests/approved_motion.py [--approve]
Compares a fingerprint of each file with Tests/Fixtures/Motion/approved.json. In the code files only the numbers count, so
comments and layout are free. A difference is not always a mistake, but it is always another animation: the message says
what to look at before approving it. --approve writes the new fingerprints: only after the user has approved the change.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWN = ROOT / "Tests/Fixtures/Motion/approved.json"
CLIPS, CODE, PEOPLE = "Content/Pryors/Motion", "Source/Pryors/Visuals/Characters", "Content/Pryors/People/Street"
COPY = "Assets/Characters/Motion"
FILES = {
    f"{CLIPS}/Stride.bin": "walk, run and sprint, with and without a weapon",
    f"{CLIPS}/RunWide.bin": "the run at its full pace, with longer steps",
    f"{CLIPS}/Step.bin": "steps back, to the sides and crouched",
    f"{CLIPS}/StepWide.bin": "the fast steps at the full pace of the run",
    f"{CLIPS}/Leap.bin": "jumps",
    f"{CLIPS}/Smash.bin": "breaking a display glass",
    f"{CLIPS}/Unlock.bin": "opening a lock",
    f"{CLIPS}/Hack.bin": "the Terminal",
    f"{CLIPS}/Reload.bin": "the reload of all thirteen weapons",
    f"{CLIPS}/Downed": "knocked down, revived and getting up",
    f"{CODE}/PryorsCarryHands.inl": "hands on each weapon over the strides",
    f"{CODE}/PryorsCarryLimits.inl": "how far the carried weapon may turn",
    f"{CODE}/PryorsRifleHold.inl": "hold of each long gun over the strides",
    f"{CODE}/PryorsLeapHold.inl": "still hold of the sprint and the jump",
    f"{CODE}/PryorsPistolHold.inl": "how far a raised pistol is held out and how open its elbows are",
    f"{CODE}/PryorsWeaponRoom.inl": "room each weapon keeps from the body",
    f"{PEOPLE}/SK_Model_F.uasset": "Raven's body and clothes",
    f"{PEOPLE}/SK_Model_M.uasset": "Hush's body and clothes",
}
BODY = "run .agents/skills/pryors-wardrobe/scripts/cloth_sight.py over the strides: a new weight can open the clothes again"


def files(path):
    path = ROOT / path
    return sorted(f for f in path.rglob("*") if f.suffix == ".bin") if path.is_dir() else [path]


def fingerprint(path):
    found = hashlib.sha256()
    for file in files(path):
        data = file.read_bytes()
        if file.suffix == ".inl":
            text = re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", "", data.decode("utf-8-sig"))
            numbers = re.findall(r"(?<![\w.])-?(?:\d+\.?\d*|\.\d+)(?:e-?\d+)?", text)
            data = " ".join(f"{float(n):g}" for n in numbers).encode()
        found.update(file.name.encode() + b"\0" + data)
    return found.hexdigest()


def main():
    now = {path: fingerprint(path) for path in FILES}
    if "--approve" in sys.argv:
        KNOWN.write_text(json.dumps(now, indent=1) + "\n", "utf-8", newline="\n")
        print(f"Approved: {len(now)} files")
        return 0
    known, failures = json.loads(KNOWN.read_text("utf-8")), []
    for path, what in FILES.items():
        if now[path] != known.get(path):
            failures.append(f"{path} is not the approved one ({what})" + (f"; {BODY}" if "SK_Model" in path else ""))
        if path.startswith(CLIPS):
            for file in files(path):
                source = ROOT / COPY / file.relative_to(ROOT / CLIPS)
                if source.is_file() and source.read_bytes() != file.read_bytes():
                    failures.append(f"{file.relative_to(ROOT).as_posix()}: the copy in {COPY} is another")
    print("\n".join(failures) or f"Approved motion OK: {len(now)} clips, tables and bodies")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
