"""Read-only Windows map diagnostic. Run with --self-test for in-memory fixtures.

Exit 0 for agreement, 1 for distribution gaps, 2 for inconclusive inputs.
Runs only the map resolver. Use --uat-log to check a Development cook command too.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INI = "Config/DefaultGame.ini"
SCRIPT = "Tools/Pryors.ps1"
SECTION = "[/Script/UnrealEd.ProjectPackagingSettings]"
PREFIX = "/Game/Pryors/Maps/"
# Independent obligations, including the streamed basement. Never used to cook.
REQUIRED = {PREFIX + name for name in ("PortoGaia", "Menu", "MenuBasement", "TestZone", "FFA")}
STANDBY = PREFIX + "Marina"  # Docs/Future/Marina/README.md


def register(entries, path, source, line):
    path = path.replace("\\", "/")
    if not re.fullmatch(r"/Game/(?:\w+/)*\w+", path):
        raise ValueError(f"{source}:{line}: unsupported map path {path!r}")
    if path in entries:
        raise ValueError(f"{source}:{line}: duplicate {path} (first at {entries[path]})")
    entries[path] = f"{source}:{line}"


def configured(files):
    entries = {}
    for source, text in files.items():
        active = False
        for line, raw in enumerate(text.splitlines(), 1):
            value = raw.split(";", 1)[0].strip()
            if value.startswith("["):
                active = value.casefold() == SECTION.casefold()
            if not active or not re.match(r"^[+.!-]?\s*MapsToCook\b", value, re.I):
                continue
            if source != INI:
                raise ValueError(f"{source}:{line}: unresolved map override")
            match = re.fullmatch(r'\+MapsToCook\s*=\s*\(\s*FilePath\s*=\s*"([^"]+)"\s*\)', value, re.I)
            if not match:
                raise ValueError(f"{source}:{line}: unsupported MapsToCook entry")
            register(entries, match[1], source, line)
    if not entries:
        raise ValueError(f"{INI}: empty MapsToCook list")
    return entries


def statements(text):
    """Keep physical start lines. Recognise only the launcher's simple quoting."""
    pending = ""
    for number, raw in enumerate(text.splitlines(), 1):
        if not pending:
            start = number
        quote = None
        for index, char in enumerate(raw):
            if not quote and raw.startswith("<#", index):
                raise ValueError(f"{SCRIPT}:{number}: unsupported block comment")
            if char == "#" and not quote:
                raw = raw[:index]
                break
            if char in "'\"":
                if quote == char:
                    quote = None
                elif not quote:
                    quote = char
        if quote or "<#" in raw or "#>" in raw:
            raise ValueError(f"{SCRIPT}:{number}: unsupported quoting or block comment")
        if raw.endswith("`"):
            pending += raw[:-1]
            continue
        yield start, (pending + raw).rstrip()
        pending = ""
    if pending:
        raise ValueError(f"{SCRIPT}:{start}: incomplete continuation")


def packaged(text, resolved=None):
    lines = list(statements(text))
    branches = [i for i, (_, s) in enumerate(lines)
                if re.fullmatch(r"""\s*['"]Package['"]\s*\{""", s, re.I)]
    if len(branches) != 1:
        raise ValueError(f"{SCRIPT}: expected one Package branch")
    index = branches[0]
    indent = re.match(r"\s*", lines[index][1])[0]
    commands = []
    for number, value in lines[index + 1:]:
        if value == indent + "}":
            break
        if re.search(r"\bBuildCookRun\b", value, re.I):
            commands.append((number, value.strip()))
    else:
        raise ValueError(f"{SCRIPT}: unterminated Package branch")
    if len(commands) != 1:
        raise ValueError(f"{SCRIPT}: expected one BuildCookRun in Package, got {len(commands)}")
    line, command = commands[0]
    if resolved is not None:
        binding = r"if \(\$Action -eq 'Package'\) \{\s*\$cookMaps=& \(Join-Path \$PSScriptRoot 'Get-PryorsMaps.ps1'\) -Root \$root\s*\}"
        before = "\n".join(s for _, s in lines[:index])
        if (not re.search(binding, before) or text.lower().count("$cookmaps") != 2
                or '"-map=$cookMaps"' not in command):
            raise ValueError(f"{SCRIPT}:{line}: cannot verify Package map binding")
        command = command.replace('"-map=$cookMaps"', f'"-map={resolved}"')
    # Fail closed on computed map lists, splats, alternate cook selectors or overrides.
    prefix = re.match(r"^&\s+\$uat\s+(?:-WaitForUATMutex\s+)?BuildCookRun\s", command, re.I)
    if (not prefix
            or re.search(r"[;|`@&]|\$\(|(?:^|\s)[\"']?-(?:ini:|cookall|mapini|cookdir|additionalcookeroptions)", command[1:], re.I)):
        raise ValueError(f"{SCRIPT}:{line}: unsupported cook command")
    args = [arg.strip("\"'") for arg in re.findall(r'''"[^"]*"|'[^']*'|\S+''', command[prefix.end():])]
    for arg in args:
        if not arg.startswith("-") or ("$" in arg and arg not in ("-project=$project", "-archivedirectory=$dest")):
            raise ValueError(f"{SCRIPT}:{line}: unsupported computed argument")
    maps = [arg for arg in args if arg.lower().startswith("-map")]
    if len(maps) != 1 or not maps[0].lower().startswith("-map="):
        raise ValueError(f"{SCRIPT}:{line}: expected one literal -map argument")
    entries = {}
    for path in maps[0][5:].split("+"):
        register(entries, path, SCRIPT, line)
    return entries


