[CmdletBinding()]
param([string]$EngineRoot=$env:UE_ROOT,[string]$ProjectRoot,[ValidateRange(1024,65520)][int]$Port=17986,
    [ValidateRange(0,200)][int]$LagMs=0,[switch]$Book,[switch]$WithAudio,[switch]$KeepLogs,[string]$CheckBookLogs)
$ErrorActionPreference='Stop'
$bookFailure='\bFAIL\b|Fatal error|Assertion failed|Ring omitted'
function Test-BookLogs([string]$dir) {
    $events=@(Get-ChildItem -LiteralPath $dir -Filter '*.log' | Select-String 'BOOK_NET |BOOK_REPLY |Fatal error|Assertion failed|Ring omitted' | ForEach-Object { $_.Line })
    if ($events -match $bookFailure) { throw 'Book test failed' }
    if (!($events -match 'returning owner balance confirmed')) { throw 'No reconnect' }
    foreach ($need in 'Fighters cannot bet','Bets closed','disconnect','both left and refunded','fresh late attempt','Your side is fighting','Account changed','owner walking','server walkable and walked','Payment pending','Try again','Check your balance','Notes in practice account','pack=9750 safe=250') {
        if (!($events -match $need)) { throw "Missing $need" }
    }
    if (!(Select-String -Quiet -LiteralPath (Join-Path $dir 'server.log') -Pattern 'BOOK_NET PASS by owner')) { throw 'Saved accounts not verified' }
    if (!(Select-String -Quiet -LiteralPath (Join-Path $dir 'returning.log') -Pattern 'BOOK_REPLY Check your balance')) { throw 'Delayed exchange replay not refused' }
    Write-Output 'PASS book, reconnect and settlement by owner'
}
if ($CheckBookLogs) { Test-BookLogs $CheckBookLogs; return }
$root=Split-Path -Parent $PSScriptRoot
if (!$ProjectRoot) { $ProjectRoot=$root }
$ProjectRoot=(Get-Item -LiteralPath $ProjectRoot).FullName
$project=Join-Path $ProjectRoot 'Pryors.uproject'
if (!$EngineRoot) {
    $version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $EngineRoot=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
}
$exe=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$jobs=@{}
function Start-BoutPeer([string]$role,[string]$travel,[string]$user=$role) {
    $log=Join-Path $dir "$role.log"
    $options='-PryorsBoutNet -NoBots -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -forcelogflush -multiprocess -NoSaveConfig -NoAssetRegistryCacheWrite'
    if ($Book) { $options=$options.Replace('-PryorsBoutNet','-PryorsBookNet') }
    $options+=' -ModelContextProtocolPort='+($Port+10+$jobs.Count)+' -UserDir="'+(Join-Path $dir $user)+'" -abslog="'+$log+'"'
    if ($WithAudio -and $role -ne 'server') { $options=$options.Replace(' -NoSound ', ' -AudioMixer ') }
    if ($LagMs) { $options+=" -PktLag=$LagMs" }
    $arguments='"'+$project+'" '+$travel+' '+$options
    $jobs[$role]=& (Join-Path $PSScriptRoot '../Tools/Invoke-PryorsEditor.ps1') -FilePath $exe -ArgumentList $arguments -ProjectRoot $ProjectRoot -ModuleTimeoutSeconds 480
}
if (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { throw "Port $Port busy" }
$dir=(New-Item -ItemType Directory -Path (Join-Path $root ('output/pipas-apostas/bout-net-'+[guid]::NewGuid().ToString('N')))).FullName
try {
    if ($Book) {
        Start-BoutPeer server "/Game/Pryors/Maps/TestZone?Admin?Parque?listen?Alpha?Profile=0 -game -nullrhi -port=$Port -MULTIHOME=127.0.0.1"
    } else {
    Start-BoutPeer server "/Game/Pryors/Maps/TestZone?Admin?Parque -server -nullrhi -port=$Port -MULTIHOME=127.0.0.1"
    }
    $end=(Get-Date).AddSeconds(480)
    do {
        Start-Sleep -Seconds 1
        if ($jobs.server.HasExited -or (Get-Date) -gt $end) { throw 'Server startup failed' }
    } until (Get-NetUDPEndpoint -LocalPort $Port -OwningProcess $jobs.server.Id -ErrorAction SilentlyContinue)
    if ($Book) {
        foreach ($profile in 0,1,2) {
            Start-BoutPeer "player$profile" ('127.0.0.1:'+$Port+'?Profile=0 -game -nullrhi -ExecCmds="t.MaxFPS 45"')
        }
        $end=(Get-Date).AddSeconds(180)
        do {
            Start-Sleep -Seconds 2
            $events=@(Get-ChildItem -LiteralPath $dir -Filter '*.log' | Select-String 'BOOK_NET |BOOK_REPLY |Fatal error|Assertion failed|Ring omitted' | ForEach-Object { $_.Line })
            if ($events -match $bookFailure -or $jobs.server.HasExited -or (Get-Date) -gt $end) { throw 'Book test failed' }
            if (!$jobs.ContainsKey('returning') -and ($events -match 'BOOK_NET disconnect')) {
                foreach ($role in 'player0','player1','player2') {
                    if (!$jobs[$role].HasExited -or !(Select-String -Quiet -LiteralPath (Join-Path $dir "$role.log") -Pattern 'BOOK_NET disconnect')) { continue }
                    Start-BoutPeer 'returning' ('127.0.0.1:'+$Port+'?Profile=0 -game -nullrhi -BookReturn -ExecCmds="t.MaxFPS 45"') $role
                    break
                }
            }
        } until (($events -match 'BOOK_NET PASS') -and ($events -match 'returning owner balance confirmed'))
        $events
        Test-BookLogs $dir
        return
    }
    foreach ($profile in 0,1) {
        Start-BoutPeer "player$profile" ('127.0.0.1:'+$Port+'?Profile='+$profile+' -game -RenderOffscreen -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384 -windowed -ResX=960 -ResY=540 -ExecCmds="t.MaxFPS 45"')
    }
    $end=(Get-Date).AddSeconds(420)
    do {
        Start-Sleep -Seconds 1
        $passed=@()
        foreach ($role in $jobs.Keys) {
            if ($jobs[$role].HasExited) { throw "$role exited" }
            $log=Join-Path $dir "$role.log"
            if (!(Test-Path -LiteralPath $log)) { continue }
            $events=@(Select-String -LiteralPath $log -Pattern 'BOUT_NET |Fatal error|Assertion failed|Ensure condition failed|Ring omitted' | ForEach-Object { $_.Line })
            if ($events -match 'FAIL|Fatal error|Assertion failed|Ensure condition failed|Ring omitted') { throw "$role failed" }
            $passed+=@($events -match 'BOUT_NET PASS ')
        }
        if ((Get-Date) -gt $end) { throw 'Bout test timed out' }
    } until ($passed.Count -eq 3)
    foreach ($peer in 'server','puncher','guard') {
        if (($passed -match "role=$peer ").Count -ne 1) { throw "Missing $peer result" }
    }
    $passed
    Write-Output "PASS guard, open punches, rounds and health given back. Requested lag $LagMs ms"
} catch {
    $KeepLogs=$true
    foreach ($role in $jobs.Keys) {
        Select-String -LiteralPath (Join-Path $dir "$role.log") -Pattern 'BOUT_NET |PRYORS_BOUT|Error:|Fatal|Failure|Join succeeded|Join request' -ErrorAction SilentlyContinue |
            Select-Object -Last 12 -ExpandProperty Line
    }
    throw
} finally {
    foreach ($p in $jobs.Values) { if (!$p.HasExited) { $p.Kill(); $p.WaitForExit() } }
    if ($KeepLogs) { Write-Output "Logs $dir" }
    if (!$KeepLogs -and (Split-Path -Parent $dir) -eq (Join-Path $root 'output/pipas-apostas') -and (Split-Path -Leaf $dir) -match '^bout-net-[a-f0-9]{32}$') {
        Remove-Item -LiteralPath $dir -Recurse -Force
    }
}
