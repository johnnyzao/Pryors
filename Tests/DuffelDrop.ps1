# python Tools/RunTest.py -n 2 -- Tests/DuffelDrop.ps1
param([int]$Port=18437,[string]$EngineRoot=$env:UE_ROOT,[switch]$MountSwap,[switch]$Expiry,[switch]$LastBag,[string]$OutputFolder="output")
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if (!$EngineRoot) {
    $EngineRoot=(Get-ItemProperty 'HKLM:/SOFTWARE/EpicGames/Unreal Engine/5.9').InstalledDirectory
}
$exe=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$dir=(New-Item -ItemType Directory -Path (Join-Path (Join-Path $root $OutputFolder) ('duffel-net-'+[guid]::NewGuid().ToString('N')))).FullName
Write-Output $dir
$jobs=@{}
function Start-DuffelPeer([string]$role,[string]$url) {
    $argsList=@(
        ('"'+(Join-Path $root 'Pryors.uproject')+'"'),$url,'-game','-RenderOffscreen','-windowed','-ResX=1280','-ResY=720',
        '-PryorsDamageNet','-PryorsDropNet','-NoSound','-nosplash','-nop4','-NoLiveCoding','-unattended','-NoSteam',
        '-NoAnalytics','-NoCrashDialog','-forcelogflush','-multiprocess','-NoSaveConfig','-NoAssetRegistryCacheWrite',
        '-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-ExecCmds="t.MaxFPS 30"',
        ('-ModelContextProtocolPort='+($Port+10+$jobs.Count)),('-UserDir="'+(Join-Path $dir $role)+'"'),
        ('-DropFolder="'+$dir+'"'),('-abslog="'+(Join-Path $dir "$role.log")+'"')
    )
    if ($LastBag) { $argsList+='-LastBag' }
    if ($Expiry) { $argsList+='-BagExpiry' }
    if ($MountSwap) { $argsList+='-PryorsMountNet' }
    $jobs[$role]= & "$root/Tools/Invoke-PryorsEditor.ps1" -FilePath $exe -ArgumentList $argsList -WindowStyle Hidden
}
function Wait-DuffelCondition([scriptblock]$condition) {
    $end=(Get-Date).AddSeconds(480)
    while (!(& $condition)) {
        foreach ($role in $jobs.Keys) { if ($jobs[$role].HasExited) { throw "$role exited" } }
        if ((Get-Date) -gt $end) { throw "Timeout waiting for $condition" }
        Start-Sleep -Seconds 2
    }
}
try {
    if (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { throw "Port $Port busy" }
    Start-DuffelPeer host "/Game/Pryors/Maps/TestZone?listen?Alpha?Profile=0 -port=$Port -MULTIHOME=127.0.0.1"
    Wait-DuffelCondition { Get-NetUDPEndpoint -LocalPort $Port -OwningProcess $jobs.host.Id -ErrorAction SilentlyContinue }
    Start-DuffelPeer client "127.0.0.1:${Port}?Profile=1"
    if ($LastBag) {
        Start-DuffelPeer other "127.0.0.1:${Port}?Profile=0"
        Wait-DuffelCondition {
            foreach ($peer in 'client','other') {
                if (!(Test-Path "$dir/$peer.log") -or !(Select-String "$dir/$peer.log" -Pattern 'LAST_BAG open id=' -Quiet)) { return $false }
            }
            return $true
        }
        New-Item -ItemType File -Path "$dir/take.flag" | Out-Null
        Wait-DuffelCondition {
            (Select-String "$dir/client.log" -Pattern 'LAST_BAG closed' -Quiet) -and
            (Select-String "$dir/other.log" -Pattern 'LAST_BAG closed' -Quiet) -and
            (Select-String "$dir/host.log" -Pattern 'LAST_BAG removed owners=1' -Quiet)
        }
        $ids=foreach ($peer in $jobs.Keys) {
            $log=Get-Content "$dir/$peer.log" -Raw
            if ($log -match 'LAST_BAG duplicate|Fatal error|Assertion failed|Ensure condition failed' -or
                $log -notmatch 'Build Configuration: Development' -or $log -notmatch 'LAST_BAG (one|open) id=(\d+)') { throw "Check $peer.log" }
            $Matches[2]
        }
        if (@($ids | Sort-Object -Unique).Count -ne 1 -or @(Select-String "$dir/*.log" -Pattern 'LAST_BAG closed kept=1').Count -ne 1) { throw 'Last item mismatch' }
        Write-Output 'PASS both clients closed, one owner'
        return
    }
    if ($Expiry) {
        Wait-DuffelCondition {
            (Test-Path "$dir/host.log") -and (Select-String -Path "$dir/host.log" -Pattern 'EXPIRY present left=1[78]' -Quiet)
        }
        Start-DuffelPeer late "127.0.0.1:${Port}?Profile=0"
        Wait-DuffelCondition {
            foreach ($role in $jobs.Keys) {
                if (!(Test-Path "$dir/$role.log")) { return $false }
                $log=Get-Content "$dir/$role.log" -Raw
                if ($log -match 'EXPIRY (changed|duplicate|stable=0)|Fatal error|Assertion failed|Ensure condition failed') { throw "Check $role.log" }
                if ($log -notmatch 'EXPIRY stable=1') { return $false }
            }
            return $true
        }
        $deadlines=foreach ($role in $jobs.Keys) {
            $log=Get-Content "$dir/$role.log" -Raw
            if ($log -notmatch 'Build Configuration: Development' -or $log -notmatch 'EXPIRY joined deadline=([0-9.]+) left=([0-9.]+)') { throw "Missing evidence $role" }
            $deadline=$Matches[1]
            if ($role -eq 'late' -and [double]$Matches[2] -gt 190) { throw 'Late timer reset' }
            $deadline
        }
        if (@($deadlines | Sort-Object -Unique).Count -ne 1) { throw 'Different deadlines' }
        Write-Output 'PASS five minute death bag expiry on host, client and late joiner'
        return
    }
    if ($MountSwap) {
        Wait-DuffelCondition {
            (Test-Path "$dir/client.log") -and (Select-String "$dir/client.log" -Pattern 'MOUNT_NET client returned=' -Quiet) -and
            (Select-String "$dir/host.log" -Pattern 'MOUNT_NET server returned=' -Quiet)
        }
        foreach ($role in $jobs.Keys) {
            $log=Get-Content "$dir/$role.log" -Raw
            if ($log -match 'Fatal error|Assertion failed|Ensure condition failed' -or $log -notmatch 'Build Configuration: Development') { throw "Check $role.log" }
            $log -split "`n" | Select-String 'MOUNT_NET'
        }
        Write-Output 'PASS remote weapon swap and repeated request'
        return
    }
    Wait-DuffelCondition {
        (Test-Path "$dir/client.log") -and (Select-String "$dir/client.log" -Pattern 'DROP_NET collected kits=3' -Quiet) -and
        (Select-String "$dir/host.log" -Pattern 'DROP_NET server kits=0' -Quiet)
    }
    foreach ($role in $jobs.Keys) {
        $log=Get-Content "$dir/$role.log" -Raw
        $log -split "`n" | Select-String 'DROP_NET'
        if ($log -match 'M_CashStack.*(missing usage flag|Default Material will be used)|Failed to compile Material.*M_CashStack') {
            throw "Cash stack material failed in $role.log"
        }
        if ($log -match 'Fatal error|Assertion failed|Ensure condition failed' -or $log -notmatch 'Build Configuration: Development') { throw "Check $role.log" }
    }
    if (!(Test-Path "$dir/duffel.png")) { throw 'Missing client image' }
    foreach ($pattern in 'timer=1','death=1','server kits=3 mesh=SM_Duffel_Drop','client mesh=SM_Duffel_Drop slots=4 reach=1','cash=SM_CashStack instances=18','opened kits=3') {
        if (!(Select-String "$dir/*.log" -Pattern "DROP_NET $pattern" -Quiet)) { throw "Missing $pattern" }
    }
    Write-Output 'PASS Duffel drop replicated and three kits transferred'
} finally {
    foreach ($job in $jobs.Values) { if (!$job.HasExited) { $job.Kill(); $job.WaitForExit() } }
}
