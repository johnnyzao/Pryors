[CmdletBinding()]
param([string]$EngineRoot=$env:UE_ROOT,[string]$ProjectRoot,[ValidateRange(1024,65520)][int]$Port=17986,
    [ValidateRange(0,200)][int]$LagMs=0,[switch]$WithAudio,[switch]$KeepLogs)
$ErrorActionPreference='Stop'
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
function Start-BoutPeer([string]$role,[string]$travel) {
    $log=Join-Path $dir "$role.log"
    $options='-PryorsBoutNet -NoBots -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -forcelogflush -multiprocess -NoSaveConfig -NoAssetRegistryCacheWrite'
    $options+=' -ModelContextProtocolPort='+($Port+10+$jobs.Count)+' -UserDir="'+(Join-Path $dir $role)+'" -abslog="'+$log+'"'
    if ($WithAudio -and $role -ne 'server') { $options=$options.Replace(' -NoSound ', ' -AudioMixer ') }
    if ($LagMs) { $options+=" -PktLag=$LagMs" }
    $arguments='"'+$project+'" '+$travel+' '+$options
    $jobs[$role]=& (Join-Path $PSScriptRoot '../Tools/Invoke-PryorsEditor.ps1') -FilePath $exe -ArgumentList $arguments -ProjectRoot $ProjectRoot -ModuleTimeoutSeconds 480
}
if (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { throw "Port $Port busy" }
$dir=(New-Item -ItemType Directory -Path (Join-Path $root ('output/bout-net-'+[guid]::NewGuid().ToString('N')))).FullName
try {
    Start-BoutPeer server "/Game/Pryors/Maps/TestZone?Admin?Parque -server -nullrhi -port=$Port -MULTIHOME=127.0.0.1"
    $end=(Get-Date).AddSeconds(480)
    do {
        Start-Sleep -Seconds 1
        if ($jobs.server.HasExited -or (Get-Date) -gt $end) { throw 'Server startup failed' }
    } until (Get-NetUDPEndpoint -LocalPort $Port -OwningProcess $jobs.server.Id -ErrorAction SilentlyContinue)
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
            $events=@(Select-String -LiteralPath $log -Pattern 'BOUT_NET |Fatal error|Assertion failed|Ensure condition failed' | ForEach-Object { $_.Line })
            if ($events -match 'FAIL|Fatal error|Assertion failed|Ensure condition failed') { throw "$role failed" }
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
    if (!$KeepLogs -and (Split-Path -Parent $dir) -eq (Join-Path $root 'output') -and (Split-Path -Leaf $dir) -match '^bout-net-[a-f0-9]{32}$') {
        Remove-Item -LiteralPath $dir -Recurse -Force
    }
}
