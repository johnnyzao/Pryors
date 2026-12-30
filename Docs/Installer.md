# Installer and versions for the testers

`Pryors-Setup.exe` is a small file that fits in a Discord message. It downloads the game, creates the shortcuts and stays as the way to start the game. Every time someone opens the PRYORS shortcut, it looks for a new version, installs it and opens the game. The installer only has to be sent once to each person.

The game had another name until December 2026. Copies installed with it look for versions in another place, so each of those players runs the new installer once. It finds the old copy, moves the game with its settings and guild identity to the new folder, and replaces the old shortcuts and the entry in Windows Settings. A shortcut the player had deleted does not come back.

<a id="lançar-uma-versão"></a>
## Releasing a version

These steps answer the request «Lançar versão alpha tester». The conditions for releasing are in [AGENTS.md](../AGENTS.md#lançar-versão-alpha-tester).

### 1. Confirm that it can go out

```powershell
git fetch origin
git status -sb
gh release list --repo johnnyzao/Pryors-Alpha
```

`main` has to match `origin/main`, with no uncommitted changes in `Source/`, `Content/` or `Config/`. The package uses what is in the folder, so any half-finished work would end up with the testers.

See what changed since the commit of the previous version, with `git log`, and the unresolved bugs in the `feedback` forum on Discord. If nothing that changed matters to the testers, say so and do not release.

Choose the number from the last published version. Raise the last digit for fixes and adjustments (0.4.1 → 0.4.2) and the middle one for big new features (0.4.2 → 0.5.0). The game only lets people with the same number into the same room.

### 2. Prepare and test

```powershell
.\Tools\Installer\Release.ps1 -Version 0.4.2 -Notes 'O que mudou e o que testar.'
.\Tools\Pryors.ps1 Test -Suite All
python -B Tests/TestZone.py --executable Builds/Pryors/Windows/Pryors/Binaries/Win64/Pryors.exe
python -B Tests/installer.py
```

The first command changes the version in `Config/DefaultGame.ini`, packages, tests an Alpha-Tester room with two processes of the packaged game and prepares everything in `Builds/Release/<versão>`. Nothing leaves this PC. The others validate the same package and the installer. Add the tests for the areas that changed.

The suite stops at the first failure and hides what comes next. If a trial fails, repeat it. If it fails again, do not release. If it passes, tell the user about the intermittent failure in step 3.

The notes are for players: two or three sentences in Portuguese about what changed and what to try, without file names or technical terms.

The version folder contains `PRYORS-Setup.exe`, the game ZIP, the installer's `latest.json`, `discord.txt` and a local `candidate.json`. Keep the candidate manifest with the test record. It records the revision, service schema and code inputs, runtime DLLs, Development map loads, streamed basement dependency, executable, IoStore files, ZIP and installer digest. The preparation step checks the archived files against the tested package before writing the feed. A new run needs fresh map evidence even with `-SkipPackage`.

Run `python -B Tests/release_candidate.py` for offline regression checks. They use synthetic files. Release qualification still needs the actual package and the installer update and migration tests. The manifest checks byte equality. The unsigned installer has no verified publisher identity. Selecting a trusted publisher and signing process remains a separate decision.

### 3. Ask for the yes

Show the user the version, the notes, the tests with the result of each one, what was left untested and the Discord text. Wait for the yes.

### 4. Publish

Commit only `Config/DefaultGame.ini`, with the message `Versão alpha 0.4.2`, and push it to `origin/main`. That commit marks the code the testers have. Then publish the package already tested, with the same version and the same notes.

```powershell
.\Tools\Installer\Release.ps1 -Version 0.4.2 -Notes 'O que mudou e o que testar.' -SkipPackage -Publish
```

If `main` or the package changed since the tests, go back to step 1.

### 5. Confirm as a tester

Download the installer from the [public link](https://github.com/johnnyzao/Pryors-Alpha/releases/latest/download/Pryors-Setup.exe) to a subfolder of `output/` and install the game in that folder, without touching the user's shortcuts or copy.

```powershell
$teste="$PWD\output\versao-publicada"
New-Item -ItemType Directory $teste | Out-Null
Invoke-WebRequest https://github.com/johnnyzao/Pryors-Alpha/releases/latest/download/Pryors-Setup.exe -OutFile "$teste\Pryors-Setup.exe" -UseBasicParsing
(Start-Process "$teste\Pryors-Setup.exe" "--silent --no-register --dir `"$teste\jogo`"" -Wait -PassThru).ExitCode
Get-Content "$teste\jogo\version.txt"
```

The code has to be 0 and the version the new one. Open `jogo\Pryors Launcher.exe --no-register`, confirm that the menu appears and close only that process. At the end delete the test folder.

### 6. Announce on Discord

Post the `discord.txt` in [alpha-tester](https://discord.com/channels/1582787911298846973/1582795637068537987), on the PRYORS server, with the mention `@🧪 Tester` at the top. The testers are all in that room. Use `anúncios`, which calls everyone, only if the user asks for it. The pinned message does not change, because the link always points to the latest version.

Do this through the browser, with the user's session. If it is not signed in, ask them to sign in or give them the text to paste. Never use the account token.

### If the version comes out broken

Tell the user and prepare the next number. If the testers cannot play, propose going back to the previous one while there is no fix:

```powershell
gh release edit v0.4.1 --repo johnnyzao/Pryors-Alpha --latest
```

The installer follows the version marked as latest, even if it has a lower number.

## Where the versions live

In a separate public repository, `johnnyzao/Pryors-Alpha` by default. It has to be public because the installer downloads without signing in. The address is written into the installer. If you change repository, everyone needs a new installer.

## What the installer does

- Lets you choose the folder. By default it uses `%LOCALAPPDATA%\Programs\Pryors` and does not ask for administrator permissions. If the chosen folder already has other files, it creates a `Pryors` folder inside it.
- Resumes an interrupted download and confirms the SHA-256 before installing.
- Keeps the previous version until the new one is ready. Settings and progress carry over to the new version.
- Without Internet, it lets you open the installed version.
- It is removed in **Windows Settings → Apps**. It deletes the game, the settings and the progress, after asking.

Each update downloads the complete game. If two players have different versions, the game refuses entry and says to update both. The version appears in the **TESTZONE** room panel when you press **F4**.

The installer has no digital signature, so Windows may show the SmartScreen warning.

## Testing

`python -B Tests/installer.py` installs, updates and removes a fake game with a local server. It does not touch the shortcuts, the registry or an existing installation. `Tests/AlphaNet.ps1 -Mismatch` confirms the warning about different versions.
