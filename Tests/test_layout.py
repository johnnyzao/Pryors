"""Check the development layout and the source paths recorded by Unreal 5.9."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "Assets"
MODULE = ROOT / "Source/Pryors"
# AssetImportData stores the source filename in a JSON tag in the package.
SOURCE = re.compile(rb'"RelativeFilename"\s*:\s*"([^"]+)"')


class ProjectLayout(unittest.TestCase):
    def test_editor_launches(self):
        # A manifest check alone does not protect the interval before DLL load.
        for folder in ("Tests", "Tools"):
            for path in (ROOT / folder).rglob("*"):
                if path.suffix not in (".ps1", ".py") or path == Path(__file__).resolve():
                    continue
                relative = path.relative_to(ROOT).as_posix()
                if relative in ("Tools/Invoke-PryorsEditor.ps1", "Tests/pryors_editor.py",
                                "Tools/Caldera/Caldera.ps1", "Tests/PryorsLaunch.ps1"):
                    continue
                source = path.read_text(encoding="utf-8-sig")
                if not re.search(r"UnrealEditor|Pryors\.uproject|PryorsEditor\b", source, re.I):
                    continue
                if relative == "Tests/BuildQueue.ps1":
                    # The queue fixture spawns PowerShell workers, never the editor.
                    source = source.replace("Start-Process powershell.exe ", "")
                if relative == "Tools/Pryors.ps1":
                    # The portable launcher only has the packaged game.
                    source = source.replace("Start-Process -FilePath $app -ArgumentList $opts", "")
                if relative == "Tools/Atelier/WeaponSkins/Pryors/run.py":
                    # It opens a temporary Finish.uproject without the game module.
                    self.assertIn('project = lab/"Finish.uproject"', source)
                    source = source.replace("subprocess.run(args,env=dict(os.environ,FINISH_PHASE=phase", "", 1)
                self.assertNotRegex(source, r"(?i)\bStart-Process\b|subprocess\.(Popen|run)\(\s*\[?(?:str\()?(?:(?:args\.)?editor|launch|command|cmd|args|opts)\b",
                                    relative)

    def test_editor_copy_guard(self):
        from unittest.mock import patch
        import pryors_editor as editor

        exe = "UnrealEditor-Cmd.exe"
        copy = ROOT / "output/copies/1"
        project = copy / "Pryors.uproject"
        self.assertNotEqual(editor.editor_gate(copy), editor.editor_gate(ROOT))
        with patch.object(editor, "powershell") as shell, patch.object(editor, "startup_gate") as gate, \
                patch.object(editor.subprocess, "Popen") as spawn, patch.object(editor, "confirm_module") as confirm:
            for path, enabled, extra in ((project, False, []), (ROOT.parent / "Pryors.uproject", True, []),
                                         (project, True, ["-debuggame"])):
                with self.assertRaises(ValueError):
                    editor.launch_game([exe, path, *extra], allow_copy=enabled)
            shell.assert_not_called()
            spawn.assert_not_called()
            shell.side_effect = [b"", b"UnrealEditor-Pryors-123.dll"]
            proc = editor.launch_game([exe, project], allow_copy=True)
            gate.assert_called_once_with(copy)
            self.assertTrue(all(editor.ps_path(copy) in c.args[0] for c in shell.call_args_list))
            confirm.assert_called_once_with(proc.pid, copy / "Binaries/Win64/UnrealEditor-Pryors-123.dll")
            shell.side_effect = [b"", b"UnrealEditor-Pryors-Win64-DebugGame.dll"]
            with self.assertRaises(RuntimeError):
                editor.launch_game([exe, project], allow_copy=True)
            self.assertEqual(spawn.call_count, 1)

    def test_editable_assets(self):
        for family in ("Weapons/Shared", "Grenades/Caldera",
                       "Characters", "Vehicles", "Wardrobe", "Equipment",
                       "Environments/Foz", "Interface", "Shared"):
            self.assertTrue((ASSETS / family).is_dir(), family)
        ini = (ROOT / "Config/DefaultGame.ini").read_text(encoding="utf-8-sig")
        maps = re.findall(r'^\+MapsToCook=\(FilePath="/Game/Pryors/Maps/(\w+)"\)', ini, re.M)
        self.assertIn("FFA", maps)
        self.assertNotIn("Marina", maps)
        for name in ["Marina", *maps]:
            self.assertTrue((ROOT / "Content/Pryors/Maps" / f"{name}.umap").is_file(), name)

    def test_continuous_session(self):
        # Walkthrough and observation flags must never select gameplay rules.
        game = (MODULE / "Core/PryorsGame.cpp").read_text(encoding="utf-8-sig")
        init = game.split("void APryorsGameMode::InitGameState()", 1)[1].split(
            "void APryorsGameMode::BeginPlay()", 1)[0]
        self.assertNotIn("FCommandLine", init)
        self.assertEqual(re.findall(r"GS->bCity\s*=\s*([^;]+);", game), ["true"])
        # The TestZone's explicit VaultPractice option is solo-only. Keep the
        # network-mode restriction everywhere else, including city selection.
        testzone = re.search(
            r'if\s*\(PryorsArena::Active\(GetWorld\(\)\)\s*\|\|\s*'
            r'GetWorld\(\)->GetMapName\(\)\.EndsWith\(TEXT\("TestZone"\)\)\)\s*\{([^{}]*)\}', init)
        self.assertIsNotNone(testzone)
        practice = ('GS->Block->Shop.bLab=GS->bAlpha||GetNetMode()!=NM_Standalone||'
                    '!UGameplayStatics::HasOption(OptionsString,TEXT("VaultPractice"));')
        block = "".join(testzone[1].split())
        alpha = 'GS->bAlpha=PryorsArena::Active(GetWorld())||UGameplayStatics::HasOption(OptionsString,TEXT("Alpha"));'
        self.assertIn(alpha, block)
        self.assertIn(practice, block)
        self.assertLess(block.index(alpha), block.index(practice))
        self.assertEqual(block.count("GS->bAlpha="), 1)
        self.assertEqual(block.count("GS->Block->Shop.bLab="), 1)
        self.assertEqual(init.count("NM_Standalone"), 1)
        self.assertIn('TEXT("TestZone")', init)
        suite = (ROOT / "Tools/Test-Pryors.ps1").read_text(encoding="utf-8-sig")
        scenarios = set(re.findall(r"-Scenario (\w+)", suite))
        self.assertEqual(scenarios, {"Pass", "Settings", "Drift", "Coast",
                                     "ViewTest", "Balcony", "Duel"})
        self.assertIn("--solo", suite)
        self.assertEqual(suite.count("python -B $teams "), 2)

    def test_import_sources(self):
        for content in ("Content/Pryors", "Tools/Caldera/Content"):
            checked = 0
            for package in (ROOT / content).rglob("*.uasset"):
                for entry in set(SOURCE.findall(package.read_bytes())):
                    path = entry.decode("utf-8").replace("\\", "/")
                    parts = Path(path).parts
                    # The retired root folders. Assets has its own Models folders.
                    outside = parts[:parts.index("Assets")] if "Assets" in parts else parts
                    self.assertFalse({"SourceArt", "SourceAudio", "Models"} & set(outside),
                                     (package, path))
                    if "Assets" not in parts:
                        continue  # Engine templates and banks generated outside Assets.
                    self.assertFalse(Path(path).is_absolute() or re.match(r"[A-Za-z]:", path),
                                     (package, path))
                    source = (package.parent / path).resolve()
                    self.assertTrue(source.is_relative_to(ASSETS) and source.is_file(),
                                    (package, path))
                    checked += 1
            self.assertGreater(checked, 0, content)

    def test_module_includes(self):
        rules = (MODULE / "Pryors.Build.cs").read_text(encoding="utf-8-sig")
        paths = [MODULE / name for name in re.findall(r'Path\.Combine\(ModuleDirectory, "([^"]+)"\)', rules)]
        for source in MODULE.rglob("*"):
            if source.suffix not in (".h", ".cpp", ".inl"):
                continue
            text = source.read_text(encoding="utf-8-sig")
            includes = re.finditer(r'#include "(Pryors\w+\.(?:h|inl))"', text)
            for match in includes:
                header = match[1]
                candidates = {folder / header for folder in [source.parent, *paths]}
                count = sum(p.is_file() for p in candidates)
                guard = f'#if __has_include("{header}")\n'
                if not count and text.endswith(guard, 0, match.start()):
                    continue
                self.assertEqual(count, 1, (source, header))


if __name__ == "__main__":
    unittest.main()
