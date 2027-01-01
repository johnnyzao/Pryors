[CmdletBinding()]
param(
    [string]$Project,
    [string]$Target='PryorsEditor',
    [ValidateSet('Development','DebugGame')][string]$Configuration='Development',
    [string]$EngineRoot=$env:UE_ROOT,
    [ValidateRange(1,4)][int]$Slots=1,
    [ValidateRange(1,16)][int]$Actions=6,
    [ValidateRange(0,64)][int]$SpareMemoryGB=8,
    [ValidateRange(0,30)][int]$StartGap=3,
    [ValidateRange(1,1000)][int]$StopAfter=3,
    [switch]$Force,
    [string[]]$ExtraArgs=@()
)
# Build queue shared by every session. Serialize copies by default.
# Requests for the same copy never kill each other: those that arrive during a build
# wait, then share a single build that already includes everybody's saved changes.
# Slots go to the root first and then in order of arrival. A copy whose files have just failed
# elsewhere is refused with the error, and a build stops once $StopAfter files have failed.
$ErrorActionPreference='Stop'
$requested=[DateTime]::UtcNow.Ticks
if (!$Project) { $Project=Join-Path (Split-Path -Parent $PSScriptRoot) 'Pryors.uproject' }
$Project=(Get-Item -LiteralPath $Project).FullName
$reservation=Join-Path (Split-Path -Parent $Project) 'RESERVED.json'
$waitingSince=[DateTime]::UtcNow
while (Test-Path -LiteralPath $reservation) {
    $holder=(Get-Content -Raw -LiteralPath $reservation | ConvertFrom-Json).for
    if ($holder -notlike 'Integration *' -or $holder -eq $env:PRYORS_SESSION) { break }
    if ($holder -notlike 'Integration temporary *' -or ([DateTime]::UtcNow-$waitingSince).TotalMinutes -gt 40) {
        throw 'Copy reserved by integration. Check Tools/Integration.py status before requesting a build.'
    }
    if (!$waitingForCopy) { Write-Host 'Waiting for the preserved inputs of this copy to be restored.'; $waitingForCopy=$true }
    Start-Sleep -Seconds 3
    $requested=[DateTime]::UtcNow.Ticks
}
if (!$EngineRoot) {
    $EngineRoot=(Get-ItemProperty 'HKLM:/SOFTWARE/EpicGames/Unreal Engine/5.9' -ErrorAction SilentlyContinue).InstalledDirectory
}
if (!$EngineRoot) { throw 'Unreal Engine 5.9 not found. Use -EngineRoot.' }
$engine=(Get-Item -LiteralPath (Join-Path $EngineRoot 'Engine')).FullName
$ubt=Join-Path $engine 'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'
$dotnet=Get-ChildItem -Path (Join-Path $engine 'Binaries/ThirdParty/DotNet/*/win-x64/dotnet.exe') | Select-Object -Last 1
if (!$dotnet -or !(Test-Path -LiteralPath $ubt)) { throw "UnrealBuildTool missing in $engine." }

