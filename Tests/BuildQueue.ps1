# Checks the shared build queue with a stand-in for UnrealBuildTool. Does not compile the game.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Output.ps1')
$fixture=Resolve-PryorsTestOutput ('build-queue-'+[guid]::NewGuid().ToString('N').Substring(0,8))
# Copy m has a .git folder to exercise root priority. Isolate its startup
# mutex from the real editor while keeping all fixture workers on one gate.
$tools=New-Item -ItemType Directory -Path "$fixture/Tools"
foreach ($file in 'Build.ps1','KnownErrors.py','Bulk.py','Test-PryorsObjects.ps1','EditorGate.ps1') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot "../Tools/$file") -Destination $tools.FullName
}
$gatePath=Join-Path $tools.FullName 'EditorGate.ps1'
$gateText=[IO.File]::ReadAllText($gatePath)
[IO.File]::WriteAllText($gatePath,$gateText.Replace('PryorsEditorStartup',('PryorsEditorStartup-'+[guid]::NewGuid().ToString('N'))))
$script=Join-Path $tools.FullName 'Build.ps1'
$trace=Join-Path $fixture 'trace.txt'
$failed=$false
$runs=New-Object Collections.ArrayList
function Confirm([bool]$Condition,[string]$Message) { if (!$Condition) { throw $Message } }
function New-Copy([string]$Name) {
    [void][IO.Directory]::CreateDirectory("$fixture/$Name")
    Set-Content -LiteralPath "$fixture/$Name/Pryors.uproject" -Value '{}'
    $base="$fixture/$Name"
    $obj="$base/Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors"
    foreach ($dir in "$base/Source","$base/Binaries/Win64",$obj) { [void][IO.Directory]::CreateDirectory($dir) }
    Set-Content "$base/Source/Fake.cpp" 'int Fake;'
    Set-Content "$obj/Fake.cpp.obj" 'object'
    Set-Content "$obj/Fake.cpp.dep.json" (@{Data=@{Source="$base/Source/Fake.cpp";Includes=@("$base/Source/Fake.cpp")}} | ConvertTo-Json -Depth 4)
    Set-Content "$obj/UnrealEditor-Pryors.dll.rsp" "$obj/Fake.cpp.obj"
    Set-Content "$base/Binaries/Win64/UnrealEditor.modules" '{"Modules":{"Pryors":"UnrealEditor-Pryors.dll"}}'
    Set-Content -LiteralPath "$fixture/$Name/source.txt" -Value 'one' -NoNewline
}
function Start-Build([string]$Name,[int]$Slots=2,[string]$More='') {
    $out="$fixture/out-$($runs.Count).txt"
    $err="$fixture/err-$($runs.Count).txt"
    $run=Start-Process powershell.exe -RedirectStandardError $err -PassThru -WindowStyle Hidden -RedirectStandardOutput $out -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$script`" -Project `"$fixture/$Name/Pryors.uproject`" -EngineRoot `"$fixture/engine`" -Slots $Slots -SpareMemoryGB 0 -StartGap 1 $More"
    [void]$run.Handle
    $run | Add-Member Out $out
    $run | Add-Member Err $err
    [void]$runs.Add($run)
    $run
}
function Read-Trace { @(if (Test-Path $trace) { Get-Content $trace | ForEach-Object { $p=$_ -split '\|'; [PSCustomObject]@{Kind=$p[0];Copy=$p[1];Source=$p[2];At=[long]$p[3];Id=[int]$p[4]} } }) }
function Wait-Until([scriptblock]$Test,[string]$Message) {
    for ($i=0; $i -lt 200; $i++) { if (& $Test) { return }; Start-Sleep -Milliseconds 100 }
    throw $Message
}
function Wait-Run($Run) { if (!$Run.WaitForExit(40000)) { throw "Build stuck. $(Get-Content -Raw $Run.Out)" } }
try {
    [void][IO.Directory]::CreateDirectory("$fixture/engine/Engine/Source")
    $ubt="$fixture/engine/Engine/Binaries/DotNET/UnrealBuildTool"
    $dot="$fixture/engine/Engine/Binaries/ThirdParty/DotNet/10.0/win-x64"
    [void][IO.Directory]::CreateDirectory($ubt); [void][IO.Directory]::CreateDirectory($dot)
    Set-Content "$ubt/UnrealBuildTool.dll" ''
    Add-Type -OutputType ConsoleApplication -OutputAssembly "$dot/dotnet.exe" -TypeDefinition @'
using System; using System.IO; using System.Threading; using System.Diagnostics;
public static class Fake {
    static void Say(string path, string text) {
        using (var m = new Mutex(false, "Local\\Pryors-Build-Test-Trace")) { m.WaitOne(); File.AppendAllText(path, text + "\r\n"); m.ReleaseMutex(); }
    }
    public static int Main(string[] args) {
        string dir = null, log = null; var only = new System.Collections.Generic.List<string>();
        foreach (var a in args) {
            if (a.StartsWith("-Project=")) dir = Path.GetDirectoryName(a.Substring(9));
            if (a.StartsWith("-Log=")) log = a.Substring(5);
            if (a.StartsWith("-SingleFile=")) only.Add(Path.GetFullPath(a.Substring(12)));
        }
        string trace = Path.Combine(Path.GetDirectoryName(dir), "trace.txt"), copy = Path.GetFileName(dir);
        string source = File.ReadAllText(Path.Combine(dir, "source.txt")); int id = Process.GetCurrentProcess().Id;
        if (only.Count > 0) {
            string wrong = "";
            foreach (var file in only) if (File.ReadAllText(file).Contains("BAD"))
                wrong += " Compile [x64] " + Path.GetFileName(file) + ": Exited with error code 2 . The build will fail.\r\n" + file + "(3,5): error C4459: hidden name\r\n";
            only.Sort();
            Say(trace, "first|" + copy + "|" + string.Join(",", only.ConvertAll(Path.GetFileName)) + "|" + DateTime.UtcNow.Ticks + "|" + id);
            File.WriteAllText(log, wrong == "" ? "Result: Succeeded" : wrong + "Result: Failed");
            return wrong == "" ? 0 : 6;
        }
        string crash = Path.Combine(dir, "crash.txt");
        if (File.Exists(Path.Combine(dir, "no-log.txt"))) {
            Console.Error.WriteLine("Simulated failure before logging");
            return 159;
        }
        if (File.Exists(Path.Combine(dir, "monitor.txt"))) {
            Say(trace, "start|" + copy + "|monitor|" + DateTime.UtcNow.Ticks + "|" + id);
            File.WriteAllText(log, Path.Combine(dir, "Source", "Fake.cpp") + "(3,5): error C4456: hidden name\r\n");
            Say(trace, "end|" + copy + "|monitor|" + DateTime.UtcNow.Ticks + "|" + id);
            return 1;
        }
        if (File.Exists(crash)) { File.Delete(crash); return 159; }
        Say(trace, "start|" + copy + "|" + source + "|" + DateTime.UtcNow.Ticks + "|" + id);
        string dll = Path.Combine(dir, "Binaries", "Win64", "UnrealEditor-Pryors.dll");
        Thread.Sleep(source == "link" ? 200 : "abcd".Contains(copy) ? 4000 : 650);
        if (source != "link") File.WriteAllText(dll, "verified");
        if (source == "edit" && Array.IndexOf(args, "-NoUBTMakefiles") < 0)
            File.AppendAllText(Path.Combine(dir,"Source","Late.h"), "changed");

        while (File.Exists(Path.Combine(dir, "hold.txt"))) Thread.Sleep(100);
        int code = source == "broken" ? 6 : 0; string error = "error C1";
        if (source == "link") {
            try { File.WriteAllText(dll, "new"); } catch (IOException) { code = 6; error = "LINK : fatal error LNK1104: cannot open file '" + dll + "'"; }
        }
        // Every .cpp holding BAD fails the way the compiler reports it.
        string code_dir = Path.Combine(dir, "Source"), said = "";
        if (Directory.Exists(code_dir)) foreach (var file in Directory.GetFiles(code_dir, "*.cpp", SearchOption.AllDirectories))
            if (File.ReadAllText(file).Contains("BAD")) {
                said += " Compile [x64] " + Path.GetFileName(file) + ": Exited with error code 2 . The build will fail.\r\n"
                    + file + "(3,5): error C4459: hidden name\r\n"; code = 6;
            }
        if (said != "") error = said;
        Say(trace + ".limit", Environment.GetEnvironmentVariable("UnrealBuildTool_ParallelExecutor__StopCompilationAfterNumErrors") ?? "none");
        File.WriteAllText(log, code == 0 ? "Result: Succeeded" : error + "\r\nResult: Failed");
        Say(trace, "end|" + copy + "|" + source + "|" + DateTime.UtcNow.Ticks + "|" + id);
        return code;
    }
}
'@
    'a','b','c','d' | ForEach-Object { New-Copy $_ }

    # Two copies overlap. A third one waits for a free slot.
    $first=Start-Build a; $side=Start-Build b
    Wait-Until { @(Read-Trace).Count -ge 2 } 'Two copies did not start.'
    Confirm (@(Read-Trace | Where-Object Kind -eq 'end').Count -eq 0) 'Different copies should compile side by side.'
    $third=Start-Build c
    # Sessions two and three save while copy a compiles, then ask for it.
    Set-Content "$fixture/a/source.txt" 'one+two+three' -NoNewline
    $second=Start-Build a; $again=Start-Build a
    foreach ($run in $first,$side,$third,$second,$again) { Wait-Run $run; Confirm ($run.ExitCode -eq 0) "Unexpected exit $($run.ExitCode): $(Get-Content -Raw $run.Out)" }
    $all=Read-Trace
    $a=@($all | Where-Object { $_.Copy -eq 'a' -and $_.Kind -eq 'start' })
    Confirm ($a.Count -eq 2) "Three requests for one copy should make two builds, not $($a.Count)."
    Confirm ($a[0].Source -eq 'one' -and $a[1].Source -eq 'one+two+three') 'The joint build missed a saved change.'
    Confirm ($a[1].At -ge ($all | Where-Object { $_.Copy -eq 'a' -and $_.Kind -eq 'end' } | Select-Object -First 1).At) 'One copy was compiled twice at once.'
    $busy=0; $peak=0
    $all | Sort-Object At | ForEach-Object { if ($_.Kind -eq 'start') { $busy++ } else { $busy-- }; $peak=[Math]::Max($peak,$busy) }
    Confirm ($peak -eq 2) "Expected two builds at a time, found $peak."

    # A failure reaches its caller, and a killed session leaves no lock behind.
    Set-Content "$fixture/b/source.txt" 'broken' -NoNewline
    Set-Content "$fixture/d/crash.txt" ''
    $bad=Start-Build b; $killed=Start-Build d
    Wait-Until { @(Read-Trace | Where-Object { $_.Copy -eq 'd' }).Count -eq 1 } 'Copy d did not start.'
    Confirm ((Get-Content -Raw $killed.Out) -match 'Trying again') 'A crash of the tool itself should be retried.'
    $killed.Kill()
    $next=Start-Build d
    Wait-Run $bad; Wait-Run $next
    Confirm ($bad.ExitCode -eq 6) "Failure code lost: $($bad.ExitCode)."
    Confirm ($next.ExitCode -eq 0) 'The queue stayed locked after a session was killed.'
    $d=@(Read-Trace | Where-Object Copy -eq 'd')
    Confirm (($d.Kind -join ',') -eq 'start,end,start,end') 'The orphaned build overlapped with the next one.'
    $bulk=Join-Path $PSScriptRoot '../Tools/Bulk.py'
    foreach ($id in 'one','two') {
        & python $bulk edit --root "$fixture/a" --session $id
        if ($LASTEXITCODE) { throw 'Registration failed.' }
    }
    $before=@(Read-Trace).Count
    $blocked=Start-Build a
    Wait-Run $blocked
    Confirm ($blocked.ExitCode -ne 0 -and @(Read-Trace).Count -eq $before) 'Incomplete batch reached compiler.'
    foreach ($id in 'one','two') {
        & python $bulk ready --root "$fixture/a" --session $id
        if ($LASTEXITCODE) { throw 'Ready failed.' }
    }
    $batch=Start-Build a
    Wait-Run $batch
    $status=& python $bulk status --root "$fixture/a"
    Confirm ($batch.ExitCode -eq 0 -and @($status -match ' test ').Count -eq 2) 'Batch result not shared.'
    # An open game holds the old DLL. The link sets it aside and goes through.
    New-Copy e
    [void][IO.Directory]::CreateDirectory("$fixture/e/Binaries/Win64")
    $dll="$fixture/e/Binaries/Win64/UnrealEditor-Pryors.dll"
    Set-Content $dll 'old' -NoNewline
    Set-Content "$fixture/e/source.txt" 'link' -NoNewline
    $game=[IO.File]::Open((Get-Item $dll).FullName,'Open','Read','Read,Delete')
    try {
        $open=Start-Build e
        Wait-Run $open
        Confirm ($open.ExitCode -eq 0 -and (Get-Content -Raw $dll) -eq 'new') "A DLL in use blocked the link: $(Get-Content -Raw $open.Out)"
        Confirm ((New-Object IO.StreamReader $game).ReadToEnd() -eq 'old') 'The open game lost its DLL.'
    } finally { $game.Dispose() }

    # A copy with a file that has just failed is refused before it takes a slot.
    'f','g','h' | ForEach-Object {
        New-Copy $_
        [void][IO.Directory]::CreateDirectory("$fixture/$_/Source")
        Set-Content "$fixture/$_/Source/Own.h" "// $_"
        Set-Content "$fixture/$_/Source/Rules.h" 'int Rules;'
        Set-Content "$fixture/$_/Source/Bad.cpp" "#include `"Rules.h`"`nBAD"
    }
    function Get-Starts([string]$Name) { @(Read-Trace | Where-Object { $_.Copy -eq $Name -and $_.Kind -eq 'start' }).Count }
    Start-Sleep -Milliseconds 1100
    $origin=Start-Build f; Wait-Run $origin
    Confirm ($origin.ExitCode -eq 6) 'The first copy should fail.'
    $same=Start-Build g; Wait-Run $same
    Confirm ($same.ExitCode -eq 6 -and (Get-Starts g) -eq 0) "The same broken file compiled again: $(Get-Content -Raw $same.Out)"
    Confirm ((Get-Content -Raw $same.Out) -match 'C4459') 'The refusal should show the error.'
    # A header it reads may be the correction, so the file is compiled again.
    Set-Content "$fixture/h/Source/Rules.h" 'int Other;'
    $changed=Start-Build h; Wait-Run $changed
    Confirm ((Get-Starts h) -eq 1) 'A change in an included header must be compiled.'
    Set-Content "$fixture/g/Source/Bad.cpp" 'int Good;'
    $fixed=Start-Build g; Wait-Run $fixed
    Confirm ($fixed.ExitCode -eq 0 -and (Get-Starts g) -eq 1) 'The corrected copy was refused.'
    # Force skips the error cache only. A crash before logging must still fail
    # after three attempts and must not erase the earlier compiler error.
    Set-Content "$fixture/f/no-log.txt" ''
    $crashed=Start-Build f 2 '-Force'; Wait-Run $crashed
    $stderr=Get-Content -Raw $crashed.Err
    Confirm ($crashed.ExitCode -eq 159 -and ([regex]::Matches($stderr,'Simulated failure')).Count -eq 3 -and
        $stderr -notmatch 'Traceback' -and (Get-Content -Raw $crashed.Out) -match 'without writing') "Missing-log failure masked: $stderr"
    Remove-Item -LiteralPath "$fixture/f/no-log.txt"
    $cached=Start-Build f; Wait-Run $cached
    Confirm ($cached.ExitCode -eq 6 -and (Get-Starts f) -eq 1 -and (Get-Content -Raw $cached.Out) -match 'C4459') 'Lost known error after tool crash.'
    foreach ($attempt in 1..3) {
        $forced=Start-Build f 2 '-Force'; Wait-Run $forced
        $events=@(Read-Trace | Where-Object Copy -eq 'f')
        Confirm ($forced.ExitCode -eq 6 -and (Get-Starts f) -eq (1+$attempt) -and
            $events[-2].Kind -eq 'start' -and $events[-1].Kind -eq 'end' -and $events[-2].Id -eq $events[-1].Id) "Force attempt $attempt exit $($forced.ExitCode): $(Get-Content -Raw $forced.Out) $(Get-Content -Raw $forced.Err)"
    }
    Confirm (((Get-Content "$trace.limit" | Select-Object -Unique) -join ',') -eq '3') 'The limit of errors did not reach the compiler.'

    # In a long build the edited files compile first, and a mistake there spares the rest.
    New-Copy early
    $obj="$fixture/early/Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors"
    Set-Content "$fixture/early/Source/Wide.h" 'int Wide;'
    foreach ($n in 1..45) { Set-Content "$fixture/early/Source/Part$n.cpp" '#include "Wide.h"'; Set-Content "$obj/Part$n.cpp.obj" 'object' }
    Start-Sleep -Milliseconds 1100
    Set-Content "$fixture/early/Source/Wide.h" 'int Wider;'
    Set-Content "$fixture/early/Source/Part7.cpp" "#include `"Wide.h`"`nBAD"
    $early=Start-Build early; Wait-Run $early
    $firsts=@(Read-Trace | Where-Object { $_.Copy -eq 'early' -and $_.Kind -eq 'first' })
    Confirm ($early.ExitCode -eq 6 -and (Get-Starts early) -eq 0) "A mistake in an edited file did not stop the build early: $(Get-Content -Raw $early.Out) $(Get-Content -Raw $early.Err)"
    Confirm ($firsts.Count -eq 1 -and $firsts[0].Source -eq 'Part7.cpp') "Unexpected first files: $($firsts.Source)"
    Set-Content "$fixture/early/Source/Part7.cpp" '#include "Wide.h"'
    $early=Start-Build early; Wait-Run $early
    Confirm ($early.ExitCode -eq 0 -and (Get-Starts early) -eq 1) "The full build did not follow: $(Get-Content -Raw $early.Out) $(Get-Content -Raw $early.Err)"

    # A monitor that stops the build at its first error leaves no result line. It is not tried again.
    New-Copy watched
    Set-Content "$fixture/watched/monitor.txt" ''
    $watched=Start-Build watched; Wait-Run $watched
    Confirm ($watched.ExitCode -eq 1 -and (Get-Starts watched) -eq 1) "A build stopped at an error was repeated: $(Get-Content -Raw $watched.Out)"

    # One slot: the root passes ahead, the others keep their order, and a killed one loses its place.
    'i','j','k','l','m' | ForEach-Object { New-Copy $_ }
    [void][IO.Directory]::CreateDirectory("$fixture/m/.git")
    Set-Content "$fixture/i/hold.txt" ''
    $holder=Start-Build i 1
    Wait-Until { (Get-Starts i) -eq 1 } 'Copy i did not start.'
    $queue=@()
    foreach ($name in 'j','k','l','m') {
        $run=Start-Build $name 1; $queue+=$run
        Wait-Until { (Get-Content -Raw $run.Out) -match 'Waiting for a build slot' } "Copy $name did not wait."
    }
    $queue[0].Kill()
    Remove-Item "$fixture/i/hold.txt"
    foreach ($run in @($holder)+$queue[1..3]) { Wait-Run $run; Confirm ($run.ExitCode -eq 0) "Unexpected exit: $(Get-Content -Raw $run.Out)" }
    $order=(Read-Trace | Where-Object { $_.Kind -eq 'start' -and $_.Copy -in 'i','j','k','l','m' } | Sort-Object At).Copy -join ''
    Confirm ($order -eq 'imkl') "Expected the order i, m, k, l and found $order."
    New-Copy retry
    Set-Content "$fixture/retry/source.txt" 'edit' -NoNewline
    $retry=Start-Build retry
    Wait-Run $retry
    Confirm ($retry.ExitCode -eq 0 -and (Get-Starts retry) -eq 2) 'Changed source did not force one dependency retry.'
    $pending="$fixture/retry/Intermediate/PryorsEditor.pending"
    Confirm (!(Test-Path $pending)) 'Verified module stayed pending.'
    Set-Content "$fixture/retry/source.txt" 'broken' -NoNewline
    $failure=Start-Build retry
    Wait-Run $failure
    Confirm ($failure.ExitCode -eq 6 -and (Test-Path $pending)) 'Failure left an eligible DLL.'
    Set-Content "$fixture/retry/source.txt" 'recovered' -NoNewline
    $recovery=Start-Build retry
    Wait-Run $recovery
    Confirm ($recovery.ExitCode -eq 0 -and !(Test-Path $pending)) 'Recovery failed.'
    # A successful compiler exit is insufficient when the resulting manifest is wrong.
    Set-Content "$fixture/retry/Binaries/Win64/UnrealEditor.modules" '{"Modules":{"Pryors":"UnrealEditor-Pryors-Win64-DebugGame.dll"}}'
    $invalid=Start-Build retry
    Wait-Run $invalid
    Confirm ($invalid.ExitCode -ne 0 -and (Test-Path $pending)) 'DebugGame passed Development verification.'
    'Build queue checks passed.'
} catch {
    $failed=$true
    Write-Warning "Preserving queue evidence at $fixture"
    throw
} finally {
    foreach ($run in $runs) { if (!$run.HasExited) { $run.Kill() } }
    Read-Trace | Select-Object -ExpandProperty Id -Unique | ForEach-Object {
        Get-Process -Id $_ -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$((Get-Item $fixture).FullName)*" } | Stop-Process -Force
    }
    Start-Sleep -Milliseconds 300
    # The line and the remembered errors live in the temporary folder, under the key of this engine.
    $sha=[Security.Cryptography.SHA1]::Create()
    $engine=Join-Path (Get-Item -LiteralPath $fixture).FullName 'engine/Engine'
    $key=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes((Get-Item -LiteralPath $engine).FullName.ToLowerInvariant()))) -replace '-').Substring(0,16)
    Get-ChildItem -Path (Join-Path ([IO.Path]::GetTempPath()) "Pryors-Build-$key*") | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    if (!$failed) { Remove-Item -LiteralPath $fixture -Recurse -Force -ErrorAction SilentlyContinue }
}
