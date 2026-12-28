[CmdletBinding()]
param(
    [switch]$Pair,
    [switch]$CarCamera,
    [switch]$DebugGame,
    [switch]$Render,
    [switch]$Atelier,
    [switch]$NoCapture,
    [string]$CaptureDirectory,
    [switch]$WithAudio,
    [switch]$RemoteMotion,
    [switch]$ClientLocomotion,
    [switch]$Accessories,
    [ValidateSet('Duel','NaturalImpacts','Pass','Balcony','ViewTest','Facets','Settings','Drift','DriftExit','Coast','Contacts','FleetNet','FleetChain','FleetLamps','ShoulderTest','LocomotionTest','CameraStudy')][string]$Scenario='Pass',
    [string]$EngineRoot=$env:UE_ROOT,
    [string]$Executable,
    [int]$Port=17847,
    [ValidateRange(0,200)][int]$LagMs=0,
    [ValidateSet(30,60,120)][int]$Fps=60,
    # Window size as WIDTHxHEIGHT, e.g. 1280x960 to check 4:3 stretched play.
    [ValidatePattern('^\d{3,4}x\d{3,4}$')][string]$Resolution,
    # Extra command-line switches for every process, e.g. '-LocomotionGASP' for the A/B study.
    [ValidatePattern('^(\s*-[A-Za-z][A-Za-z0-9_.=]*)*\s*$')][string]$Extra
)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Queued.ps1')
if (!$env:PRYORS_IN_QUEUE) {
    Invoke-PryorsQueuedTest $PSCommandPath $PSBoundParameters (1 + [int]$Pair.IsPresent)
    return
}
# The full shoulder check needs the mirrored pose update, which Unreal skips with NullRHI.
if ($Scenario -eq 'ShoulderTest' -and !$CarCamera -and !$Render) {
    $Render=$true
    if (!$CaptureDirectory) { $NoCapture=$true }
}
if ($RemoteMotion -and (!$Pair -or !$Render -or $Scenario -ne 'ViewTest' -or !$CaptureDirectory)) {
    throw 'RemoteMotion requires ViewTest -Pair -Render -CaptureDirectory.'
}
if ($Scenario -in 'FleetNet','FleetChain','FleetLamps' -and (!$Pair -or !$Render)) { throw 'Fleet tests require -Pair -Render for body mesh comparison.' }
if ($Scenario -in 'ShoulderTest','CameraStudy' -and $Pair) { throw "$Scenario uses a standalone runner." }
if ($ClientLocomotion -and (!$Pair -or $Scenario -ne 'LocomotionTest')) { throw 'ClientLocomotion requires LocomotionTest -Pair.' }
if ($Accessories -and (!$Pair -or !$Render -or $Scenario -ne 'ViewTest')) { throw 'Accessories requires ViewTest -Pair -Render.' }
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'Pryors.uproject'
$version=(Get-Content -Raw -Encoding utf8 -LiteralPath $project | ConvertFrom-Json).EngineAssociation
$prefix=''
if ($DebugGame -and $Executable) { throw 'DebugGame uses the project editor.' }
if (!$Executable) {
    if (!$EngineRoot) {
        $EngineRoot=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
    }
    $Executable=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'

    $prefix='"'+$project+'" '
}
if (!(Test-Path -LiteralPath $Executable)) { throw "Missing $Executable" }
if ($CaptureDirectory) {
    if (!$Render -or $NoCapture) { throw 'CaptureDirectory requires Render with captures enabled.' }
    . (Join-Path $PSScriptRoot 'Output.ps1')
    $CaptureDirectory=Resolve-PryorsTestOutput $CaptureDirectory
    if (!(Test-Path -LiteralPath $CaptureDirectory -PathType Container)) { throw 'Expected a capture directory.' }
}
if ($Pair -and (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue)) {
    throw "Port $Port already in use"
}
$run=New-Item -ItemType Directory -Path (Join-Path $root ('output/play-'+[guid]::NewGuid().ToString('N')))
$sessions=@{}
function Start-PryorsTest([string]$Role,[string]$Travel) {
    $log=Join-Path $run.FullName "$Role.log"
    $flags="-game -PryorsWalkthrough -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -NoLogTimes -forcelogflush -windowed -ResX=960 -ResY=600 -ExecCmds=`"t.MaxFPS $Fps`""
    if ($Atelier) {
        if (!$prefix -or !$Render) { throw 'Atelier requires rendering from editor sources.' }
        $flags+=' -PryorsAtelier'
    }
    if ($CarCamera) {
        if ($Scenario -ne 'ShoulderTest') { throw 'CarCamera requires ShoulderTest.' }
        $flags+=' -PryorsCarCamera'
    }
    $flags+=" -Pryors$Scenario"
    if ($Extra) { $flags+=' '+$Extra.Trim() }
    if ($Scenario -in 'FleetChain','FleetLamps') { $flags+=' -PryorsFleetNet' }
    if ($Scenario -eq 'DriftExit') { $flags+=" -PryorsDrift" }
    if ($Scenario -eq 'Settings') { $flags+=' -PryorsKeys' }
    if ($Scenario -eq 'ShoulderTest' -or ($Scenario -eq 'LocomotionTest' -and !$Pair)) { $flags+=" -UseFixedTimeStep -FPS=$Fps" }
    if ($ClientLocomotion) { $flags+=' -PryorsClientLocomotion' }
    if ($RemoteMotion) { $flags+=' -PryorsRemoteMotion' }
    if ($Accessories) {
        # Distinct local preferences. A remote mesh must use the other player's selection.
        $selection=if ($Role -eq 'host') {63} else {42}
        $profile=@('MK4A','PX9S','R880','AWX','KA47','MX7','GR12','VX9','DesertHawk') | ForEach-Object {"[Pryors.Shipyard]:$_=$selection"}
        $flags+=' -PryorsEquippedTest -ini:GameUserSettings:'+($profile -join ',')
    }
    if ($DebugGame) { $flags+=' -Multiprocess' }
    # The settings walkthrough reopens its private UserDir INI to verify persistence.
    if ($DebugGame -and $Scenario -eq 'Settings') { $flags+=' -MultiprocessSaveConfig' }
    if ($prefix) {
        # Another suite can run its own pair without sharing MCP listeners.
        $listener=[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,0)
        try {
            $listener.Start()
            $flags+=" -ModelContextProtocolPort=$($listener.LocalEndpoint.Port)"
        } finally { $listener.Stop() }
    }
    if ($Scenario -eq 'Contacts' -and !$Render) { throw 'Contacts needs -Render for its local effects checks.' }
    if ($Scenario -eq 'CameraStudy') { $flags=$flags.Replace('-ResX=960 -ResY=600','-ResX=1600 -ResY=900') }
    if ($Resolution) { $w,$h=$Resolution.Split('x'); $flags=$flags -replace '-ResX=\d+ -ResY=\d+',"-ResX=$w -ResY=$h" }
    if ($LagMs) { $flags+=" -PktLag=$LagMs" }
    # Contacts needs both effect pools to compare the four material marks.
    if ($Render -and ($Role -ne 'host' -or $muzzle -or $Scenario -in 'Contacts','FleetNet','FleetChain','FleetLamps')) {
        $flags+=' -RenderOffscreen -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384'
        if (!$NoCapture -and $Role -ne 'host') { $flags+=' -PryorsCapture' }
    } else { $flags+=' -nullrhi' }
    if ($WithAudio -and $Role -ne 'host') { $flags=$flags.Replace(' -NoSound ', ' -AudioMixer ') }
    if ($RemoteMotion -and $WithAudio -and $Role -eq 'client') {
        $flags+=' -ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0 -ini:GameUserSettings:[Pryors.MatchSettings]:MasterVolume=100'
    }
    $flags+=' -UserDir="'+(Join-Path $run.FullName $Role)+'"'
    $arg=$prefix+$Travel+' '+$flags+' -abslog="'+$log+'"'
    $sessions[$Role]=& (Join-Path $root 'Tools/Invoke-PryorsEditor.ps1') -FilePath $Executable -ArgumentList $arg
    Write-Output "$Role pid=$($sessions[$Role].Id)"
}
function Read-PryorsResult([string]$Role) {
    $log=Join-Path $run.FullName "$Role.log"
    if (!(Test-Path -LiteralPath $log)) { return '' }
    # A client disconnect can write more than 160 lines between polls.
    if ($Scenario -eq 'ViewTest') {
        return (Select-String -LiteralPath $log -Encoding utf8 -Pattern 'PRYORS_TEST|PRYORS_VIEW|Set new viewmode|missing usage flag|Fatal error|Assertion failed|Error:' |
            Select-Object -Last 60 -ExpandProperty Line) -join "`n"
    }
    if ($Scenario -in 'Duel','NaturalImpacts','Balcony','Coast','Contacts','FleetNet','FleetChain','FleetLamps','ShoulderTest','LocomotionTest') {
        return (Select-String -LiteralPath $log -Encoding utf8 -Pattern 'PRYORS_TEST|PRYORS_FLEET_NET|PRYORS_FLEET_LAMPS|PRYORS_CHECK|PRYORS_TRIAL|PRYORS_CONTACT|PRYORS_HANDLING|PRYORS_PERSPECTIVE|PRYORS_LOCOMOTION|Fatal error|Assertion failed|Error:' |
            Select-Object -Last 60 -ExpandProperty Line) -join "`n"
    }
    return (Get-Content -LiteralPath $log -Tail 160 -Encoding utf8) -join "`n"
}
try {
    $testzone=$Scenario -in 'Duel','NaturalImpacts','Pass','Balcony','Settings','Coast','Drift','DriftExit','CameraStudy','ShoulderTest' -or ($Scenario -eq 'ViewTest' -and !$Pair)
    # Shoulder checks need the same equipped weapon as Live -TestZone, including after leaving a car.
    $muzzle=$Scenario -eq 'Duel' -and $Extra -match '-MuzzleProbe\b'
    $map=if ($Scenario -eq 'ShoulderTest' -or $muzzle) {'/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit'}
         elseif ($Scenario -eq 'Coast' -and $Extra -match '-StreetPost\b') {
             if ($Extra -match '-MarinaPost\b') {'/Game/Pryors/Maps/Marina?Admin?Profile=2'}
             else {'/Game/Pryors/Maps/PortoGaia?Admin?Profile=2'}
         }
         elseif ($testzone) {'/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=0'}
         else {'/Game/Pryors/Maps/PortoGaia'}
    if ($Scenario -eq 'NaturalImpacts' -and (!$Pair -or !$Render)) { throw 'NaturalImpacts requires -Pair -Render.' }
    if ($Scenario -eq 'Duel' -and !$Pair) { throw 'Duel requires a second process (-Pair).' }
    if ($Scenario -eq 'Pass' -and $Pair) { throw "$Scenario uses a standalone runner." }
    if ($Pair) {
        # Keep a build from replacing the DLL between host and client. The
        # editor launcher re-enters this mutex on the same PowerShell thread.
        $gate=$null
        if ($prefix) {
            $gate=[Threading.Mutex]::new($false, 'Local\PryorsEditorStartup')
            try { $null=$gate.WaitOne() } catch [Threading.AbandonedMutexException] { }
        }
        try {
            Start-PryorsTest 'host' "${map}?listen -port=$Port -MULTIHOME=127.0.0.1"
            $startupSeconds=if ($Scenario -eq 'Contacts') { 360 } else { 180 }
            $end=(Get-Date).AddSeconds($startupSeconds)
            do {
                Start-Sleep -Seconds 2
                if ($sessions['host'].HasExited -or (Get-Date) -gt $end) {throw 'Host failed to start'}
            } until (Get-NetUDPEndpoint -LocalPort $Port -OwningProcess $sessions['host'].Id -ErrorAction SilentlyContinue)
            $profile=if ($Scenario -eq 'Duel') {1} else {0}
            Start-PryorsTest 'client' "127.0.0.1:${Port}?Admin?Profile=$profile"
        } finally {
            if ($gate) { $gate.ReleaseMutex(); $gate.Dispose() }
        }
    } else {
        Start-PryorsTest 'solo' $map
    }
    $end=(Get-Date).AddSeconds(300)
    $passed=@{}
    do {
        Start-Sleep -Seconds 2
        foreach ($role in $sessions.Keys) {
            if ($passed[$role]) { continue }
            $recent=Read-PryorsResult $role
            if ($Scenario -eq 'ViewTest' -and $recent -match 'Set new viewmode|missing usage flag') {
                throw "Unexpected renderer change or missing material: $($Matches[0])"
            }
            if ($recent -match 'PRYORS_TEST FAIL|Fatal error|Assertion failed') {
                ($recent -split "`n" | Select-Object -Last 24) | ForEach-Object { Write-Output "$role $_" }
                throw "$role failed"
            } elseif ($recent -match 'PRYORS_TEST PASS.*') {
                Write-Output "$role $($Matches[0])"
                $recent -split "`n" | Select-String 'PRYORS_TRIAL|PRYORS_CONTACT|PRYORS_CHECK|PRYORS_VIEW|PRYORS_SETTINGS|PRYORS_HANDLING|PRYORS_PERSPECTIVE|PRYORS_LOCOMOTION' | ForEach-Object { Write-Output "$role $_" }
                $passed[$role]=$true
            } elseif ($sessions[$role].HasExited) {
                $dialog=Select-String -LiteralPath (Join-Path $run.FullName "$role.log") -Pattern 'Message dialog closed|could not be found|Fatal error' -ErrorAction SilentlyContinue |
                    Select-Object -Last 1 -ExpandProperty Line
                throw "$role exited before confirmation (exit $($sessions[$role].ExitCode)). $dialog"
            }
        }
        if ((Get-Date) -gt $end) {throw 'Timed out'}
    } until ($passed.Count -eq $sessions.Count)
    # Match PryorsFleetNetTest's one-based GarageCars IDs.
    $fleetSize=10
    if ($Scenario -in 'FleetNet','FleetChain') {
        $chain=$Scenario -eq 'FleetChain'
        $count=if ($chain) {4} else {$fleetSize*$fleetSize}
        $label=if ($chain) {'chain'} else {'pair'}
        $rows=@{}
        foreach ($role in 'host','client') {
            $rows[$role]=@(Select-String -LiteralPath (Join-Path $run.FullName "$role.log") -Pattern "PRYORS_FLEET_NET $label=.*" |
                ForEach-Object { $_.Matches[0].Value })
            if ($rows[$role].Count -ne $count) { throw "Incomplete fleet matrix on $role" }
        }
        for ($i=0; $i -lt $count; ++$i) {
            $fleetPair=if ($chain) {"$i"} else {"$([math]::Floor($i/$fleetSize)+1)/$(($i%$fleetSize)+1)"}
            if (!$rows.host[$i].StartsWith("PRYORS_FLEET_NET $label=$fleetPair ") -or $rows.host[$i] -cne $rows.client[$i]) {
                throw "Fleet mismatch $fleetPair host=$($rows.host[$i]) client=$($rows.client[$i])"
            }
            Write-Output $rows.host[$i]
        }
        Write-Output "$Scenario matched $count cases, all body meshes and damage fields."
    }
    if ($Scenario -eq 'FleetLamps') {
        # Every model, on both peers: frontal and side blow, then moved and turned.
        foreach ($role in 'host','client') {
            $rows=@(Select-String -LiteralPath (Join-Path $run.FullName "$role.log") -Pattern 'PRYORS_FLEET_LAMPS trial=.*' |
                ForEach-Object { $_.Matches[0].Value })
            $rows | ForEach-Object { Write-Output "$role $_" }
            if ($rows.Count -ne $fleetSize -or @($rows | Where-Object { $_ -notmatch ' ok=1 ' }).Count) { throw "Parts left the deformed body on $role" }
        }
        Write-Output 'FleetLamps: every part follows the deformed body on host and client.'
    }
    if ($Pair -and $Scenario -eq 'Contacts') {
        # Compare actual material marks and both GT damage states between processes.
        $observations=@{}
        foreach ($role in 'host','client') {
            $lines=(Select-String -LiteralPath (Join-Path $run.FullName "$role.log") -Encoding utf8 -Pattern 'PRYORS_CHECK surface step=|PRYORS_CHECK pair hp=|PRYORS_CHECK pits=' |
                Select-Object -ExpandProperty Line) -join [Environment]::NewLine
            $values=@()
            foreach ($stage in 1..4) {
                $mark=[regex]::Match($lines,"surface step=$stage kind=\d+ point=X=([-.\d]+) Y=([-.\d]+) Z=([-.\d]+)")
                if (!$mark.Success) { throw "Missing $role mark $stage" }
                foreach ($axis in 1..3) { $values+=[double]$mark.Groups[$axis].Value }
            }
            $damage=[regex]::Match($lines,'pair hp=\d+/\d+ dents=[0-9a-f]+/[0-9a-f]+ folds=[0-9a-f]+/[0-9a-f]+')
            if (!$damage.Success) { throw "Missing $role GT pair" }
            $pits=[regex]::Match($lines,'pits=50 anchor=[0-9a-f]{16}')
            if (!$pits.Success) { throw "Missing $role GT surface anchors" }
            $observations[$role]=@{Points=$values; Damage=$damage.Value; Pits=$pits.Value}
        }
        foreach ($idx in 0..11) {
            if ([Math]::Abs($observations.host.Points[$idx]-$observations.client.Points[$idx]) -gt .11) {
                throw "Replicated surface mark differs at coordinate $idx"
            }
        }
        if ($observations.host.Damage -ne $observations.client.Damage) { throw 'Replicated GT damage differs' }
        if ($observations.host.Pits -ne $observations.client.Pits) { throw 'Replicated GT surface anchor differs' }
        Write-Output 'Contacts replicated 4 map marks, 50 GT marks with matching last anchor, and both GT damage states'
    }
    if ($CaptureDirectory -or ($Render -and !$NoCapture -and $Scenario -ne 'Settings')) {
        $shots=Get-ChildItem -LiteralPath $run.FullName -Recurse -File -Filter '*.png' |
            Where-Object { $_.Directory.Name -eq 'Saved' }
        if ($shots -and !$CaptureDirectory) {
            $CaptureDirectory=(New-Item -ItemType Directory -Path (Join-Path $run.Parent.FullName "captures-$($run.Name)")).FullName
            Write-Output "Capturas $CaptureDirectory"
        }
    }
    if ($CaptureDirectory) {
        if (!$shots) { throw 'No screenshots found.' }
        if ($RemoteMotion) {
            if (@($shots | Where-Object { $_.Name -like 'Motion-*.png' -and $_.Length -gt 10000 }).Count -ne 12) {
                throw 'Expected twelve remote motion samples.'
            }
            if ($WithAudio) {
                $mix=Get-ChildItem -LiteralPath $run.FullName -Recurse -File -Filter RemoteMix.wav
                if (!$mix) { throw 'Missing remote mix.' }
                Copy-Item -LiteralPath $mix.FullName -Destination $CaptureDirectory
            }
            Get-ChildItem -LiteralPath $run.FullName -Filter '*.log' |
                Select-String 'InternalLoadLibrary.*UnrealEditor-Pryors-|PRYORS_VIEW|PRYORS_TEST|AudioMixer.*[Uu]nderrun|PktLag=' |
                ForEach-Object { "$($_.Filename) $($_.Line)" } |
                Set-Content -Encoding utf8 -LiteralPath (Join-Path $CaptureDirectory 'motion.log')
            if ($WithAudio) {
                & python -B (Join-Path $PSScriptRoot 'measure_remote.py') $CaptureDirectory
                if ($LASTEXITCODE) { throw 'Remote audio comparison failed.' }
            }
        }
        if ($Scenario -eq 'Settings') {
            foreach ($view in 'Settings','Controls') {
                if (!($shots | Where-Object { $_.BaseName -eq $view -and $_.Length -gt 10000 })) {
                    throw "Missing or empty settings capture $view"
                }
            }
        }
        $shots | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $CaptureDirectory }
    }
} catch {
    Save-PryorsFailure $run $_ $PSCommandPath $PSBoundParameters
    foreach ($role in $sessions.Keys) {
        (Read-PryorsResult $role) -split "`n" | Select-String 'PRYORS_FLEET_NET|PRYORS_TRIAL|PRYORS_CONTACT|PRYORS_CHECK|PRYORS_TEST|PRYORS_VIEW|PRYORS_FALL|PRYORS_SETTINGS|PRYORS_PERSPECTIVE|PRYORS_LOCOMOTION|Error:|Fatal|Failed to load|Warning:' | Select-Object -Last 32 | ForEach-Object { Write-Output "$role $_" }
    }
    throw
} finally {
    foreach ($session in $sessions.Values) {
        if (!$session.HasExited) { $session.Kill(); $session.WaitForExit() }
    }
    $cleanup=(Resolve-Path -LiteralPath $run.FullName).Path
    $artifacts=(Resolve-Path -LiteralPath (Join-Path $root 'output')).Path
    if ([System.IO.Path]::GetDirectoryName($cleanup) -eq $artifacts -and
        [System.IO.Path]::GetFileName($cleanup) -match '^play-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $cleanup -Recurse -Force
    }
}