$sha=[Security.Cryptography.SHA1]::Create()
function Get-Key([string]$Text) {
    ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Text.ToLowerInvariant()))) -replace '-').Substring(0,16)
}
function Wait-Mutex([Threading.Mutex]$Mutex,[int]$Milliseconds) {
    # A killed session abandons its mutex. Windows hands it to the next one in line.
    try { $Mutex.WaitOne($Milliseconds) } catch [Threading.AbandonedMutexException] { $true }
}
function Wait-StartGap {
    # UnrealBuildTool opens one fixed trace file per machine as it starts, so two
    # simultaneous starts can crash. Spacing them out is enough.
    $gate=[Threading.Mutex]::new($false,"Local\Pryors-Build-$(Get-Key $engine)-Start")
    while (!(Wait-Mutex $gate 5000)) { }
    try {
        $stamp=Join-Path ([IO.Path]::GetTempPath()) "Pryors-Build-$(Get-Key $engine).start"
        $age=if (Test-Path -LiteralPath $stamp) { ([DateTime]::UtcNow-(Get-Item -LiteralPath $stamp).LastWriteTimeUtc).TotalSeconds } else { $StartGap }
        if ($age -ge 0 -and $age -lt $StartGap) { Start-Sleep -Milliseconds ([int](($StartGap-$age)*1000)) }
        Set-Content -LiteralPath $stamp -Value $PID
    } finally { $gate.ReleaseMutex(); $gate.Dispose() }
}
function Get-ForeignBuild {
    # Builds started outside this queue (Build.bat, Live Coding) or left behind by a killed session.
    Get-CimInstance Win32_Process -Filter "Name='dotnet.exe' OR Name='cmd.exe'" | Where-Object {
        $_.CommandLine -match 'UnrealBuildTool\.dll|Build\.bat' -and
        $_.CommandLine.Replace('/','\').IndexOf($Project,[StringComparison]::OrdinalIgnoreCase) -ge 0
    }
}

# A game or test left open keeps the old DLL loaded. Windows still lets it be renamed: whoever
# has it open carries on with the old one and the linker writes the new one in its place.
$binaries=Join-Path (Split-Path -Parent $Project) 'Binaries/Win64'
function Move-HeldModule {
    [void][IO.Directory]::CreateDirectory($retired)
    # Copies that nobody has open any more.
    Get-ChildItem -LiteralPath $retired -File | Remove-Item -Force -ErrorAction SilentlyContinue
    foreach ($file in 'UnrealEditor-Pryors.dll','UnrealEditor-Pryors.pdb') {
        $path=Join-Path $binaries $file
        if (!(Test-Path -LiteralPath $path)) { continue }
        try { [IO.File]::Open($path,'Open','ReadWrite','None').Dispose() } catch {
            $aside=Join-Path $retired ("{0}-{1}" -f [DateTime]::UtcNow.Ticks,$file)
            try { [IO.File]::Move($path,$aside) } catch { Write-Host "Could not set $file aside: $($_.Exception.Message)"; continue }
            Write-Host "$file is in use by an open game or test. Set aside, and they keep the old version."
            [PSCustomObject]@{Path=$path;Aside=$aside}
        }
    }
}
$shared=Join-Path ([IO.Path]::GetTempPath()) "Pryors-Build-$(Get-Key $engine)"
$line="$shared-line"
$failures="$shared-failures"
$errors=Join-Path $PSScriptRoot 'KnownErrors.py'
# The root has its own .git folder. Copies have none and worktrees have a .git file.
$isRoot=Test-Path -LiteralPath (Join-Path (Split-Path -Parent $Project) '.git') -PathType Container
$ticket=$null
function New-Ticket {
    [void][IO.Directory]::CreateDirectory($line)
    # An hour ahead puts the root first without letting it hold back an older request for ever.
    $rank=$requested-$(if ($isRoot) { [TimeSpan]::TicksPerHour } else { 0 })
    $path=Join-Path $line ('{0:D20}-{1}.txt' -f $rank,$PID)
    Set-Content -LiteralPath $path -Value $Project -Encoding utf8
    $path
}
function Test-Turn {
    foreach ($file in Get-ChildItem -LiteralPath $line -Filter '*.txt' | Sort-Object Name) {
        if ($file.FullName -eq $ticket) { return $true }
        $owner=Get-Process -Id ([int]($file.BaseName -split '-')[1]) -ErrorAction SilentlyContinue
        # A closed session loses its place. A later process may have taken its number.
        $alive=$owner -and $(try { $owner.StartTime -le $file.CreationTime } catch { $true })
        if ($alive) { return $false }
        Remove-Item -LiteralPath $file.FullName -Force -ErrorAction SilentlyContinue
    }
    # Somebody cleaned the folder. Take the place back.
    $script:ticket=New-Ticket
    $false
}
function Test-CodeError {
    # An error in the code, not a compiler that broke or ran out of memory.
    (Test-Path -LiteralPath $log) -and
        (Select-String -LiteralPath $log -Pattern '\.(cpp|h|inl)\(\d+(,\d+)?\): (fatal )?error (?!C(1001|1002|1060|1063|1069|1076|1083|1090|1102|1201|3859):)C\d+' -Quiet)
}
function Test-KnownError {
    if ($Force -or !$standard) { return $false }
    & python $errors check --project $Project --store $failures | Out-Host
    if ($LASTEXITCODE -ne 3) { return $false }
    & python -B $bulk rejected --root $bulkRoot --pid $PID | Out-Host
    return $true
}
$state=Join-Path (Split-Path -Parent $Project) 'Intermediate/BuildQueue'
$retired=Join-Path $state 'held'
[void][IO.Directory]::CreateDirectory($state)
$name="$Target-$Configuration-$(Get-Key ($ExtraArgs -join ' '))"
$last=Join-Path $state "$name.json"
$log=Join-Path $state "$name.log"
$own=[Threading.Mutex]::new($false,"Local\Pryors-Build-$(Get-Key $Project)")
$slot=$null
$held=$false
$code=1
$bulk=Join-Path $PSScriptRoot 'Bulk.py'
$bulkRoot=Split-Path -Parent $Project
. (Join-Path $PSScriptRoot 'EditorGate.ps1')
function Get-PryorsSourceState([string]$root) {
    $files=Get-ChildItem -LiteralPath (Join-Path $root 'Source') -Recurse -File |
        Where-Object Extension -in '.h','.hpp','.cpp','.inl','.cs' | Sort-Object FullName
    $sha=[Security.Cryptography.SHA256]::Create()
    try {
        foreach ($file in $files) {
            $hash=$sha.ComputeHash([IO.File]::ReadAllBytes($file.FullName))
            "$($file.FullName) $($file.LastWriteTimeUtc.Ticks) $([Convert]::ToBase64String($hash))"
        }
    } finally { $sha.Dispose() }
}
$verify=$Target -eq 'PryorsEditor' -and $Configuration -eq 'Development'
$standard=$verify -and !$ExtraArgs.Count
$gate=$null
$registered=$false
try {
    $held=Wait-Mutex $own 0
    if (!$held) {
        Write-Host 'Another session is compiling this copy. Waiting to include these changes in the next build.'
        while (!(Wait-Mutex $own 5000)) { }
        $held=$true
    }
    $done=if (Test-Path -LiteralPath $last) { try { Get-Content -Raw -LiteralPath $last | ConvertFrom-Json } catch { } }
    if ($done -and [long]$done.Started -ge $requested) {
        # It started after this request, so it read the same saved files.
        Write-Host "Already covered by a build that started after this request. Log: $log"
        if (Test-Path -LiteralPath $log) {
            Get-Content -LiteralPath $log | Select-String -Pattern 'error|^Result:' | Select-Object -First 30 | ForEach-Object { Write-Host $_.Line }
        }
        $code=[int]$done.Code
    } elseif (Test-KnownError) {
        $code=6
    } else {
        $told=$false
        while ($other=Get-ForeignBuild) {
            if (!$told) { Write-Host "Waiting for a build outside the queue (PID $(@($other.ProcessId) -join ', '))."; $told=$true }
            Start-Sleep -Seconds 2
        }
        $told=$false
        $ticket=New-Ticket
        $probe=$null
        if ($standard -and !$Force) {
            $checker=Join-Path $PSScriptRoot 'Check.ps1'
            $probe=@{Project=$Project;Ticket=$ticket;Queue=$shared;Engine=$engine;State=@{}}
        }
        try {
        while (!$slot) {
            if (Test-Turn) { for ($i=1; $i -le $Slots -and !$slot; $i++) {
                # The first slot is always usable. The others need memory to spare.
                if ($i -gt 1 -and $SpareMemoryGB -gt 0) {
                    # CIM reports KiB. Pagefile capacity cannot keep compiler working sets resident.
                    $memory=Get-CimInstance Win32_OperatingSystem
                    $minimumKiB=$SpareMemoryGB*1MB
                    if ($memory.FreePhysicalMemory -lt $minimumKiB -or
                        $memory.FreeVirtualMemory -lt ($minimumKiB + $Actions*3MB)) { break }
                }
                $candidate=[Threading.Mutex]::new($false,"Local\Pryors-Build-$(Get-Key $engine)-Slot-$i")
                if (Wait-Mutex $candidate 0) { $slot=$candidate } else { $candidate.Dispose() }
            } }
            if (!$slot) {
                if (!$told) { Write-Host "Waiting for a build slot (up to $Slots at once, while memory allows)."; $told=$true }
                # Advisory only. Keep the existing poll interval, even on checker failure.
                $poll=[Diagnostics.Stopwatch]::StartNew()
                if ($probe) { try { & $checker @probe } catch {} }
                Start-Sleep -Milliseconds ([Math]::Max(0,1000-[int]$poll.ElapsedMilliseconds))
            }
        }
        } finally {
            if ($probe) { try { & $checker @probe -Stop } catch {} }
        }
        Remove-Item -LiteralPath $ticket -Force -ErrorAction SilentlyContinue
        $ticket=$null
        # The same files may have failed elsewhere while this one waited.
        if (Test-KnownError) { $code=6; exit $code }
        $operation=if ($standard) { 'start' } else { 'check' }
        & python $bulk $operation --root $bulkRoot --pid $PID
        if ($LASTEXITCODE) { throw 'Bulk: build deferred. Check Tools/Bulk.py status.' }
        $registered=$standard
        $env:DOTNET_ROOT=$dotnet.DirectoryName
        $env:DOTNET_MULTILEVEL_LOOKUP='0'
        $env:DOTNET_ROLL_FORWARD='LatestMajor'
        # UnrealBuildTool reads this one only from its configuration, which accepts variables.
        $env:UnrealBuildTool_ParallelExecutor__StopCompilationAfterNumErrors="$StopAfter"
        # Build.bat and the default UBT mutex put every copy in one machine-wide line.
        # The locks above replace them.
        Push-Location (Join-Path $engine 'Source')
        try {
            $moved=@()
            $compileArgs=@($ExtraArgs)
            if ($standard -and (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue)) {
                do { $suffix=Get-Random -Minimum 1000 -Maximum 9999 }
                while (Test-Path -LiteralPath "$binaries/UnrealEditor-Pryors-$suffix.dll")
                $compileArgs+="-ModuleWithSuffix=Pryors,$suffix"
            }
            if ($verify) {
                $gate=New-PryorsStartupGate $bulkRoot
                while (!(Wait-Mutex $gate 5000)) { }
                $pending=Join-Path $bulkRoot 'Intermediate/PryorsEditor.pending'
                [IO.File]::WriteAllText($pending,[string]$PID)
            }
            for ($attempt=1; $attempt -le 2; $attempt++) {
                if ($verify) { $before=@(Get-PryorsSourceState $bulkRoot) }
                for ($try=1; $try -le 3; $try++) {
                    Wait-StartGap
                    if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log }
                    $started=[DateTime]::UtcNow.Ticks
                    & $dotnet.FullName $ubt $Target Win64 $Configuration "-Project=$Project" -NoMutex -NoHotReloadFromIDE -NoEngineChanges "-MaxParallelActions=$Actions" "-Log=$log" @compileArgs | Out-Host
                    $code=$LASTEXITCODE
                    if ($code -and $try -lt 3 -and (Test-Path -LiteralPath $log) -and
                        (Select-String -LiteralPath $log -Pattern 'LNK1104.*UnrealEditor-Pryors\.(dll|pdb)|LNK1201' -Quiet)) {
                        $aside=@(Move-HeldModule)
                        if ($aside.Count) { $moved+=$aside; Write-Host 'Linking again.'; continue }
                    }
                    # A real compile error ends with a Result line. Without one, the tool itself crashed.
                    if (!$code -or ((Test-Path -LiteralPath $log) -and (Select-String -LiteralPath $log -Pattern '^Result:' -Quiet))) { break }
                    # A build monitor may stop the build at its first error. Trying again would only repeat it.
                    if (Test-CodeError) { Write-Host 'Stopped at an error in the code.'; break }
                    if ($try -lt 3) { Write-Host "UnrealBuildTool stopped before finishing (exit $code). Trying again." }
                }
                if ($code -or !$verify) { break }
                try {
                    if (Compare-Object $before @(Get-PryorsSourceState $bulkRoot) -CaseSensitive) {
                        throw 'Pryors source changed during compilation.'
                    }
                    $manifest=Join-Path $binaries 'UnrealEditor.modules'
                    $moduleName=(Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json).Modules.Pryors
                    if ($moduleName -notmatch '^UnrealEditor-Pryors(-[0-9]+)?\.dll$') { throw 'Missing Development module.' }
                    $module=Get-Item -LiteralPath (Join-Path $binaries $moduleName)
                    if (!$module.Length) { throw 'Empty Development module.' }
                    & (Join-Path $PSScriptRoot 'Test-PryorsObjects.ps1') -Module $module
                    Remove-Item -LiteralPath $pending
                    break
                } catch {
                    $code=1
                    if ($attempt -eq 2) { throw }
                    Write-Warning "$($_.Exception.Message) Rechecking dependencies and rebuilding once."
                    if ($compileArgs -notcontains '-NoUBTMakefiles') { $compileArgs+='-NoUBTMakefiles' }
                }
            }
        } finally {
            Pop-Location
            foreach ($item in $moved) {
                if (!(Test-Path -LiteralPath $item.Path)) { Move-Item -LiteralPath $item.Aside -Destination $item.Path }
            }
        }
        # A memory of errors is a help. If it fails, the result of the build still counts.
        if ($standard -and $code) {
            if (Test-Path -LiteralPath $log -PathType Leaf) {
                & python $errors record --project $Project --store $failures --log $log --started $started | Out-Host
            } else {
                Write-Warning "UnrealBuildTool exited $code without writing $log. Retaining known errors."
            }
        }
        elseif ($standard) { & python $errors clear --project $Project --store $failures | Out-Host }
        [PSCustomObject]@{Started=$started;Code=$code} | ConvertTo-Json | Set-Content -LiteralPath $last -Encoding utf8
    }
} catch {
    $code=1
    throw
} finally {
    if ($gate) { $gate.ReleaseMutex(); $gate.Dispose() }
    if ($ticket) { Remove-Item -LiteralPath $ticket -Force -ErrorAction SilentlyContinue }
    if ($registered) {
        $result=if ($code -eq 0) { 'success' } else { 'failure' }
        & python $bulk $result --root $bulkRoot --pid $PID
        if ($LASTEXITCODE) { $code=1 }
    }
    if ($slot) { $slot.ReleaseMutex(); $slot.Dispose() }
    if ($held) { $own.ReleaseMutex() }
    $own.Dispose()
    $sha.Dispose()
}
exit $code