def cook_argument(log):
    lines = [s for s in log.splitlines() if "Parsing command line:" in s and "BuildCookRun" in s]
    if len(lines) != 1 or "-clientconfig=Development" not in lines[0].split():
        raise ValueError("Expected one Development BuildCookRun in UAT log")
    values = re.findall(r'(?:^|\s)"?-map=([^"\s]+)', lines[0], re.I)
    if len(values) != 1:
        raise ValueError("Expected one -map argument in UAT log")
    return values[0]


def diagnose(files, script, levels, resolved=None, log=None):
    config, command = configured(files), packaged(script, resolved)
    issues = []
    if log is not None and cook_argument(log) != "+".join(command):
        issues.append("UAT -map differs from the resolved Package argument")
    for path in sorted(REQUIRED | config.keys() | command.keys()):
        locations = ", ".join(group[path] for group in (config, command) if path in group)
        if path == STANDBY:
            issues.append(f"{locations}: standby map included: {path}")
        if not locations:
            issues.append(f"Required map missing from both lists: {path}")
        elif path not in command:
            issues.append(f"{locations}: missing from Package -map: {path}")
        elif path not in config:
            issues.append(f"{locations}: missing from MapsToCook: {path}")
        if path not in levels:
            issues.append(f"Missing level file (check case): Content/{path[6:]}.umap")
    return issues


def self_test():
    base = sorted(REQUIRED)
    extra = PREFIX + "Extra"
    count = 0

    def check(expected, ini=base, maps=base, levels=REQUIRED, suffix="", override=False):
        nonlocal count
        rows = [f'+MapsToCook=(FilePath="{path}")' for path in ini]
        files = {INI: "[Other]\n!MapsToCook=ClearArray\n" + SECTION + "\n" + "\n".join(rows)}
        if override:
            files["Config/Windows/WindowsGame.ini"] = SECTION + "\n!MapsToCook=ClearArray"
        script = ("# 'Package' {\n'Package' {\n  # BuildCookRun -map=ignored\n"
                  "  & $uat BuildCookRun `\n    \"-map=" + "+".join(maps) + "\" # comment\n" + suffix + "\n}")
        try:
            result = diagnose(files, script, levels)
        except ValueError as error:
            result = [str(error)]
        if len(result) != len(expected) or any(part not in msg for part, msg in zip(expected, result)):
            raise AssertionError((expected, result))
        count += 1

    check([])
    check([], maps=[p.replace("/", "\\") for p in reversed(base)])
    check(["missing from Package -map: " + PREFIX + "FFA"], maps=[p for p in base if p != PREFIX + "FFA"])
    for path in base:
        subset = sorted(REQUIRED - {path})
        check(["both lists: " + path], subset, subset)
    check(["duplicate"], ini=base + base[:1])
    check(["duplicate"], maps=base + base[:1])
    check(["Missing level file"], levels=set(base[1:]))
    check(["missing from MapsToCook"], maps=base + [extra], levels=REQUIRED | {extra})
    check(["standby map"], base + [STANDBY], base + [STANDBY], REQUIRED | {STANDBY})
    check(["unsupported computed argument"], maps=["$levels"])
    check(["unsupported map path"], maps=["/Game/Maps/"])
    check(["unsupported block comment"], suffix="<# ignored #>")
    check(["empty MapsToCook"], ini=[])
    check(["unresolved map override"], override=True)
    check(["expected one BuildCookRun"], suffix="  & $uat BuildCookRun -map=/Game/Other")
    command = 'Parsing command line: BuildCookRun -clientconfig=Development -map='
    for maps, expected in [(base, []), (base[1:], ["UAT -map differs from the resolved Package argument"])]:
        files = {INI: SECTION + "".join(f'\n+MapsToCook=(FilePath="{p}")' for p in base)}
        script = """if ($Action -eq 'Package') {
    $cookMaps=& (Join-Path $PSScriptRoot 'Get-PryorsMaps.ps1') -Root $root
}
'Package' {
    & $uat BuildCookRun "-map=$cookMaps"
}"""
        if diagnose(files, script, REQUIRED, "+".join(base), command + "+".join(maps)) != expected:
            raise AssertionError("Wrong UAT comparison")
        count += 1
    print(f"{count} map diagnostic fixtures passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--uat-log", type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    try:
        files = {INI: (ROOT / INI).read_text(encoding="utf-8-sig")}
        for folder in ("Config", "Platforms"):
            for path in (ROOT / folder).rglob("*.ini"):
                if path != ROOT / INI:
                    files[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8-sig")
        script = (ROOT / SCRIPT).read_text(encoding="utf-8-sig")
        levels = {"/Game/" + p.relative_to(ROOT / "Content").with_suffix("").as_posix()
                  for p in (ROOT / "Content").rglob("*.umap")}
        helper = ROOT / "Tools/Get-PryorsMaps.ps1"
        result = subprocess.run(["powershell.exe", "-NoProfile", "-File", str(helper), "-Root", str(ROOT)],
                                capture_output=True, text=True, errors="replace", timeout=30)
        if result.returncode or len(result.stdout.splitlines()) != 1:
            raise ValueError(f"Map resolver failed: {result.stderr.strip()}")
        log = args.uat_log.read_text(encoding="utf-8-sig") if args.uat_log else None
        issues = diagnose(files, script, levels, result.stdout.strip(), log)
    except subprocess.TimeoutExpired:
        print("Inconclusive: map resolver timed out", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"Inconclusive: {error}", file=sys.stderr)
        return 2
    print("\n".join(issues) if issues else "Map lists and required level files agree.")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
